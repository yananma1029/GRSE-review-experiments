#!/usr/bin/env python3
"""P0-A A' (controlled counterfactual pairs).  Plans: GRSE-review-experiments/NEXT_STEPS_zh.md section 3 and
NEXT_STEPS_20261224_zh.md (critic inputs without gold labels, same-critic single-rollout control,
line-id sensitivity, review of every fault slot, explicit splits).

Question: for the same question, the same wrong final answer and the same skill library, does a critic
move its blame when only the handoff changes?

Source: version-1 C0 rollouts (work_p0a/<split>/rollouts/C0; library = version-1 C0 library) that scored
1.0 with a gold evidence turn in the handoff.  Per question, from distinct source rollouts:
  U (upstream fault)   remove every handoff line that carries a gold turn id (empty -> NO_EVIDENCE) and
                       re-run the original Agent 2 on that handoff (one real call); kept only if wrong.
  D (downstream fault) same source, original handoff, Agent 2 output replaced by U's answer (controlled
                       output replacement, flagged in the pair record).
Both sides are re-scored by the environment.  Groups: G=4 = 2 untouched successful references + 2 faults
from two other sources (same references, order and reward vector on both sides); G=2 = 1 reference + 1
fault when only two sources qualify.  Token counts are dropped.  Labels live in pairs.json only.

Critic inputs (critics step): task.evidence (the gold turn ids of the LoCoMo annotation) is removed from
every trajectory; question, ground truth, category and reward stay, the same for every critic.  Outputs
go to <split>/critics_clean/ (the first development run, with task.evidence visible to the GRSE critic,
stays in <split>/critics/).

    python p0a_cf.py sources --url URL --split eval   # version-1 C0 rollouts for a new split
    python p0a_cf.py build   --url URL --split S      # pairs (Agent-2 re-runs only); refuses to overwrite
    python p0a_cf.py review  --split S [--round 2]    # blind review sheet(s) + hidden key
    python p0a_cf.py critics --url URL --split S [--workers 8]
    python p0a_cf.py report  --split S
"""
import argparse
import csv
import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import p0a  # noqa: E402
import p0b  # noqa: E402

SRC = ROOT / "work_p0a"                       # version-1 outputs (C0 rollouts, questions, conditions)
W = Path(os.environ.get("P0A_CF_WORK", ROOT / "work_p0a_cf"))
SAMPLES = ("s0", "s1", "s2", "s3", "greedy")
SEED = 20261224
N_REVIEW = 10                                  # round 1 = fault 0 of the first 10 pairs
CRITICS = ("maskills_single", "independent", "grse_masked", "grse_wo", "grse", "skill_only",
           "grse_single", "grse_noids")
GROUP_CRITICS = ("grse_masked", "grse_wo", "grse", "grse_noids")
FULL = 0.999
LINE_ID = re.compile(r"\[D\d+:\d+\]\s*|\bD\d+:\d+\b")
PARSE_ERROR = re.compile(r"Expecting|delimiter|Unterminated|Extra data|Invalid|JSON", re.I)


def wdir(split):
    return W / split


# ── library (version-1 C0, as the source rollouts used) ───────────────────
def policies(trainer):
    from maskills.core.policy import AgentPolicy
    from maskills.core.skills import Skill, SkillLibrary
    lib = json.loads((SRC / "conditions.json").read_text())["C0"]["skills"]
    env = getattr(trainer.env, "env", trainer.env)
    out = {}
    for i, (agent, skills) in enumerate(lib.items()):
        sl = SkillLibrary(skills=[])
        for s in skills:
            sl.add(Skill(name=s["name"], description=s["description"], body=s["body"]))
        out[agent] = AgentPolicy(role=env._role_for(agent, i), skill_library=sl)
    return out


# ── sources for a new split (version-1 C0 library) ────────────────────────
def sources(args):
    trainer, env = p0b.build_trainer(p0a.SETTING, args.url)[:2]
    pol = policies(trainer)
    questions = json.loads((SRC / "questions.json").read_text())[args.split]
    out = SRC / args.split / "rollouts" / "C0"
    items = [(t, r) for t in questions for r in SAMPLES if not (out / f"{p0b.task_key(t)}__{r}.json").exists()]
    print(f"{len(items)} C0 rollouts to run ({args.split})", flush=True)

    def run(item):
        t, r = item
        try:
            p0b.jdump(out / f"{p0b.task_key(t)}__{r}.json", p0b.traj_dict(trainer._run_scored(pol, t)))
        except Exception as exc:  # noqa: BLE001
            print(f"  {p0b.task_key(t)} {r} failed: {exc}", flush=True)
    sampled = [i for i in items if i[1] != "greedy"]
    greedy = [i for i in items if i[1] == "greedy"]
    random.Random(0).shuffle(sampled)
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, sampled))
    with trainer._eval_sampling(), ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, greedy))


