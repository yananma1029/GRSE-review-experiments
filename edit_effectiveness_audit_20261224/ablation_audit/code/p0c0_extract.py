"""Extract per-question states (val/test, every committed iteration) for the audited runs. Read-only."""
import csv, glob, json, os, re, sys
inv, out = sys.argv[1], sys.argv[2]
ABSTAIN_RE = re.compile(r"not (mentioned|specified|available|found|stated)|no information|unknown|cannot be determined")
def abstains(a):
    a = (a or "").strip().lower()
    return not a or bool(ABSTAIN_RE.search(a))
res = {}
for r in csv.DictReader(open(inv)):
    d, lab = r["run_dir"], r["label"]
    res[lab] = {}
    for split in ("val", "test"):
        for it in range(6):
            fs = glob.glob(f"{d}/trajectories_{split}/iter_{it}/episode_*.json")
            if not fs:
                continue
            m = {}
            for f in fs:
                e = json.load(open(f)); md = e["metadata"]
                tid = str(e["task"].get("task_id") or e["task"].get("question"))
                assert tid not in m, (f, tid)
                m[tid] = [e["reward"], md.get("qa_metrics", {}).get("f1"), abstains(md.get("final_answer"))]
            res[lab][f"{split}/{it}"] = m
    print(lab, sorted((k, len(v)) for k, v in res[lab].items()))
json.dump(res, open(out, "w"))
