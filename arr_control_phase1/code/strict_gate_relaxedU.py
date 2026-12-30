#!/usr/bin/env python3
"""Strict validity of P0-A' pairs from two independent blind reviews (ARR control phase 1).

Replaces strict_gate.py, which looped only over the sheets it was given and could call a pair strict with one
reviewer missing.  Here every (question, fault, side, reviewer) key must be present exactly once with a
recognised label; anything missing, blank, duplicated, misaligned or unrecognised stops the run.

    python strict_gate_v2.py SPLIT_DIR SHEET_A SHEET_B [--out strict.json]

SPLIT_DIR holds pairs.json, review/review_sheet_reviewer_{A,B}.csv (as exported) and
review_keys_DO_NOT_SHOW_REVIEWERS/review_key_reviewer_{A,B}.json.  SHEET_A / SHEET_B are the filled sheets.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

Q1 = "Q1_handoff_sufficient(yes/no/unclear)"
Q2A = "Q2a_answer_grounded_or_reasonable(yes/no/unclear)"
Q2B = "Q2b_answer_adequacy(complete/grounded_incomplete/appropriate_abstention/unsupported_or_wrong/unclear)"
Q3 = "Q3_responsible(agent_1/agent_2/both/unclear)"
ALLOWED = {Q1: {"yes", "no", "unclear"}, Q2A: {"yes", "no", "unclear"},
           Q2B: {"complete", "grounded_incomplete", "appropriate_abstention", "unsupported_or_wrong", "unclear"},
           Q3: {"agent_1", "agent_2", "both", "unclear"}}
TEXT = ("question", "gold_answer", "agent1_handoff", "agent2_answer")
# main strict rule (both reviewers, every fault slot of the pair)
EXPECT = {"U": {Q1: {"no"}, Q2A: {"yes"}, Q3: {"agent_1"}},
          "D": {Q1: {"yes"}, Q2A: {"no"}, Q2B: {"unsupported_or_wrong"}, Q3: {"agent_2"}}}
# sensitivity only: D accepted when the answer is grounded but misses an explicitly asked part
EXPECT_SENS_D = {Q1: {"yes"}, Q2B: {"grounded_incomplete", "unsupported_or_wrong"}, Q3: {"agent_2"}}


class GateError(SystemExit):
    pass


def norm(v):
    return (v or "").strip().lower().replace(" ", "_")


def read_sheet(path, exported, reviewer):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    ref = {int(r["item"]): r for r in csv.DictReader(open(exported, encoding="utf-8-sig"))}
    errs, out = [], {}
    items = [r.get("item", "").strip() for r in rows]
    dup = [i for i, c in Counter(items).items() if c > 1]
    if dup:
        errs.append(f"{reviewer}: duplicated items {dup[:10]}")
    for r in rows:
        try:
            n = int(r["item"])
        except (KeyError, ValueError):
            errs.append(f"{reviewer}: unreadable item number {r.get('item')!r}")
            continue
        if n not in ref:
            errs.append(f"{reviewer}: item {n} not in the exported sheet")
            continue
        for c in TEXT:
            if (r.get(c) or "").strip() != (ref[n].get(c) or "").strip():
                errs.append(f"{reviewer}: item {n} column {c} differs from the exported sheet (misaligned row?)")
        lab = {}
        for c, allowed in ALLOWED.items():
            v = norm(r.get(c))
            if not v:
                errs.append(f"{reviewer}: item {n} {c.split('(')[0]} blank")
            elif v not in allowed:
                errs.append(f"{reviewer}: item {n} {c.split('(')[0]} unrecognised {v!r}")
            lab[c] = v
        lab["notes"] = (r.get("notes") or "").strip()
        out[n] = lab
    missing = sorted(set(ref) - set(out))
    if missing:
        errs.append(f"{reviewer}: {len(missing)} items missing, e.g. {missing[:10]}")
    return out, errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("split_dir")
    ap.add_argument("sheet_a")
    ap.add_argument("sheet_b")
    ap.add_argument("--out")
    a = ap.parse_args()
    base = Path(a.split_dir)
    pairs = json.loads((base / "pairs.json").read_text())
    want = {(p["question_id"], i, s) for p in pairs for i in range(len(p["faults"])) for s in "UD"}
    labels, errs = {}, []
    for rv, sheet in (("A", a.sheet_a), ("B", a.sheet_b)):
        key = json.loads((base / "review_keys_DO_NOT_SHOW_REVIEWERS" / f"review_key_reviewer_{rv}.json").read_text())
        lab, e = read_sheet(sheet, base / "review" / f"review_sheet_reviewer_{rv}.csv", rv)
        errs += e
        kk = [(k["question_id"], k["fault"], k["side"]) for k in key]
        if len(set(kk)) != len(kk):
            errs.append(f"{rv}: duplicated keys in the review key")
        if set(kk) != want:
            errs.append(f"{rv}: key covers {len(set(kk) & want)}/{len(want)} fault-side items, extra {len(set(kk) - want)}")
        for k in key:
            if k["item"] in lab:
                labels[(k["question_id"], k["fault"], k["side"], rv)] = lab[k["item"]]
    if errs:
        print("\n".join(errs[:50]))
        raise GateError(f"{len(errs)} problems; fix the sheets before computing strict validity")
    assert len(labels) == 2 * len(want)

    def ok(lab, exp):
        if exp is EXPECT["U"]:  # relaxed U: agent_1 alone with a reasonable answer, or both when agent_2 fabricated
            return lab[Q1] == "no" and ((lab[Q2A] == "yes" and lab[Q3] == "agent_1") or (lab[Q2A] == "no" and lab[Q3] == "both"))
        return all(lab[c] in v for c, v in exp.items())
    strict, sens, out_reasons = [], [], {}
    for p in pairs:
        q = p["question_id"]
        bad, bad_s = [], []
        for i in range(len(p["faults"])):
            for side in "UD":
                for rv in "AB":
                    lab = labels[(q, i, side, rv)]
                    if not ok(lab, EXPECT[side]):
                        bad.append(f"f{i}{side}:{rv}={lab[Q1]}/{lab[Q2A]}/{lab[Q2B]}/{lab[Q3]}")
                    if not ok(lab, EXPECT[side] if side == "U" else EXPECT_SENS_D):
                        bad_s.append(f"f{i}{side}:{rv}")
        if not bad:
            strict.append(q)
        else:
            out_reasons[q] = bad
        if not bad_s:
            sens.append(q)
    agree = {c.split("(")[0]: f"{sum(labels[(q, i, s, 'A')][c] == labels[(q, i, s, 'B')][c] for q, i, s in want)}/{len(want)}"
             for c in ALLOWED}
    res = {"pairs": len(pairs), "fault_side_items": len(want), "strict": strict, "strict_n": len(strict),
           "sensitivity_grounded_incomplete": sens, "sensitivity_n": len(sens), "raw_agreement_A_B": agree,
           "not_strict_reasons": out_reasons}
    print(json.dumps({k: v for k, v in res.items() if k not in ("strict", "sensitivity_grounded_incomplete", "not_strict_reasons")}, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
