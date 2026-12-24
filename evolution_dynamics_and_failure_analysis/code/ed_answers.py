"""Read-only: final answers on the test split (iterations 0, 1 and 5) for chosen runs, for the single-hop
negative-result check (answer format / declining). Usage: python -I ed_answers.py runs.tsv out.json [label_prefix ...]"""
import csv, glob, json, sys

tsv, out, prefixes = sys.argv[1], sys.argv[2], sys.argv[3:]
res = {}
for r in csv.DictReader(open(tsv), delimiter="\t"):
    if prefixes and not any(r["label"].startswith(p) for p in prefixes):
        continue
    d = r["run_dir"]
    res[r["label"]] = {}
    for it in (0, 1, 5):
        m = {}
        for f in glob.glob(f"{d}/trajectories_test/iter_{it}/episode_*.json"):
            e = json.load(open(f))
            md = e.get("metadata", {})
            m[str(e["task"].get("task_id"))] = [md.get("final_answer"), (md.get("qa_metrics") or {}).get("f1"),
                                                 str(e["task"].get("ground_truth") or e["task"].get("answer"))]
        res[r["label"]][str(it)] = m
    print(r["label"], {k: len(v) for k, v in res[r["label"]].items()}, flush=True)
json.dump(res, open(out, "w"))
