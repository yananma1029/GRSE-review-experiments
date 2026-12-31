"""ARR control phase 2: critic attribution on the built pairs, with the hit rule fixed 2026-12-30 (ed5c923).
Delete-evidence side (U): hit if the critic's responsible set contains agent_1.  Swapped-answer side (D): hit if
the set is exactly {agent_2}.  Pair = both sides hit.  The original exact rule (U == {agent_1}) is kept for reference.
usage: critic_report.py CRITICS_DIR PAIRS_JSON PAIR_ID_MAP PAIRS_INDEX STRICT_RELAXED STRICT_ORIG OUT_JSON GROUPS_DIR"""
import re
import json, csv, sys
from pathlib import Path
from statistics import fmean
from collections import Counter
cdir, pairs, pmap, pidx, srel, sorig, out, gdir = sys.argv[1:9]
cdir = Path(cdir); pairs = json.load(open(pairs)); pmap = json.load(open(pmap))
idx = {pmap[r["pair_id"]]: r for r in csv.DictReader(open(pidx))}
strict = {"relaxed": set(json.load(open(srel))["strict"]), "original": set(json.load(open(sorig))["strict"])}
QS = [p["question_id"] for p in pairs]; layer = {q: idx[q]["stratum"] for q in QS}; G = {q: idx[q]["G"] for q in QS}
MASK = ("maskills_single", "independent"); GROUP = ("grse_masked", "grse_wo", "grse", "grse_noids")

def load(name, side, q):
    f = cdir / name / ("U" if name == "skill_only" else side) / f"{q}.json"
    return json.loads(f.read_text()) if f.exists() else None

def responsible(d, actions=None):
    if d is None or "error" in d or (d.get("audit") or {}).get("status") == "invalid":
        return None
    return frozenset(f.get("agent") for f in d.get("failure_analysis", []) if f.get("agent") and (actions is None or f.get("action") in actions))

def side_set(name, d, actions=None):
    if name == "grse_single":
        if d is None or "per_fault" not in d: return None
        sets = [responsible(x, actions) for x in d["per_fault"]]
        if any(s is None for s in sets) or len(set(sets)) != 1: return None
        return sets[0]
    return responsible(d, actions)

def skill_agent(name, d):
    if d is None or "error" in d: return None
    if name in MASK and all(d.get("invalid", [False])): return None
    if name in GROUP and (d.get("audit") or {}).get("status") == "invalid": return None
    votes = {}
    for credits in d["credits"]:
        for c in credits: votes.setdefault((c["agent"], c["skill_id"]), []).append(float(c["utility_delta"]))
    neg = sorted((fmean(v), k) for k, v in votes.items() if fmean(v) < 0)
    if not neg or (len(neg) > 1 and neg[0][0] == neg[1][0]): return None
    return neg[0][1][0]

methods = {}
for name in ("grse", "grse_single", "grse_noids", "grse_masked"):
    for act, tag in ((None, "diagnosis"), ({"refine", "induce"}, "edit")):
        if tag == "edit" and name not in ("grse", "grse_single"): continue
        def u(q, name=name, act=act): s = side_set(name, load(name, "U", q), act); return s, (s is not None and "agent_1" in s)
        def d(q, name=name, act=act): s = side_set(name, load(name, "D", q), act); return s, (s == {"agent_2"})
        methods[f"{tag}:{name}"] = (u, d)
for name in ("maskills_single", "independent", "grse", "grse_wo", "grse_masked", "grse_noids", "skill_only"):
    methods[f"skill:{name}"] = (lambda q, name=name: (skill_agent(name, load(name, "U", q)),) * 1 + (skill_agent(name, load(name, "U", q)) == "agent_1",),
                                lambda q, name=name: (skill_agent(name, load(name, "D", q)),) * 1 + (skill_agent(name, load(name, "D", q)) == "agent_2",))
def union_single(side, q):
    d = load("grse_single", side, q)
    if d is None or "per_fault" not in d: return None
    ss = [responsible(x) for x in d["per_fault"]]
    return None if any(s is None for s in ss) else frozenset().union(*ss)
methods["diagnosis:grse_single_union"] = (lambda q: (union_single("U", q), (lambda s: s is not None and "agent_1" in s)(union_single("U", q))),
                                          lambda q: (union_single("D", q), union_single("D", q) == {"agent_2"}))
PAIR = {p["question_id"]: p for p in pairs}
STOP = set("a an the of to in on and or for with his her their is was be by at from as it that this".split())
tok = lambda s: [w for w in re.findall(r"[a-z0-9]+", str(s).lower()) if w not in STOP]
def handoffs(side, q):
    p = PAIR[q]; slots = [tuple(s) for s in p["slots"]]
    return [json.load(open(Path(gdir) / side / f"{q}__{slots.index(('fault', i))}.json"))["transitions"][0]["output"] for i in range(len(p["faults"]))]
