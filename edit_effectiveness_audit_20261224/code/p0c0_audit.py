"""P0-C0 read-only audit of historical training runs (GRSE vs MASkills).

Usage (on 002a/003a, read-only):  python p0c0_audit.py spec3.json OUTDIR [label_regex]
Writes inventory.csv, candidates.csv, iterations.csv. Never writes into run directories.
"""
import csv, glob, hashlib, json, os, re, sys

spec, out = sys.argv[1], sys.argv[2]
pat = re.compile(sys.argv[3] if len(sys.argv) > 3 else r"lc/qwen/c1/(grse|mask)/[012]")
os.makedirs(out, exist_ok=True)
runs = [(lab, p) for lab, kind, p, _ in json.load(open(spec)) if kind == "run" and pat.fullmatch(lab)]

GATE = re.compile(r"^(\S+ \S+) \[INFO\]\s+\[(agent_\d)\] refine=(\d+) induct=(\d+) consolidate=(\d+) prune=(\d+)"
                  r" -> (\d+) skills(?: (ACCEPTED|ROLLED-BACK) \(val ([\d.]+) vs base ([\d.]+)\))?")
ITER = re.compile(r"Iteration (\d+) started")


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest() if os.path.exists(path) else "NA"


def flat(x, p=""):
    if isinstance(x, dict):
        r = {}
        for k, v in x.items():
            r.update(flat(v, p + k + "."))
        return r
    return {p[:-1]: x}


inv, cands, iters = [], [], []
for lab, d in runs:
    method = lab.split("/")[3]
    rel = lambda p: os.path.relpath(p, os.path.dirname(d))
    cfg = flat(json.load(open(d + "/config.json")))
    log = d + "/logs/train.log"
    gates, it = {}, 0
    for line in open(log, errors="replace"):
        m = ITER.search(line)
        if m:
            it = int(m.group(1)); continue
        m = GATE.match(line)
        if m:
            gates.setdefault(it, []).append(m)
    curve, seen = {}, set()
    dup = 0
    for line in open(d + "/metrics/training_curve.jsonl"):
        r = json.loads(line)
        key = (r["type"], r["iteration"])
        if key in seen:
            dup += 1
        seen.add(key)
        curve[key] = r
    for i in range(1, 6):
        g = gates.get(i, [])
        r = curve.get(("iteration", i), {})
        prev = curve.get(("iteration", i - 1)) or curve.get(("baseline", 0)) or {}
        base_scores = sorted({x.group(10) for x in g if x.group(10)})
        for x in g:
            a = x.group(2)
            ck_prev = f"{d}/checkpoints/iter_{i-1}/{a}/skill_library.json"
            ck_new = f"{d}/checkpoints/iter_{i}/{a}/skill_library.json"
            ops = {k: int(x.group(j)) for k, j in (("refine", 3), ("induct", 4), ("consolidate", 5), ("prune", 6))}
            status = {"ACCEPTED": "accepted", "ROLLED-BACK": "rejected", None: "no_change"}[x.group(8)]
            cands.append({
                "method": method, "label": lab, "iteration": i, "agent": a,
                "candidate_unit": "whole agent library (one agent swapped into base team)",
                **{f"n_{k}": v for k, v in ops.items()},
                "ops": "+".join(k for k, v in ops.items() if v) or "none",
                "lib_size_after_gate": int(x.group(7)),
                "status": status,
                "cand_val": x.group(9) or "NA", "base_val": x.group(10) or "NA",
                "delta_val": (f"{float(x.group(9)) - float(x.group(10)):.4f}" if x.group(9) else "NA"),
                "tolerance": cfg.get("skill_eval_delta", "NA"),
                "accepted_within_tolerance_negative": (
                    status == "accepted" and float(x.group(9)) < float(x.group(10))) if x.group(9) else "NA",
                "lib_md5_before": md5(ck_prev)[:12], "lib_md5_after": md5(ck_new)[:12],
                "candidate_text_saved": ("yes: grpo/iter_%d/updates.json candidate_policies" % i) if os.path.exists(f"{d}/grpo/iter_{i}/updates.json") else ("no" if status != "no_change" else "NA"),
                "source": rel(log),
            })
        acc = sorted(x.group(2) for x in g if x.group(8) == "ACCEPTED")
        iters.append({
            "method": method, "label": lab, "iteration": i,
            "gate_base_val": base_scores[0] if len(base_scores) == 1 else ("|".join(base_scores) or "NA"),
            "gate_n_tasks": cfg.get("n_val") or "NA",
            "accepted_agents": "+".join(acc) or "none",
            "rejected_agents": "+".join(sorted(x.group(2) for x in g if x.group(8) == "ROLLED-BACK")) or "none",
            "post_val_avg_reward_68": r.get("val_avg_reward", "NA"),
            "prev_val_avg_reward_68": prev.get("val_avg_reward", "NA"),
            "post_test_avg_reward_156": r.get("test_avg_reward", "NA"),
            "val_per_item_saved": len(r.get("val_rewards", [])) or "NA",
            "skill_rollbacks_metric": r.get("skill_rollbacks", "NA"),
            "critic_invalid_groups": r.get("critic_invalid_groups", "NA"),
            "source": rel(d + "/metrics/training_curve.jsonl"),
        })
    n_it = len([i for i in range(1, 6) if gates.get(i)])
    inv.append({
        "method": method, "label": lab, "run_dir": d,
        "iterations_with_gate_lines": n_it,
        "gate_base_per_iteration": "yes" if n_it else "no",
        "candidate_score_per_changed_agent": "yes (accepted and rejected)",
        "accept_decision": "yes",
        "joint_gate_score_of_merged_team": "no (only post-iteration val on 68 tasks)",
        "gate_per_question_outputs": "no",
        "post_iteration_val_per_question": "yes" if curve.get(("iteration", 1), {}).get("val_rewards") else "no",
        "candidate_library_saved": "yes (updates.json: candidate_policies, operations, gate)" if glob.glob(d + "/grpo/iter_*/updates.json") else "no (only committed checkpoints)",
        "critic_outputs": "grpo/iter_*/credit_*.json" if method == "grse" else "not saved separately",
        "train_trajectories": len(glob.glob(d + "/trajectories/iter_1/*.json")),
        "skill_eval_delta": cfg.get("skill_eval_delta", "NA"), "n_val": cfg.get("n_val"),
        "eval_samples": cfg.get("eval_samples"),
        "code_version_recorded": "no",
        "config_md5": md5(d + "/config.json")[:12], "train_log_md5": md5(log)[:12],
        "duplicate_curve_rows": dup,
    })

for name, rows in (("inventory", inv), ("candidates", cands), ("iterations", iters)):
    with open(f"{out}/{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(name, len(rows))
