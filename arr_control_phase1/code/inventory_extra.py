#!/usr/bin/env python3
"""ARR control phase 1, A3: CPU inventory of reusable sources outside the single-hop main batch.
Reads saved P0-B trajectories only (no model call, no new text).  For each library of LoCoMo multi-hop (lc1),
temporal (lc2) and, for reference, single-hop (lc4): saved complete executions with a handoff, full-reward
executions whose handoff carries an annotated evidence line (the p0a_cf source rule), questions with >= 2 such
sources, and a non-empty challenge-set screen: after removing every gold-carrying line, does the handoff keep
real lines, and does one of them cite a turn adjacent (same session, |turn diff| <= 2) to a gold turn?

    python inventory_extra.py P0B_WORK_DIR ICML_MANIFEST OUT_CSV OUT_CANDIDATES_JSON
"""
import csv, glob, json, os, re, sys
from collections import defaultdict
W, ICML, OUT, CAND = sys.argv[1:5]
FULL = 0.999
TURN = re.compile(r"\[?D(\d+):(\d+)\]?")
icml = set(re.findall(r"conv-\d+__qa_\d+", open(ICML).read())) if os.path.exists(ICML) else set()
icml_libs = set(re.findall(r"lc\d_(?:grse|mask)_r\d_it\d", open(ICML).read())) if os.path.exists(ICML) else set()
libs = json.load(open(os.path.join(W, "libraries.json")))


def carries(line, gold):
    return any(f"[{g}]" in line or re.search(rf"(^|\W){re.escape(g)}(\W|$)", line) for g in gold)


def turns(s):
    return {(int(a), int(b)) for a, b in TURN.findall(s)}


rows, cands = [], []
for lib in sorted(os.listdir(os.path.join(W, "libs"))):
    setting = lib.split("_")[0]
    if setting not in ("lc1", "lc2", "lc4"):
        continue
    files = sorted(glob.glob(os.path.join(W, "libs", lib, "rollouts", "*.json")))
    per_q = defaultdict(list)
    n_handoff = n_full = n_src = n_nonempty = n_adjacent = 0
    gold_n = []
    for f in files:
        d = json.load(open(f))
        tr = d.get("transitions") or []
        if len(tr) < 2:
            continue
        n_handoff += 1
        gold = [e.strip() for e in d["task"].get("evidence", []) if e.strip()]
        h = tr[0].get("output") or ""
        if d["reward"] < FULL:
            continue
        n_full += 1
        if not any(carries(ln, gold) for ln in h.splitlines()):
            continue
        n_src += 1
        q = d["task"]["task_id"] if "task_id" in d["task"] else os.path.basename(f).rsplit("__", 1)[0]
        qk = os.path.basename(f).rsplit("__", 1)[0]
        per_q[qk].append(os.path.basename(f).rsplit("__", 1)[1][:-5])
        gold_n.append(len(gold))
        kept = [ln for ln in h.splitlines() if ln.strip() and not carries(ln, gold) and ln.strip() != "NO_EVIDENCE"]
        if kept:
            n_nonempty += 1
            gt = turns(" ".join(gold))
            adj = [ln for ln in kept if any(s == gs and 0 < abs(t - gt_) <= 2 for s, t in turns(ln) for gs, gt_ in gt)]
            if adj:
                n_adjacent += 1
                cands.append({"library": lib, "question": qk, "source": per_q[qk][-1], "category": setting,
                              "gold_turns": gold, "kept_lines": len(kept), "adjacent_lines": len(adj),
                              "icml_question_overlap": qk in icml, "icml_library": lib in icml_libs})
    info = libs.get(lib, {})
    rows.append({"library": lib, "category": {"lc1": "1 multi-hop", "lc2": "2 temporal", "lc4": "4 single-hop"}[setting],
                 "split": "diag (train conversations)", "site": info.get("site", ""),
                 "saved_executions": n_handoff, "questions": len({os.path.basename(f).rsplit("__", 1)[0] for f in files}),
                 "full_reward": n_full, "sources_gold_line_in_handoff": n_src,
                 "questions_ge2_sources": sum(len(v) >= 2 for v in per_q.values()),
                 "mean_gold_turns_per_source": round(sum(gold_n) / len(gold_n), 2) if gold_n else "",
                 "sources_nonempty_after_removal": n_nonempty, "sources_adjacent_distractor": n_adjacent,
                 "icml_pilot_library": lib in icml_libs,
                 "icml_question_overlap": sum(q in icml for q in per_q),
                 "annotation": "LoCoMo evidence turn ids (task.evidence)",
                 "est_agent2_reanswers_if_used": 2 * sum(len(v) >= 2 for v in per_q.values()),
                 "est_new_team_executions": 0})
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
json.dump(cands, open(CAND, "w"), indent=1)
print(f"{len(rows)} libraries, {len(cands)} adjacent-distractor candidate sources")
for r in rows:
    print(r["library"], r["saved_executions"], r["full_reward"], r["sources_gold_line_in_handoff"], r["questions_ge2_sources"],
          r["sources_nonempty_after_removal"], r["sources_adjacent_distractor"], r["icml_pilot_library"], r["icml_question_overlap"])
