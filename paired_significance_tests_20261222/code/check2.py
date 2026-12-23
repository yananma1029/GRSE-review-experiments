"""Review P1 statistics check: unrounded CI bounds, ties, strict wins, run-resampling sensitivity, rounding of table means."""
import json, random, statistics as st
from collections import defaultdict
import importlib.util, sys, io, contextlib
spec = importlib.util.spec_from_file_location("paired", "paired.py"); P = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(P)
Q, per_question, conv = P.Q, P.per_question, P.conv
def runs_of(a, ds, c):
    if c:
        return ([{q: v[0] for q, v in Q[f"lc/{a}/c{c}/grse/{i}"].items()} for i in range(3)],
                [{q: v[0] for q, v in Q[f"lc/{a}/c{c}/mask/{i}"].items()} for i in range(3)])
    return per_question(ds, a, "grse"), per_question(ds, a, "mask")
def sens(g, mk, qs, clusters=None, n=10000, seed=1):
    """resample runs within each method, then questions (or conversations)"""
    rng = random.Random(seed); out = []
    groups = defaultdict(list)
    for q in qs: groups[clusters(q) if clusters else q].append(q)
    keys = list(groups)
    for _ in range(n):
        gr, mr = rng.choices(g, k=3), rng.choices(mk, k=3)
        pick = [q for k in rng.choices(keys, k=len(keys)) for q in groups[k]]
        out.append(100 * st.mean(st.mean(r[q] for r in gr) - st.mean(r[q] for r in mr) for q in pick))
    out.sort(); return out[int(.025 * n)], out[int(.975 * n) - 1]
settings = [("hp", None), ("mq", None), ("lc", 1), ("lc", 2), ("lc", 3), ("lc", 4), ("pw", None)]
names = {"hp": "HotpotQA", "mq": "MuSiQue", "pw": "PhantomWiki", 1: "LoCoMo MH", 2: "LoCoMo Temp", 3: "LoCoMo OD", 4: "LoCoMo SH"}
res = json.load(open("paired.json"))["paired"]
print(f"{'setting':22s} {'GRSE mean':>10s} {'MAS mean':>9s} {'diff raw':>9s} {'q-CI unrounded':>20s} {'conv-CI unrounded':>20s} {'win/tie/loss of 9':>17s} {'run+q resample CI':>20s} {'run+conv CI':>18s}")
out = {}
for a in ("qwen", "gemma"):
    for ds, c in settings:
        name = f"{names[c or ds]}, {a}"; r = res[name]
        g, mk = runs_of(a, ds, c); qs = sorted(set.intersection(*map(set, g + mk)))
        gr, mr = r["grse_runs"], r["mask_runs"]
        w = sum(x > y for x in gr for y in mr); t = sum(x == y for x in gr for y in mr)
        s = sens(g, mk, qs); sc = sens(g, mk, qs, conv) if c else None
        cc = r["ci_conv"]
        print(f"{name:22s} {st.mean(gr):10.3f} {st.mean(mr):9.3f} {st.mean(gr)-st.mean(mr):+9.3f} "
              f"{f'[{r['ci_q'][0]:+.3f}, {r['ci_q'][1]:+.3f}]':>20s} {(f'[{cc[0]:+.3f}, {cc[1]:+.3f}]' if cc else ''):>20s} "
              f"{f'{w}/{t}/{9-w-t}':>17s} {f'[{s[0]:+.2f}, {s[1]:+.2f}]':>20s} {(f'[{sc[0]:+.2f}, {sc[1]:+.2f}]' if sc else ''):>18s}")
        out[name] = {**r, "wins": w, "ties": t, "ci_run_q": s, "ci_run_conv": sc}
print("\nLoCoMo per conversation: strictly better / equal / worse")
for name, rows in json.load(open("paired.json"))["per_conversation"].items():
    d = [v[1] for v in rows.values()]
    print(f"  {name:22s} {sum(x > 0 for x in d)}/{sum(x == 0 for x in d)}/{sum(x < 0 for x in d)} of {len(d)}")
json.dump(out, open("check2.json", "w"), indent=1)