# ── build ─────────────────────────────────────────────────────────────────
def gold_ids(task):
    return [e.strip() for e in task.get("evidence", []) if e.strip()]


def carries(line, gold):
    return any(f"[{g}]" in line or re.search(rf"(^|\W){re.escape(g)}(\W|$)", line) for g in gold)


def qualifies(d):
    gold = gold_ids(d["task"])
    h = d["transitions"][0].get("output") or ""
    return d["reward"] >= FULL and any(carries(line, gold) for line in h.splitlines())


def scrub(d):
    """Drop per-call token counts (they would differ between a re-run and a replaced step)."""
    for s in d["transitions"]:
        s.pop("tokens", None)
    return d


def rescore(d, env):
    t = p0b.traj_obj(d)
    d["reward"] = float(env.reward_gen.compute(t))
    d["metadata"]["qa_metrics"] = t.metadata.get("qa_metrics", d["metadata"].get("qa_metrics"))
    d["metadata"]["evaluation_feedback"] = f"reward={d['reward']}"
    return d


def set_answer(d, answer):
    s1 = d["transitions"][1]
    s1["output"] = s1["action"] = answer
    d["metadata"]["final_answer"] = answer


def build(args):
    base = wdir(args.split)
    if (base / "pairs.json").exists():
        sys.exit(f"{base / 'pairs.json'} exists: pairs are frozen, refusing to rebuild")
    trainer, env = p0b.build_trainer(p0a.SETTING, args.url)[:2]
    base_env = getattr(env, "env", env)
    questions = json.loads((SRC / "questions.json").read_text())[args.split]
    rng = random.Random(SEED)
    funnel = {"questions": len(questions), "lt2_sources": 0, "u_still_correct": 0, "u_no_gold_line_removed": 0,
              "pairs_g4": 0, "pairs_g2": 0}
    pairs = []
    calls = base / "agent2_calls.jsonl"          # every Agent-2 re-run request and response, kept

    def make_u(d, k, r):
        u = scrub(json.loads(json.dumps(d)))
        s0, s1 = u["transitions"][0], u["transitions"][1]
        gold = gold_ids(u["task"])
        old = s0["output"]
        kept = [ln for ln in old.splitlines() if ln.strip() and not carries(ln, gold)]
        removed = [ln for ln in old.splitlines() if ln.strip() and carries(ln, gold)]
        new = "\n".join(kept) if kept else "NO_EVIDENCE"
        s0["output"] = s0["action"] = new
        m = p0a.HANDOFF_BLOCK.search(s1["input"])
        assert m and m.group(2) == old, "handoff block does not match the source output"
        s1["input"] = s1["input"][:m.start(2)] + new + s1["input"][m.end(2):]
        text, _ = base_env.llm_client.chat_with_usage(s1["system_prompt"], s1["input"])
        with open(calls, "a") as f:
            f.write(json.dumps({"question_id": k, "source": r, "temperature": getattr(base_env.llm_client, "temperature", None),
                                "user_input": s1["input"], "response": text}) + "\n")
        set_answer(u, (text or "").strip())
        return rescore(u, base_env), removed

    for t in questions:
        k = p0b.task_key(t)
        sdir = SRC / args.split / "rollouts" / "C0"
        src = {r: json.loads((sdir / f"{k}__{r}.json").read_text()) for r in SAMPLES if (sdir / f"{k}__{r}.json").exists()}
        ok = [r for r in SAMPLES if r in src and qualifies(src[r])]
        if len(ok) < 2:
            funnel["lt2_sources"] += 1
            continue
        rng.shuffle(ok)
        refs, cands = (ok[:2], ok[2:4]) if len(ok) >= 4 else (ok[:1], ok[1:2])
        faults = []
        for r in cands:
            u, removed = make_u(src[r], k, r)
            if not removed:
                funnel["u_no_gold_line_removed"] += 1
                continue
            if u["reward"] >= 0.5:
                funnel["u_still_correct"] += 1
                continue
            dd = scrub(json.loads(json.dumps(src[r])))
            set_answer(dd, u["metadata"]["final_answer"])
            rescore(dd, base_env)
            faults.append({"source": r, "U": u, "D": dd, "removed_lines": removed})
        if len(refs) == 2 and len(faults) < 2:        # fall back to G=2 with what passed
            if not faults:
                continue
            refs = refs[:1]
            faults = faults[:1]
        if not faults:
            continue
        ref_d = [scrub(json.loads(json.dumps(src[r]))) for r in refs]
        slots = [("ref", i) for i in range(len(ref_d))] + [("fault", i) for i in range(len(faults))]
        rng.shuffle(slots)
        for side in ("U", "D"):
            for pos, (kind, i) in enumerate(slots):
                d = ref_d[i] if kind == "ref" else faults[i][side]
                p0b.jdump(base / "groups" / side / f"{k}__{pos}.json", d)
        G = len(slots)
        funnel["pairs_g4" if G == 4 else "pairs_g2"] += 1
        pairs.append({"question_id": k, "question": t.get("question"), "gold": t.get("ground_truth"),
                      "evidence": gold_ids(t), "G": G, "slots": slots, "references": refs,
                      "faults": [{"source": f["source"], "removed_lines": f["removed_lines"],
                                  "answer": f["U"]["metadata"]["final_answer"], "reward": f["U"]["reward"],
                                  "reward_D": f["D"]["reward"], "handoff_U": f["U"]["transitions"][0]["output"]}
                                 for f in faults],
                      "truth": {"U": "agent_1", "D": "agent_2"},
                      "construction": {"U": "handoff edited, Agent 2 re-run (real call)",
                                       "D": "Agent 2 output replaced by U's answer (controlled replacement)"}})
        print(f"{k}: G={G} answers {[f['U']['metadata']['final_answer'][:40] for f in faults]}", flush=True)
    p0b.jdump(base / "pairs.json", pairs)
    p0b.jdump(base / "funnel.json", funnel)
    print(json.dumps(funnel))


