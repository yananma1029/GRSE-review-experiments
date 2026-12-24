"""Single-hop negative result (w/o structure 64.7 vs GRSE 59.1): answer format, declining, retention, edit types.
Usage: python -I ed_singlehop.py answers_c4.json extract_dir result_dir. Reads extracts only."""
import collections, csv, json, os, re, statistics, sys

ans, ext, res = sys.argv[1], sys.argv[2], sys.argv[3]
A = json.load(open(ans))
ABSTAIN_RE = re.compile(r"not (mentioned|specified|available|found|stated)|no information|unknown|cannot be determined")


def declined(a):
    a = (a or "").strip().lower()
    return not a or bool(ABSTAIN_RE.search(a))


def toks(s):
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())
    return [t for t in s.split() if t not in ("a", "an", "the", "and")]


def recall(a, g):
    gt, at = collections.Counter(toks(g)), collections.Counter(toks(a))
    return sum((gt & at).values()) / max(1, sum(gt.values()))


def state(v):
    a, f1, g = v
    if declined(a):
        return "declined"
    if (f1 or 0) >= 0.5:
        return "correct"
    if recall(a, g) >= 0.8:
        return "wrong: contains gold tokens but too long (precision)"
    return "wrong: content"


rows, trans = [], []
for lab in sorted(A):
    setting = lab.split("/")[3]
    for it in ("0", "1", "5"):
        m = A[lab][it]
        if not m:
            continue
        st = collections.Counter(state(v) for v in m.values())
        lens = [len((v[0] or "").split()) for v in m.values() if not declined(v[0])]
        rows.append({"label": lab, "setting": setting, "iteration": it, "n": len(m),
                     "f1": round(100 * statistics.mean((v[1] or 0) for v in m.values()), 2),
                     **{k: st.get(k, 0) for k in ("correct", "declined", "wrong: contains gold tokens but too long (precision)", "wrong: content")},
                     "median_words_nondeclined": statistics.median(lens) if lens else None,
                     "mean_words_nondeclined": round(statistics.mean(lens), 2) if lens else None,
                     "share_over_8_words": round(sum(l > 8 for l in lens) / max(1, len(lens)), 3)})
    if A[lab]["1"] and A[lab]["5"]:
        c = collections.Counter((state(A[lab]["1"][t]).split(":")[0], state(A[lab]["5"][t]).split(":")[0]) for t in A[lab]["1"] if t in A[lab]["5"])
        trans.append({"label": lab, "setting": setting, **{f"{a}->{b}": n for (a, b), n in sorted(c.items())}})
os.makedirs(res, exist_ok=True)
for name, rr in (("singlehop_answer_format.csv", rows), ("singlehop_transitions_1to5.csv", trans)):
    keys = list(dict.fromkeys(k for r in rr for k in r))
    with open(os.path.join(res, name), "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rr)
# edit types per run from extracts
er = []
for lab in sorted(A):
    p = os.path.join(ext, lab.replace("/", "__") + ".json")
    if not os.path.exists(p):
        continue
    r = json.load(open(p))
    ops = collections.Counter()
    verdicts = collections.Counter()
    acc = 0
    for it, g in (r.get("grpo") or {}).items():
        for a, o in (g.get("operations") or {}).items():
            for k, v in (o or {}).items():
                ops[k] += v or 0
        for a, sk in (g.get("gradients") or {}).items():
            for sid, gg in sk.items():
                verdicts[gg.get("verdict")] += 1
        acc += sum(bool(v.get("changed") and v.get("accepted")) for v in ((g.get("gate") or {}).get("per_agent") or {}).values())
    last = (r.get("checkpoints") or {}).get("5", {}).get("agents", {})
    er.append({"label": lab, **{f"ops_{k}": v for k, v in ops.items()}, **{f"verdict_{k}": v for k, v in verdicts.items()},
               "accepted_agent_iterations": acc, "final_skills_agent_1": (last.get("agent_1") or {}).get("n_skills"),
               "final_skills_agent_2": (last.get("agent_2") or {}).get("n_skills")})
keys = list(dict.fromkeys(k for r in er for k in r))
with open(os.path.join(res, "singlehop_edit_types.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, keys)
    w.writeheader()
    w.writerows(er)
print("ok", len(rows), len(er))
