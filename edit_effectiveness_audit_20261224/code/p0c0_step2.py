"""P0-C0 step 2: describe the optimisation process from audited logs (CPU only).

python p0c0_step2.py AUDIT_DIR   (reads candidates.csv, iterations.csv, per_question_states.json; writes AUDIT_DIR/analysis/)
"""
import csv, json, os, statistics as st, sys
from collections import Counter, defaultdict

A = sys.argv[1]
OUT = os.path.join(A, "analysis"); os.makedirs(OUT, exist_ok=True)
cands = list(csv.DictReader(open(f"{A}/candidates.csv")))
iters = list(csv.DictReader(open(f"{A}/iterations.csv")))
qs = json.load(open(f"{A}/per_question_states.json")) if os.path.exists(f"{A}/per_question_states.json") else {}
TASK = {"c1": "multi-hop", "c2": "temporal", "c4": "single-hop"}
METH = {"grse": "GRSE", "mask": "MASkills"}
task_of = lambda lab: lab.split("/")[2]
f = lambda x: float(x)


def write(name, rows):
    with open(f"{OUT}/{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else float("nan")


# ── 1. per-run candidate funnel ─────────────────────────────────────────
per_run = []
for lab in sorted({c["label"] for c in cands}):
    for agent in ("all", "agent_1", "agent_2"):
        cs = [c for c in cands if c["label"] == lab and (agent == "all" or c["agent"] == agent)]
        ch = [c for c in cs if c["status"] != "no_change"]
        acc = [c for c in ch if c["status"] == "accepted"]
        dv = [f(c["delta_val"]) for c in ch]
        per_run.append({
            "label": lab, "task": TASK[task_of(lab)], "method": METH[lab.split("/")[3]], "agent": agent,
            "agent_iterations": len(cs), "no_change": len(cs) - len(ch), "proposed": len(ch),
            "accepted": len(acc), "rejected": len(ch) - len(acc),
            "proposal_rate": round(len(ch) / len(cs), 3),
            "acceptance_rate": round(len(acc) / len(ch), 3) if ch else "NA",
            "accepted_negative_dV": sum(f(c["delta_val"]) < 0 for c in acc),
            "share_accepted_negative": round(sum(f(c["delta_val"]) < 0 for c in acc) / len(acc), 3) if acc else "NA",
            "median_dV": round(st.median(dv), 4) if dv else "NA",
            "mean_dV_accepted": round(st.mean(f(c["delta_val"]) for c in acc), 4) if acc else "NA",
        })
write("per_run_funnel", per_run)


# ── 2. by task × method × agent (mean over runs, run range) ─────────────
def agg(rows, key):
    vals = [r[key] for r in rows if r[key] != "NA"]
    return f"{st.mean(vals):.2f} [{min(vals):.2f}, {max(vals):.2f}]" if vals else "NA"


summary = []
for t in ("multi-hop", "temporal", "single-hop"):
    for m in ("GRSE", "MASkills"):
        for agent in ("all", "agent_1", "agent_2"):
            rs = [r for r in per_run if r["task"] == t and r["method"] == m and r["agent"] == agent]
            ch = [c for c in cands if TASK[task_of(c["label"])] == t and METH[c["label"].split("/")[3]] == m
                  and (agent == "all" or c["agent"] == agent) and c["status"] != "no_change"]
            dv = [f(c["delta_val"]) for c in ch]
            summary.append({
                "task": t, "method": m, "agent": agent, "runs": len(rs),
                "proposed": sum(r["proposed"] for r in rs), "accepted": sum(r["accepted"] for r in rs),
                "proposal_rate (run mean [min,max])": agg(rs, "proposal_rate"),
                "acceptance_rate (run mean [min,max])": agg(rs, "acceptance_rate"),
                "accepted_with_dV<0": sum(r["accepted_negative_dV"] for r in rs),
                "dV p25/median/p75": f"{q(dv, .25):+.3f}/{q(dv, .5):+.3f}/{q(dv, .75):+.3f}" if dv else "NA",
                "ops": "; ".join(f"{k}:{v}" for k, v in Counter(c["ops"] for c in ch).most_common()),
            })
write("summary_by_task_method_agent", summary)

# ── 3. merged team: regressions and (GRSE only) interaction ─────────────
merged = []
for r in iters:
    lab, i = r["label"], int(r["iteration"])
    g = {c["agent"]: c for c in cands if c["label"] == lab and int(c["iteration"]) == i}
    acc = [a for a, c in g.items() if c["status"] == "accepted"]
    base = f(r["gate_base_val"]) if r["gate_base_val"] not in ("NA",) and "|" not in r["gate_base_val"] else None
    post, prev = f(r["post_val_avg_reward_68"]), (f(r["prev_val_avg_reward_68"]) if r["prev_val_avg_reward_68"] != "NA" else None)
    row = {"label": lab, "task": TASK[task_of(lab)], "method": METH[lab.split("/")[3]], "iteration": i,
           "accepted_agents": "+".join(sorted(acc)) or "none", "gate_base": base, "post_val": post, "prev_post_val": prev,
           "post_minus_gate_base": round(post - base, 4) if base is not None else "NA",
           "post_minus_prev_post": round(post - prev, 4) if prev is not None else "NA",
           "interaction_V11-V10-V01+V00": "NA"}
    if len(acc) == 2 and base is not None and r["method"] == "grse":
        v10, v01 = f(g["agent_1"]["cand_val"]), f(g["agent_2"]["cand_val"])
        row["interaction_V11-V10-V01+V00"] = round(post - v10 - v01 + base, 4)
    merged.append(row)
write("merged_team_per_iteration", merged)
merged_sum = []
for t in ("multi-hop", "temporal", "single-hop"):
    for m in ("GRSE", "MASkills"):
        rs = [r for r in merged if r["task"] == t and r["method"] == m]
        a = [r for r in rs if r["accepted_agents"] != "none"]
        both = [r for r in rs if r["accepted_agents"] == "agent_1+agent_2"]
        inter = [r["interaction_V11-V10-V01+V00"] for r in both if r["interaction_V11-V10-V01+V00"] != "NA"]
        none = [r for r in rs if r["accepted_agents"] == "none"]
        merged_sum.append({
            "task": t, "method": m, "iterations": len(rs), "with_acceptance": len(a), "both_accepted": len(both),
            "nothing_accepted": len(none),
            "post_val_below_gate_base (accepted iters)": sum(1 for r in a if r["post_minus_gate_base"] != "NA" and r["post_minus_gate_base"] < 0),
            "post_val_below_prev_post (accepted iters)": sum(1 for r in a if r["post_minus_prev_post"] != "NA" and r["post_minus_prev_post"] < 0),
            "interaction mean [min,max] (GRSE, both accepted)": f"{st.mean(inter):+.3f} [{min(inter):+.3f}, {max(inter):+.3f}]" if inter else "NA",
        })
write("merged_team_summary", merged_sum)


# ── 4. per-question flips between consecutive committed libraries ───────
def state(v):
    reward, f1, abst = v
    return "D" if abst else ("C" if (f1 if f1 is not None else reward) >= 0.5 else "W")


flips = []
for lab, d in sorted(qs.items()):
    for split in ("val", "test"):
        for i in range(1, 6):
            a, b = d.get(f"{split}/{i-1}"), d.get(f"{split}/{i}")
            if not a or not b:
                continue
            keys = sorted(set(a) & set(b))
            tr = Counter(state(a[k]) + state(b[k]) for k in keys)
            accd = next((r["accepted_agents"] for r in merged if r["label"] == lab and r["iteration"] == i), "NA")
            flips.append({"label": lab, "task": TASK[task_of(lab)], "method": METH[lab.split("/")[3]], "split": split,
                          "from_iter": i - 1, "to_iter": i, "n": len(keys), "accepted_agents": accd,
                          "library_changed": accd != "none",
                          **{k: tr.get(k, 0) for k in ("CC", "CW", "CD", "WC", "WW", "WD", "DC", "DW", "DD")},
                          "broke_correct": tr["CW"] + tr["CD"], "fixed": tr["WC"] + tr["DC"]})
if flips:
    write("flips_consecutive", flips)
    fs = []
    for split in ("test", "val"):
        for t in ("multi-hop", "temporal", "single-hop"):
            for m in ("GRSE", "MASkills"):
                for chg in (True, False):
                    rs = [r for r in flips if r["split"] == split and r["task"] == t and r["method"] == m
                          and r["library_changed"] == chg and r["from_iter"] >= 1]
                    if not rs:
                        continue
                    n = sum(r["n"] for r in rs)
                    fs.append({"split": split, "task": t, "method": m,
                               "library_changed": "yes" if chg else "no (same library, re-evaluated)",
                               "transitions": len(rs), "question_evals": n,
                               "broke_correct_per_100": round(100 * sum(r["broke_correct"] for r in rs) / n, 2),
                               "fixed_per_100": round(100 * sum(r["fixed"] for r in rs) / n, 2),
                               "net_per_100": round(100 * sum(r["fixed"] - r["broke_correct"] for r in rs) / n, 2)})
    write("flips_summary", fs)
print("wrote", sorted(os.listdir(OUT)))
