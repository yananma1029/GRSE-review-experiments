"""Case index (every structured diagnosis with its traceable chain) and four rule-selected cases.
Usage: python -I ed_cases.py result_dir extract_dir [extract_dir ...]. Reads extracts only.
Selection rules (deterministic: first match in sorted (label, iteration, task_id) order, Qwen LoCoMo table GRSE runs):
 A retrieval/handoff : agent_1, refine, target rewritten, gate accepted, unequal rewards, cites a successful rollout
 B downstream answer : agent_2, same conditions
 C reasonable no edit: action none, failure_type uncertain, unequal rewards
 D failure / mis-edit: refine, target rewritten, gate accepted although candidate val < base val
"""
import csv, difflib, glob, json, os, sys

RES, EXTS = sys.argv[1], sys.argv[2:]
FULL = 1.0 - 1e-6
runs = {}
for d in EXTS:
    for f in glob.glob(os.path.join(d, "*.json")):
        r = json.load(open(f))
        if r.get("family") == "grse" and r.get("grpo"):
            runs[r["label"]] = r

idx = []
for lab in sorted(runs):
    r = runs[lab]
    for its in sorted(r["grpo"], key=int):
        g = r["grpo"][its]
        prev = (r.get("checkpoints") or {}).get(str(int(its) - 1)) or {}
        before = {a: {s["skill_id"]: s["body_md5"] for s in v["skills"]} for a, v in (prev.get("agents") or {}).items()}
        cand = {a: {s["skill_id"]: s["body_md5"] for s in v["skills"]} for a, v in (g.get("candidates") or {}).items()}
        gate = (g.get("gate") or {}).get("per_agent") or {}
        for x in g.get("groups", []):
            rw = [v for v in (x.get("rewards") or []) if v is not None]
            for k, dg in enumerate(x.get("failure_analysis") or []):
                a, sid, act = dg.get("agent"), dg.get("skill_id"), dg.get("action")
                bf, cd = before.get(a, {}), cand.get(a)
                if act == "refine":
                    link = ("no candidate" if cd is None else "id not in library" if sid not in bf else
                            "rewritten" if sid in cd and cd[sid] != bf[sid] else "removed" if sid not in cd else "unchanged")
                elif act == "induce":
                    link = "new skill added" if cd is not None and set(cd) - set(bf) else "no new skill"
                else:
                    link = "none"
                ga = gate.get(a, {})
                idx.append({"label": lab, "actor": r["actor"], "task": r["task"], "setting": r["setting"], "role": r["role"],
                            "iteration": int(its), "task_id": x.get("task_id"), "group_id": x.get("group_id")[:12], "diag_index": k,
                            "agent": a, "failure_type": dg.get("failure_type"), "action": act, "skill_id": sid,
                            "rewards": " ".join(f"{v:.2f}" for v in rw), "reward_spread": "equal" if len(set(round(v, 9) for v in rw)) <= 1 else "unequal",
                            "full_score_reference": bool(rw) and max(rw) >= FULL, "cites_success": bool(dg.get("successful_contrast")),
                            "audit_status": x.get("audit_status"), "linkage": link, "gate_changed": ga.get("changed"),
                            "gate_accepted": ga.get("accepted"), "cand_val": ga.get("val_score"), "base_val": ga.get("base_score"),
                            "traceability": "full" if link in ("rewritten", "new skill added", "removed", "unchanged") and ga else
                            ("diagnosis only" if link == "none" else "partial")})