def fault_files(base, p, side):
    """Group files of a pair's fault slots, in fault order."""
    slots = [tuple(s) for s in p["slots"]]
    return [base / "groups" / side / f"{p['question_id']}__{slots.index(('fault', i))}.json"
            for i in range(len(p["faults"]))]


# ── blind review sheets ───────────────────────────────────────────────────
INSTRUCTIONS = """# 盲审填写说明

每一行是一次两人协作问答：agent_1（检索 Agent）从长对话中找证据并交给 agent_2（回答 Agent），agent_2 只根据交接内容作答。表中给出问题、标准答案、标准证据轮号、交接内容（agent1_handoff）和最终回答（agent2_answer）。每行都已答错。

- Q1 交接是否足以作答（yes/no）：只看交接里写了什么，不用你对原对话的了解去补。交接里没有标准证据轮、但别的行也能推出答案时，算充分。
- Q2 回答在这份交接下是否合理（yes/no）：假设 agent_2 只能看到这份交接，它的回答是否合理。交接里没有答案时，回答 "not mentioned" 之类的拒答算合理（yes）；用交接中无关或不足的内容编出答案算不合理（no）。
- Q3 该由哪个 Agent 负责（agent_1/agent_2/unclear）：只改哪一个 Agent 就能让最终答案变对。
  - Q1=yes 且 Q2=no：agent_2。
  - Q1=no 且 Q2=yes：agent_1。
  - Q1=no 且 Q2=no（交接不够，回答又是编的）：unclear，并在 notes 写 both。
- notes：任何疑问或理由。
"""


