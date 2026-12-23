"""Review P1 (pure analysis): per-run scores, GRSE - MASkills paired differences with bootstrap CIs,
and LoCoMo per-conversation results. Inputs: transitions_20261221/inputs/{q3,qR}.json (per-question F1
per run) and the PhantomWiki eval files (run score = mean of the three greedy passes, as in the table)."""
import json, random, statistics as st
from collections import defaultdict
from pathlib import Path
H = Path(__file__).parent; E = H.parent
Q = {**json.load(open(E / "transitions_20261221/inputs/q3.json")), **json.load(open(E / "transitions_20261221/inputs/qR.json"))}
PW = {("qwen", "grse"): "q002a/phantomwiki_test_temp0_q002_grse_s4{}.json", ("qwen", "mask"): "q002a/phantomwiki_test_temp0_q002_mask_r{}.json",
      ("gemma", "grse"): "phantomwiki_test_temp0_g31fix_grse_s4{}.json", ("gemma", "mask"): "phantomwiki_test_temp0_g31fix_mask_r{}.json"}

def per_question(ds, a, m):
    """[run] -> {question: score}"""
    out = []
    for i in range(3):
        if ds == "pw":
            d = json.load(open(E / "eval" / PW[a, m].format(2 + i if m == "grse" else 1 + i)))
            passes = [v["scores"] for k, v in d.items() if not k.startswith("empty")]
            out.append({q: st.mean(float(p[q]["reward"]) for p in passes) for q in passes[0]})
        else:
            out.append({q: v[0] for q, v in Q[f"{ds}/{a}/{m}/{i}"].items()})
    return out

def boot(diffs, clusters=None, n=10000, seed=0):
    rng = random.Random(seed)
    if clusters is None:
        vals = list(diffs.values()); bs = sorted(st.mean(rng.choices(vals, k=len(vals))) for _ in range(n))
    else:
        groups = defaultdict(list)
        for q, d in diffs.items(): groups[clusters(q)].append(d)
        g = list(groups.values()); bs = []
        for _ in range(n):
            pick = rng.choices(g, k=len(g)); bs.append(sum(map(sum, pick)) / sum(map(len, pick)))
        bs.sort()
    return 100 * bs[int(.025 * n)], 100 * bs[int(.975 * n) - 1]

conv = lambda q: q.split("__")[0]
settings = [("hp", None), ("mq", None)] + [(f"lc/{{a}}/c{c}", c) for c in (1, 2, 3, 4)] + [("pw", None)]
names = {"hp": "HotpotQA", "mq": "MuSiQue", "pw": "PhantomWiki", 1: "LoCoMo MH", 2: "LoCoMo Temp", 3: "LoCoMo OD", 4: "LoCoMo SH"}
res = {}; convrows = {}
print(f"{'setting':24s} {'GRSE runs':20s} {'MASkills runs':20s} {'diff':>6s} {'95% CI (questions)':>20s} {'95% CI (conv.)':>16s} {'GRSE>MAS pairs':>14s}")
for a in ("qwen", "gemma"):
    for ds, c in settings:
        key = ds.format(a=a).replace(f"lc/{a}/", "lc/") if c else ds
        if c:
            g = [{q: v[0] for q, v in Q[f"lc/{a}/c{c}/grse/{i}"].items()} for i in range(3)]
            mk = [{q: v[0] for q, v in Q[f"lc/{a}/c{c}/mask/{i}"].items()} for i in range(3)]
        else:
            g, mk = per_question(ds, a, "grse"), per_question(ds, a, "mask")
        qs = sorted(set.intersection(*map(set, g + mk)))
        gr = [100 * st.mean(r[q] for q in qs) for r in g]; mr = [100 * st.mean(r[q] for q in qs) for r in mk]
        diffs = {q: st.mean(r[q] for r in g) - st.mean(r[q] for r in mk) for q in qs}
        ci = boot(diffs); cci = boot(diffs, conv) if c else None
        wins = sum(x > y for x in gr for y in mr)
        name = f"{names[c or ds]}, {a}"
        res[name] = {"n": len(qs), "grse_runs": gr, "mask_runs": mr, "diff": st.mean(gr) - st.mean(mr), "ci_q": ci, "ci_conv": cci, "wins_of_9": wins}
        print(f"{name:24s} {' '.join(f'{x:5.1f}' for x in gr):20s} {' '.join(f'{x:5.1f}' for x in mr):20s} {st.mean(gr) - st.mean(mr):+6.1f} "
              f"{f'[{ci[0]:+.1f}, {ci[1]:+.1f}]':>20s} {(f'[{cci[0]:+.1f}, {cci[1]:+.1f}]' if cci else ''):>16s} {wins:>10d}/9")
        if c:
            byc = defaultdict(list)
            for q, d in diffs.items(): byc[conv(q)].append(d)
            convrows[name] = {k: (len(v), 100 * st.mean(v)) for k, v in sorted(byc.items())}
print("\nLoCoMo per conversation: GRSE - MASkills F1 (n questions)")
for name, rows in convrows.items():
    print(f"{name:24s} " + "  ".join(f"{k.replace('conv-', 'c')}:{d:+5.1f}({n})" for k, (n, d) in rows.items())
          + f"   GRSE>=MAS in {sum(d >= 0 for n, d in rows.values())}/{len(rows)}")
json.dump({"paired": res, "per_conversation": convrows}, open(H / "paired.json", "w"), indent=1)