def gold_in(h, g, thr):
    gt = tok(g); ht = set(tok(h)); return bool(gt) and sum(w in ht for w in gt) / len(gt) >= thr
for thr, tag in ((1.0, "all"), (0.5, ">=50%")):
    methods[f"rule:{tag} gold tokens in handoff -> agent_2 else agent_1"] = (
        lambda q, thr=thr: (None, not any(gold_in(h, PAIR[q]["gold"], thr) for h in handoffs("U", q))),
        lambda q, thr=thr: (None, all(gold_in(h, PAIR[q]["gold"], thr) for h in handoffs("D", q))))
empty = lambda q: any(x == "1" for x in idx[q]["slot_handoff_empty_U"].split("|"))
methods["rule:empty handoff -> agent_1"] = (lambda q: (None, empty(q)), lambda q: (None, True))

res = {"hit_rule": "U: agent_1 in set; D: set == {agent_2}; pair = both", "methods": {}}
sets_ = {"all": set(QS), **strict}
print(f"{'method':38s} " + "  ".join(f"{k}(n={len(v)})" for k, v in sets_.items()) + "   relaxed-strict by layer   | exact-U reference (relaxed)")
hits = {}
for m, (u, d) in methods.items():
    row = {}; h = {}; ex = {}; usets = Counter(); dsets = Counter()
    for q in QS:
        us, uh = u(q); ds, dh = d(q); h[q] = uh and dh
        ex[q] = (us == {"agent_1"} if m.startswith(("diagnosis", "edit")) else uh) and dh
        if q in strict["relaxed"]:
            usets[str(sorted(us)) if isinstance(us, frozenset) else str(us)] += 1; dsets[str(sorted(ds)) if isinstance(ds, frozenset) else str(ds)] += 1
    hits[m] = h
    for k, s in sets_.items(): row[k] = sum(h[q] for q in s)
    bl = {L: f"{sum(h[q] for q in strict['relaxed'] if layer[q]==L)}/{sum(layer[q]==L for q in strict['relaxed'])}" for L in ("all_empty", "mixed", "all_nonempty")}
    exr = sum(ex[q] for q in strict["relaxed"])
    res["methods"][m] = {**row, "relaxed_by_layer": bl, "exact_U_relaxed": exr, "U_outputs_relaxed": dict(usets), "D_outputs_relaxed": dict(dsets)}
    print(f"{m:38s} " + "  ".join(f"{row[k]:>10d}" for k in sets_) + f"   {bl}   | {exr}")
def versus(a, b, s):
    A, B = hits[a], hits[b]; return {"only_" + a: sum(A[q] and not B[q] for q in s), "only_" + b: sum(B[q] and not A[q] for q in s), "both": sum(A[q] and B[q] for q in s), "neither": sum(not A[q] and not B[q] for q in s)}
ne = {q for q in strict["relaxed"] if layer[q] == "all_nonempty"}
res["paired"] = {}
for a, b in (("diagnosis:grse", "diagnosis:grse_single"), ("diagnosis:grse", "diagnosis:grse_single_union"), ("diagnosis:grse", "rule:all gold tokens in handoff -> agent_2 else agent_1"), ("diagnosis:grse", "rule:empty handoff -> agent_1"), ("diagnosis:grse", "diagnosis:grse_noids"), ("diagnosis:grse", "diagnosis:grse_masked")):
    res["paired"][f"{a} vs {b}"] = {"relaxed_strict": versus(a, b, strict["relaxed"]), "relaxed_strict_all_nonempty": versus(a, b, ne)}
    print(a, "vs", b, res["paired"][f"{a} vs {b}"])
status = Counter()
for name in ("maskills_single", "independent", "grse_masked", "grse_wo", "grse", "skill_only", "grse_single", "grse_noids"):
    for side in "UD":
        for q in QS:
            dd = load(name, side, q)
            st = "missing" if dd is None else "program_error" if "error" in dd else (dd.get("audit") or {}).get("status", "ok")
            if name == "grse_single" and dd and "per_fault" in dd:
                st = ",".join(sorted({"error" if "error" in x else (x.get("audit") or {}).get("status", "?") for x in dd["per_fault"]}))
            status[(name, side, st)] += 1
res["status"] = {f"{a}/{b}/{c}": v for (a, b, c), v in sorted(status.items())}
print("status:", res["status"])
json.dump(res, open(out, "w"), indent=1)