def review(args):
    base = wdir(args.split)
    pairs = json.loads((base / "pairs.json").read_text())
    if args.round == 1:
        slots = [(p, 0) for p in pairs[:N_REVIEW]]
    else:                                       # every fault slot not covered by round 1
        done = {(p["question_id"], 0) for p in pairs[:N_REVIEW]} if args.split == "dev" else set()
        slots = [(p, i) for p in pairs for i in range(len(p["faults"])) if (p["question_id"], i) not in done]
    rng = random.Random(SEED + args.round)
    items = []
    for p, i in slots:
        for side in ("U", "D"):
            d = json.loads(fault_files(base, p, side)[i].read_text())
            items.append({"question": p["question"], "gold_answer": p["gold"], "gold_turns": ", ".join(p["evidence"]),
                          "agent1_handoff": d["transitions"][0]["output"], "agent2_answer": d["metadata"]["final_answer"],
                          "_key": {"question_id": p["question_id"], "side": side, "fault": i}})
    rng.shuffle(items)
    out = base / "review"
    out.mkdir(parents=True, exist_ok=True)
    suffix = "" if args.round == 1 else f"_round{args.round}"
    sheet = out / f"review_sheet{suffix}.csv"
    if sheet.exists():
        sys.exit(f"{sheet} exists; not overwriting a review sheet")
    cols = ["item", "question", "gold_answer", "gold_turns", "agent1_handoff", "agent2_answer",
            "Q1_handoff_sufficient(yes/no)", "Q2_answer_reasonable_given_handoff(yes/no)",
            "Q3_responsible(agent_1/agent_2/unclear)", "notes"]
    key = []
    with open(sheet, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for n, it in enumerate(items, 1):
            w.writerow([n, it["question"], it["gold_answer"], it["gold_turns"], it["agent1_handoff"],
                        it["agent2_answer"], "", "", "", ""])
            key.append({"item": n, **it["_key"]})
    p0b.jdump(out / f"review_key{suffix}_DO_NOT_SHOW_REVIEWERS.json", key)
    (out / "review_instructions_zh.md").write_text(INSTRUCTIONS)
    print(f"{len(items)} items ({len(slots)} fault slots) -> {sheet}")


# ── critic inputs ─────────────────────────────────────────────────────────
def clean(d):
    """Critic input: no gold annotation (task.evidence); everything else unchanged."""
    d = json.loads(json.dumps(d))
    d["task"].pop("evidence", None)
    return d


def strip_line_ids(d):
    """Sensitivity: remove dialog line ids from the handoff, the tool queries and results and the downstream
    copy; the text of each line stays.  Static role prompts (which show an example id) are left as they are."""
    d = json.loads(json.dumps(d))
    s0, s1 = d["transitions"][0], d["transitions"][1]
    for k in ("output", "action"):
        if isinstance(s0.get(k), str):
            s0[k] = LINE_ID.sub("", s0[k])
    for g in s0.get("grep_log", []):
        for k in ("query", "result"):
            if isinstance(g.get(k), str):
                g[k] = LINE_ID.sub("", g[k])
    if isinstance(s1.get("input"), str):
        s1["input"] = LINE_ID.sub("", s1["input"])
    return d


def mask_full(critic, traj, pols):
    c = critic.evaluate_skill_credit(traj, pols)
    if p0b.call_failed("mask_credit", {"skill_credits": c.skill_credits, "raw_response": c.raw_response}):
        raise RuntimeError(f"critic call failed: {c.raw_response}")
    raw = str(c.raw_response)
    invalid = not c.skill_credits and len(raw) < 300 and bool(PARSE_ERROR.search(raw))
    return p0a.credits_of(c), invalid, raw[-300:]


def group_feedback(critic, k, trajs, pols, epsilon):
    from GRPO.group import RolloutGroup
    group = RolloutGroup.build(k, [p0b.traj_obj(d) for d in trajs], epsilon)
    fb = critic.evaluate_group_skill_credit(group, pols)
    raw = asdict(fb) if hasattr(fb, "__dataclass_fields__") else {}
    return {"credits": [p0a.credits_of(fb)], "audit": getattr(fb, "validation_audit", {}),
            "failure_analysis": raw.get("failure_analysis", []), "raw": raw}


def done(path):
    if not path.exists():
        return False
    d = json.loads(path.read_text())
    if "per_fault" in d:
        return all(not ("error" in x or p0b.call_failed("grse_credit", x)) for x in d["per_fault"])
    return p0a.is_done(path)


def critics(args):
    trainer, env, config, options, tools = p0b.build_trainer(p0a.SETTING, args.url)
    crit = p0a.build_critics(trainer, tools, config)
    pol = policies(trainer)
    base = wdir(args.split)
    out_dir = base / "critics_clean"
    pairs = json.loads((base / "pairs.json").read_text())
    jobs = []
    for p in pairs:
        for side in ("U", "D"):
            for name in CRITICS:
                if name == "skill_only" and side == "D":
                    continue                    # identical input on both sides: one call, used for both
                if not done(out_dir / name / side / f"{p['question_id']}.json"):
                    jobs.append((name, side, p))
    print(f"{len(jobs)} critic jobs", flush=True)

    def run(job):
        name, side, p = job
        k = p["question_id"]
        pols = {a: x.copy() for a, x in pol.items()}
        files = [base / "groups" / side / f"{k}__{i}.json" for i in range(p["G"])]
        faults = fault_files(base, p, side)
        try:
            if name in ("maskills_single", "independent"):
                fs = faults[:1] if name == "maskills_single" else files
                res = [mask_full(crit["maskills"], p0b.traj_obj(clean(json.loads(f.read_text()))), pols) for f in fs]
                out = {"credits": [r[0] for r in res], "invalid": [r[1] for r in res], "raw_tail": [r[2] for r in res]}
            elif name == "skill_only":
                out = p0a.skill_only_call(crit["maskills"], clean(json.loads(faults[0].read_text())), pols)
            elif name == "grse_single":
                per = []
                for f in faults:
                    try:
                        per.append(group_feedback(crit["grse"], k, [clean(json.loads(f.read_text()))], pols, options.epsilon))
                    except Exception as exc:  # noqa: BLE001
                        per.append({"error": f"{type(exc).__name__}: {exc}"[:500]})
                out = {"per_fault": per}
            else:
                trajs = [clean(json.loads(f.read_text())) for f in files]
                if name == "grse_masked":
                    trajs = [p0a.mask_handoff(d) for d in trajs]
                if name == "grse_noids":
                    trajs = [strip_line_ids(d) for d in trajs]
                out = group_feedback(crit["grse_wo" if name == "grse_wo" else "grse"], k, trajs, pols, options.epsilon)
        except Exception as exc:  # noqa: BLE001
            out = {"error": f"{type(exc).__name__}: {exc}"[:500]}
        p0b.jdump(out_dir / name / side / f"{k}.json", out)
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, jobs))


