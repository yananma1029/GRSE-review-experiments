"""Summaries for the ablation audit (CPU). python p0c0_ablation_summary.py OUTDIR CAND.csv... -- ITER.csv... -- STATES.json...

Per run first, then per setting x task (runs listed separately, tasks never pooled).
"""
import csv, json, os, re, statistics as st, sys
from collections import Counter

args = sys.argv[1:]
out = args.pop(0)
i1 = args.index("--"); cand_files = args[:i1]; rest = args[i1 + 1:]
i2 = rest.index("--"); iter_files = rest[:i2]; state_files = rest[i2 + 1:]
os.makedirs(out, exist_ok=True)
cands = [r for f in cand_files for r in csv.DictReader(open(f))]
iters = [r for f in iter_files for r in csv.DictReader(open(f))]
states = {}
for f in state_files:
    states.update(json.load(open(f)))
num = lambda x: None if x in ("NA", "", None) else float(x)
ABS = None


def state(v):
    reward, f1, abst = v
    return "D" if abst else ("C" if (f1 if f1 is not None else reward) >= 0.5 else "W")


def flips(lab):
    d = states.get(lab)
    if not d:
        return None
    res = {"chg": [0, 0, 0], "same": [0, 0, 0]}  # n, broke, fixed (test, iterations 1->5)
    for i in range(2, 6):
        a, b = d.get(f"test/{i-1}"), d.get(f"test/{i}")
        if not a or not b:
            continue
        acc = next((r["accepted_agents"] for r in iters if r["label"] == lab and int(r["iteration"]) == i), "NA")
        key = "same" if acc == "none" else "chg"
        for k in set(a) & set(b):
            s = state(a[k]) + state(b[k])
            res[key][0] += 1; res[key][1] += s in ("CW", "CD"); res[key][2] += s in ("WC", "DC")
    return res


rows = []
for lab in sorted({r["label"] for r in cands}):
    cs = [r for r in cands if r["label"] == lab]
    its = [r for r in iters if r["label"] == lab]
    setting, task = cs[0]["setting"], cs[0]["task"]
    cnt = Counter(r["status"] for r in cs)
    prop = [r for r in cs if r["status"] in ("accepted", "rejected")]
    acc = [r for r in prop if r["status"] == "accepted"]
    neg = [r for r in acc if num(r["delta_val"]) is not None and num(r["delta_val"]) < 0]
    dv = [num(r["delta_val"]) for r in prop if num(r["delta_val"]) is not None]
    both = [r for r in its if r["accepted_agents"] == "agent_1+agent_2"]
    I = [num(r["interaction_I"]) for r in both if num(r["interaction_I"]) is not None]
    net = [num(r["post_val"]) - num(r["gate_base_val"]) for r in its
           if r["accepted_agents"] != "none" and num(r["gate_base_val"]) is not None and num(r["post_val"]) is not None]
    gap = [abs(num(r["gate_base_val"]) - num(r["prev_post_val"])) for r in its
           if num(r["gate_base_val"]) is not None and num(r["prev_post_val"]) is not None]
    fl = flips(lab)
    row = {
        "setting": setting, "task": task, "label": lab, "agent_iterations": len(cs),
        "proposed": len(prop), "accepted": len(acc), "rejected": cnt["rejected"], "no_change": cnt["no_change"],
        "missing": cnt["missing"],
        "acceptance_rate": round(len(acc) / len(prop), 3) if prop else "NA",
        "accepted_with_dV<0": f"{len(neg)}/{len(acc)}",
        "median_dV": round(st.median(dv), 4) if dv else "NA",
        "baseline_gap_mean": round(st.mean(gap), 4) if gap else "NA",
        "decisions_changed_if_prev_baseline": f"{sum(int(r['baseline_switch_changes']) for r in its)}/{len(prop)}",
        "both_accepted": len(both),
        "interaction_I": (f"{st.mean(I):+.4f} ({sum(x < 0 for x in I)}/{len(I)} neg)" if I else "NA"),
        "post_minus_gate_base_mean (accepted iters)": round(st.mean(net), 4) if net else "NA",
        "post_minus_gate_base_neg": f"{sum(x < 0 for x in net)}/{len(net)}",
    }
    if fl:
        for key, name in (("chg", "test_changed"), ("same", "test_same_lib")):
            n, b, f = fl[key]
            row[f"{name}_evals"] = n
            row[f"{name}_broke_per100"] = round(100 * b / n, 2) if n else "NA"
            row[f"{name}_fixed_per100"] = round(100 * f / n, 2) if n else "NA"
    rows.append(row)

keys = []
for r in rows:
    keys += [k for k in r if k not in keys]
with open(f"{out}/summary_by_run.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)

# setting x task (sum of counts; per-run ranges for rates)
agg = []
order = {"grse": 0, "g1": 1, "indep": 2, "mask": 3}
for t in ("multi-hop", "temporal", "single-hop"):
    for s in sorted({r["setting"] for r in rows}, key=lambda x: order.get(x, 9)):
        rs = [r for r in rows if r["task"] == t and r["setting"] == s]
        if not rs:
            continue
        ar = [r["acceptance_rate"] for r in rs if r["acceptance_rate"] != "NA"]
        cs = [c for c in cands if c["task"] == t and c["setting"] == s]
        prop = [c for c in cs if c["status"] in ("accepted", "rejected")]
        acc = [c for c in prop if c["status"] == "accepted"]
        neg = sum(1 for c in acc if num(c["delta_val"]) is not None and num(c["delta_val"]) < 0)
        its = [r for r in iters if r["task"] == t and r["setting"] == s]
        I = [num(r["interaction_I"]) for r in its if num(r["interaction_I"]) is not None]
        gap = [abs(num(r["gate_base_val"]) - num(r["prev_post_val"])) for r in its
               if num(r["gate_base_val"]) is not None and num(r["prev_post_val"]) is not None]
        sw = sum(int(r["baseline_switch_changes"]) for r in its)
        tc = [r for r in rs if r.get("test_changed_evals")]
        def rate(field):
            n = sum(r[f"{field}_evals"] for r in tc)
            if not n:
                return "NA"
            b = sum(r[f"{field}_broke_per100"] * r[f"{field}_evals"] / 100 for r in tc if r[f"{field}_evals"])
            f = sum(r[f"{field}_fixed_per100"] * r[f"{field}_evals"] / 100 for r in tc if r[f"{field}_evals"])
            return f"{100*b/n:.1f}/{100*f/n:.1f} (n={n})"
        agg.append({
            "task": t, "setting": s, "runs": len(rs),
            "proposed/agent_iterations": f"{len(prop)}/{len(cs)}",
            "no_change": sum(r["no_change"] for r in rs), "missing": sum(r["missing"] for r in rs),
            "accepted": len(acc),
            "acceptance_rate per run": ", ".join(f"{x:.2f}" for x in ar),
            "accepted_with_dV<0": f"{neg}/{len(acc)}",
            "baseline_gap_mean": round(st.mean(gap), 4) if gap else "NA",
            "decisions_changed_if_prev_baseline": f"{sw}/{len(prop)}",
            "both_accepted": sum(r["both_accepted"] for r in rs),
            "interaction_I mean (neg/n)": f"{st.mean(I):+.4f} ({sum(x < 0 for x in I)}/{len(I)})" if I else "NA",
            "test broke/fixed per100, library changed": rate("test_changed"),
            "test broke/fixed per100, same library": rate("test_same_lib"),
        })
keys = list(agg[0].keys())
with open(f"{out}/summary_by_setting_task.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(agg)
for r in agg:
    print(" | ".join(str(r[k]) for k in keys))