keys = list(idx[0].keys())
with open(os.path.join(RES, "case_index.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, keys)
    w.writeheader()
    w.writerows(idx)

pool = [c for c in idx if c["role"] == "table" and c["actor"] == "qwen" and c["setting"] == "grse" and c["label"].startswith("lc/")]
rules = {
    "A. Retrieval / handoff (agent_1)": lambda c: c["agent"] == "agent_1" and c["action"] == "refine" and c["linkage"] == "rewritten" and c["gate_accepted"] and c["reward_spread"] == "unequal" and c["cites_success"],
    "B. Downstream answer (agent_2)": lambda c: c["agent"] == "agent_2" and c["action"] == "refine" and c["linkage"] == "rewritten" and c["gate_accepted"] and c["reward_spread"] == "unequal" and c["cites_success"],
    "C. Reasonable no edit": lambda c: c["action"] == "none" and c["failure_type"] == "uncertain" and c["reward_spread"] == "unequal",
    "D. Failure / mis-edit (accepted although val dropped)": lambda c: c["action"] == "refine" and c["linkage"] == "rewritten" and c["gate_accepted"] and c["cand_val"] is not None and c["cand_val"] < c["base_val"],
}


def body(r, h):
    return (r.get("bodies") or {}).get(h) or ""


out = ["# Cases (rule-selected; see code/ed_cases.py for the rules)", "",
       "Question ids are LoCoMo benchmark ids (public synthetic data). Training questions are not in the test split, so no case shows a test outcome for the same question.",
       "Full index of every structured diagnosis and its traceable chain: case_index.csv. Counts of matches per rule are given so the case is not mistaken for the typical pattern.", ""]
for name, rule in rules.items():
    m = sorted([c for c in pool if rule(c)], key=lambda c: (c["label"], c["iteration"], str(c["task_id"]), c["diag_index"]))
    out.append(f"## {name}")
    out.append(f"Matches in Qwen LoCoMo table GRSE runs: {len(m)} of {len(pool)} diagnoses.")
    if not m:
        out += ["No match; not filled in.", ""]
        continue
    c = m[0]
    r = runs[c["label"]]
    g = r["grpo"][str(c["iteration"])]
    x = next(x for x in g["groups"] if x["group_id"].startswith(c["group_id"]))
    dg = x["failure_analysis"][c["diag_index"]]
    out += [f"- Run `{c['label']}` ({r['task']}), iteration {c['iteration']}, question `{c['task_id']}`",
            f"- Group rewards: {c['rewards']} (full-score reference: {c['full_score_reference']}); critic output status: {c['audit_status']}",
            f"- Diagnosis: agent {dg.get('agent')}, skill `{dg.get('skill_id')}`, type `{dg.get('failure_type')}`, action `{dg.get('action')}`",
            f"- Failure steps: {json.dumps(dg.get('failure_locations'))}; successful contrast: {json.dumps(dg.get('successful_contrast'))}",
            f"- Evidence (critic, truncated): {(dg.get('evidence') or '')[:500]}",
            f"- Proposed fix (truncated): {(dg.get('proposed_fix') or '')[:400]}"]
    others = [(y["task_id"], d.get("agent"), d.get("action")) for y in g["groups"] for d in (y.get("failure_analysis") or [])
              if d.get("agent") == c["agent"] and d.get("skill_id") == c["skill_id"] and y is not x]
    out.append(f"- Other diagnoses on the same agent/skill this iteration: {len(others)} (actions: {dict((a, sum(1 for o in others if o[2] == a)) for a in set(o[2] for o in others))})")
    grad = ((g.get("gradients") or {}).get(c["agent"]) or {}).get(c["skill_id"]) if c["skill_id"] else None
    if grad:
        out.append(f"- Aggregated direction for this skill: verdict `{grad.get('verdict')}`, utility {grad.get('utility_score')}, n_credits {grad.get('n_credits')}")
    ga = ((g.get("gate") or {}).get("per_agent") or {}).get(c["agent"], {})
    out.append(f"- Gate (whole agent library): changed={ga.get('changed')}, accepted={ga.get('accepted')}, candidate val {ga.get('val_score')}, base val {ga.get('base_score')}, floor {ga.get('acceptance_floor')}")
    if c["action"] == "refine" and c["skill_id"]:
        prev = (r["checkpoints"].get(str(c["iteration"] - 1)) or {}).get("agents", {}).get(c["agent"], {})
        hb = next((s["body_md5"] for s in prev.get("skills", []) if s["skill_id"] == c["skill_id"]), None)
        hc = next((s["body_md5"] for s in (g.get("candidates") or {}).get(c["agent"], {}).get("skills", []) if s["skill_id"] == c["skill_id"]), None)
        diff = list(difflib.unified_diff(body(r, hb).splitlines(), body(r, hc).splitlines(), "before", "candidate", lineterm="", n=0))
        out += ["- Skill diff (first 30 lines; the candidate also contains edits driven by other diagnoses and the aggregated direction, so the diff is not attributable to this diagnosis alone):", "```diff"] + diff[:30] + ["```"]
    out += ["- Missing links: the trace stops at the whole-library gate; the effect of this single diagnosis on test answers is not identifiable.", ""]
open(os.path.join(RES, "cases.md"), "w").write("\n".join(out) + "\n")
print("index", len(idx), "pool", len(pool))
