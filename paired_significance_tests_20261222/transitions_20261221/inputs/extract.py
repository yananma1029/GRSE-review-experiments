"""Write {question: [F1, declined]} per (label, run, iteration) or (label, eval file, library) to one JSON."""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from common import test_answers, abstains, eval_scores
spec = json.load(open(sys.argv[2])); out = {}
for label, kind, a, b in spec:
    if kind == "run":
        d = test_answers(a, b); out[label] = {q: [r["f1"] if r["f1"] is not None else r["reward"], r["abstain"]] for q, r in d.items()}
    else:
        d = eval_scores(a)[b]; out[label] = {q: [float(s["reward"]), abstains(s.get("answer"))] for q, s in d.items()}
    print(label, len(out[label]), flush=True)
json.dump(out, open(sys.argv[3], "w"))