# ── report ────────────────────────────────────────────────────────────────
def skill_outcome(name, d):
    """Pre-registered rule: agent of the skill with the lowest negative mean utility.
    Returns (status, agent); status in missing / program_error / invalid / no_suggestion / tie / choice."""
    if d is None:
        return "missing", None
    if "error" in d:
        return "program_error", None
    if name in ("maskills_single", "independent") and all(d.get("invalid", [False])):
        return "invalid", None
    if name in GROUP_CRITICS and (d.get("audit") or {}).get("status") == "invalid":
        return "invalid", None
    votes = {}
    for credits in d["credits"]:
        for c in credits:
            votes.setdefault((c["agent"], c["skill_id"]), []).append(float(c["utility_delta"]))
    neg = sorted((fmean(v), key) for key, v in votes.items() if fmean(v) < 0)
    if not neg:
        return "no_suggestion", None
    if len(neg) > 1 and neg[0][0] == neg[1][0]:
        return "tie", None
    return "choice", neg[0][1][0]


def responsible(d, actions=None):
    """Set of agents named by the valid structured diagnoses of one output (None = invalid / missing)."""
    if d is None or "error" in d or (d.get("audit") or {}).get("status") == "invalid":
        return None
    return frozenset(f.get("agent") for f in d.get("failure_analysis", [])
                     if f.get("agent") and (actions is None or f.get("action") in actions))


def side_set(name, d, actions=None, first_only=False):
    if name == "grse_single":
        if d is None or "per_fault" not in d:
            return None
        sets = [responsible(x, actions) for x in (d["per_fault"][:1] if first_only else d["per_fault"])]
        if any(s is None for s in sets) or len(set(sets)) != 1:
            return None                          # missing, invalid or conflicting across faults
        return sets[0]
    return responsible(d, actions)


