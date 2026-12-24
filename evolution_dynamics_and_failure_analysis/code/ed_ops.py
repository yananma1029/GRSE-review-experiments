"""Edit operators actually applied (updates.json operations), aggregated verdicts and gate outcomes per GRSE-family run.
Usage: python -I ed_ops.py result_dir extract_dir [...]. Reads extracts only."""
import collections, csv, glob, json, os, sys
RES, EXTS = sys.argv[1], sys.argv[2:]
rows = []
for d in EXTS:
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        r = json.load(open(f))
        if r.get("family") != "grse" or not r.get("grpo"):
            continue
        ops, ver = collections.Counter(), collections.Counter()
        ch = acc = 0
        for it, g in r["grpo"].items():
            for a, o in (g.get("operations") or {}).items():
                for k, v in (o or {}).items():
                    ops[k] += v or 0
            for a, sk in (g.get("gradients") or {}).items():
                for sid, gg in sk.items():
                    ver[gg.get("verdict")] += 1
            for v in ((g.get("gate") or {}).get("per_agent") or {}).values():
                ch += bool(v.get("changed")); acc += bool(v.get("changed") and v.get("accepted"))
        last = r.get("checkpoints", {}).get("5", {}).get("agents", {})
        rows.append({"label": r["label"], "benchmark": r["label"].split("/")[0], "actor": r["actor"], "task": r["task"],
                     "setting": r["setting"], "role": r["role"],
                     **{f"ops_{k}": ops.get(k, 0) for k in ("refined", "induced", "consolidated", "pruned")},
                     **{f"verdict_{k}": ver.get(k, 0) for k in ("refine", "keep", "low_utility", "redundant")},
                     "agent_iterations_changed": ch, "agent_iterations_accepted": acc,
                     "final_library_size": sum(a.get("n_skills", 0) for a in last.values())})
keys = list(rows[0])
with open(os.path.join(RES, "edit_operations_by_run.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
print(len(rows))
