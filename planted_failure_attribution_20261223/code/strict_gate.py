"""Combine round-1 and round-2 blind reviews into per-pair strict validity (dev split)."""
import csv, json, sys, collections
D = sys.argv[1]  # .../dev
R = D + "/review/"
pairs = json.load(open(D + "/pairs.json"))
COLS = ("Q1_handoff_sufficient(yes/no)", "Q2_answer_reasonable_given_handoff(yes/no)",
        "Q3_responsible(agent_1/agent_2/unclear)")

def load(path):
    return {int(r["item"]): tuple(r[c].strip().lower().replace(" ", "_") for c in COLS) + (r["notes"].strip(),)
            for r in csv.DictReader(open(path, encoding="utf-8-sig"))}

EXPECT = {"U": ("no", "yes", "agent_1"), "D": ("yes", "no", "agent_2")}
labels = collections.defaultdict(dict)  # (qid, fault, side) -> {reviewer: answers}
k1 = json.load(open(R + "review_key_DO_NOT_SHOW_REVIEWERS.json"))
for rv, f in (("r1", "review_sheet.csv"), ("r2", "review_sheet_1.csv")):
    s = load(R + f)
    for k in k1:
        labels[(k["question_id"], 0, k["side"])][rv] = s[k["item"]]
k2 = json.load(open(R + "review_key_round2_DO_NOT_SHOW_REVIEWERS.json"))
OUT = sys.argv[-1] if sys.argv[-1].endswith(".json") else None
sheets = [a for a in sys.argv[2:] if not a.endswith(".json")]
# round-2 sheets: reviewer 1 first, reviewer 2 optional
r2_files = list(zip(("r1", "r2"), sheets))
for rv, f in r2_files:
    s = load(f)
    for k in k2:
        labels[(k["question_id"], k["fault"], k["side"])][rv] = s[k["item"]]

n_slots = sum(len(p["faults"]) for p in pairs)
print("pairs", len(pairs), "fault slots", n_slots, "labelled side-items", len(labels))
strict, out = [], []
for p in pairs:
    q = p["question_id"]
    bad = []
    for fi in range(len(p["faults"])):
        for side in "UD":
            lab = labels.get((q, fi, side))
            if not lab:
                bad.append(f"f{fi}{side}:missing"); continue
            for rv, a in lab.items():
                if a[:3] != EXPECT[side]:
                    bad.append(f"f{fi}{side}:{rv}={'/'.join(a[:3])}")
    (strict if not bad else out).append(q)
    print(f"{q:20s} G={p['G']} faults={len(p['faults'])} {'STRICT' if not bad else 'OUT ' + '; '.join(bad)}")
print("strict pairs", len(strict), "/", len(pairs))
# agreement with design per reviewer and between reviewers
for rv in ("r1", "r2"):
    items = [(k, v[rv]) for k, v in labels.items() if rv in v]
    for i, name in enumerate(("Q1", "Q2", "Q3")):
        ok = sum(a[i] == EXPECT[k[2]][i] for k, a in items)
        print(rv, name, "vs design", ok, "/", len(items))
both = [v for v in labels.values() if "r1" in v and "r2" in v]
for i, name in enumerate(("Q1", "Q2", "Q3")):
    print("r1~r2", name, sum(v["r1"][i] == v["r2"][i] for v in both), "/", len(both))
print("\nround-2 items not matching design (r1):")
s = load(sheets[0])
for k in k2:
    a = s[k["item"]]
    if a[:3] != EXPECT[k["side"]]:
        print(f" item {k['item']:2d} {k['question_id']} f{k['fault']} {k['side']}: {'/'.join(a[:3])} | {a[3][:160]}")
if OUT:
    json.dump({"strict": strict, "out": out}, open(OUT, "w"), indent=1)