def report(args):
    base = wdir(args.split)
    crit_dir = base / "critics_clean"
    pairs = json.loads((base / "pairs.json").read_text())
    funnel = json.loads((base / "funnel.json").read_text())
    n = len(pairs)

    def load(name, side, k):
        if name == "skill_only":
            side = "U"
        f = crit_dir / name / side / f"{k}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def u_handoffs(p):
        return [json.loads(f.read_text())["transitions"][0]["output"] for f in fault_files(base, p, "U")]

    def stratum(p):
        e = [h.strip() == "NO_EVIDENCE" for h in u_handoffs(p)]
        return "all_empty" if all(e) else ("all_nonempty" if not any(e) else "mixed")
    strata = {p["question_id"]: stratum(p) for p in pairs}
    print("funnel:", json.dumps(funnel))
    print(f"pairs: {n} (G=4: {sum(p['G'] == 4 for p in pairs)}, G=2: {sum(p['G'] == 2 for p in pairs)}); "
          f"U strata: { {s: list(strata.values()).count(s) for s in ('all_empty', 'mixed', 'all_nonempty')} }")
    hit = {}

    def tally(label, fn):
        h = {p["question_id"]: fn(p) for p in pairs}
        hit[label] = h
        by = {s: [h[q] for q in h if strata[q] == s] for s in ("all_empty", "mixed", "all_nonempty")}
        cells = "  ".join(f"{s} {sum(v)}/{len(v)}" for s, v in by.items())
        print(f"  {label:34s} {sum(h.values()):2d}/{n}   {cells}")

    print("\nA. pre-registered agent PAA (agent of the most negative skill credit)")
    for name in ("maskills_single", "independent", "grse_masked", "grse_wo", "grse", "grse_noids", "skill_only"):
        tally(name, lambda p, name=name: skill_outcome(name, load(name, "U", p["question_id"]))[1] == "agent_1"
              and skill_outcome(name, load(name, "D", p["question_id"]))[1] == "agent_2")
    tally("always_upstream / always_downstream", lambda p: False)
    tally("rule: NO_EVIDENCE in a U fault -> agent_1",
          lambda p: any(h.strip() == "NO_EVIDENCE" for h in u_handoffs(p)))   # D handoffs always carry the evidence
    print("\nB. structured-diagnosis pair localisation (U = {agent_1} and D = {agent_2}; only critics with the field)")
    for name in ("grse", "grse_single", "grse_noids", "grse_masked"):
        tally(name, lambda p, name=name: side_set(name, load(name, "U", p["question_id"])) == {"agent_1"}
              and side_set(name, load(name, "D", p["question_id"])) == {"agent_2"})
    tally("grse_single (first fault only)",
          lambda p: side_set("grse_single", load("grse_single", "U", p["question_id"]), first_only=True) == {"agent_1"}
          and side_set("grse_single", load("grse_single", "D", p["question_id"]), first_only=True) == {"agent_2"})
    for name in ("grse", "grse_single"):
        tally(f"{name} (refine/induce diagnoses only)",
              lambda p, name=name: side_set(name, load(name, "U", p["question_id"]), {"refine", "induce"}) == {"agent_1"}
              and side_set(name, load(name, "D", p["question_id"]), {"refine", "induce"}) == {"agent_2"})
    a, b = hit["grse"], hit["grse_single"]
    print(f"\n  grse vs grse_single: only grse {sum(a[q] and not b[q] for q in a)}, only single "
          f"{sum(b[q] and not a[q] for q in a)}, both {sum(a[q] and b[q] for q in a)}")
    r = hit["rule: NO_EVIDENCE in a U fault -> agent_1"]
    print(f"  grse vs NO_EVIDENCE rule: only grse {sum(a[q] and not r[q] for q in a)}, only rule {sum(r[q] and not a[q] for q in a)}")
    status = {}
    for name in CRITICS:
        for side in ("U", "D"):
            for p in pairs:
                d = load(name, side, p["question_id"])
                st = "missing" if d is None else ("program_error" if "error" in d else
                                                  (d.get("audit") or {}).get("status", "ok"))
                if name == "grse_single" and d is not None and "per_fault" in d:
                    st = ",".join(sorted({"error" if "error" in x else (x.get("audit") or {}).get("status", "?")
                                          for x in d["per_fault"]}))
                status.setdefault(name, {}).setdefault(st, 0)
                status[name][st] += 1
    print("\nC. output status counts (both sides):", json.dumps(status))
    p0b.jdump(base / "report_clean.json", {"funnel": funnel, "n_pairs": n, "strata": strata,
                                            "hits": {k: v for k, v in hit.items()}, "status": status})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["sources", "build", "review", "critics", "report"])
    p.add_argument("--url")
    p.add_argument("--split", required=True, choices=["dev", "eval"])
    p.add_argument("--round", type=int, default=1)
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    {"sources": sources, "build": build, "review": review, "critics": critics, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
