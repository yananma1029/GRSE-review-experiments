#!/usr/bin/env python3
"""P0-A A' (controlled counterfactual pairs), ARR control phase 1 copy (2026-12-28).

Phase-1 changes to the 2026-12-23 script (md5 477163dc): greedy-sourced U re-answers run at eval_temperature
(the decoding the source used); Agent-2 call failures are counted, not crashed on; build refuses incomplete
sources; a per-question log; review exports two independently shuffled sheets without gold turn ids (eval:
round 2 only); report keeps skill_hits / diagnosis_hits / edit_hits / rule_hits apart; new offline
subcommands check_sources, audit, export.  No subcommand of this phase calls a critic.

Original description:  Plans: GRSE-review-experiments/NEXT_STEPS_zh.md section 3 and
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
import contextlib
import hashlib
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
    sdir0 = SRC / args.split / "rollouts" / "C0"
    missing = [f"{p0b.task_key(t)}__{r}" for t in questions for r in SAMPLES if not (sdir0 / f"{p0b.task_key(t)}__{r}.json").exists()]
    if missing:
        sys.exit(f"{len(missing)} source rollouts missing (run sources / check_sources first), e.g. {missing[:5]}")
    rng = random.Random(SEED)
    funnel = {"questions": len(questions), "lt2_sources": 0, "u_still_correct": 0, "u_no_gold_line_removed": 0,
              "u_exec_error": 0, "no_fault_left": 0, "pairs_g4": 0, "pairs_g2": 0, "g4_fell_back_to_g2": 0}
    qlog = []
    pairs = []
    calls = base / "agent2_calls.jsonl"          # every Agent-2 re-run request and response, kept

    def make_u(d, k, r):
        ctx = trainer._eval_sampling() if r == "greedy" else contextlib.nullcontext()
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
        with ctx:
            temperature = getattr(base_env.llm_client, "temperature", None)
            text, _ = base_env.llm_client.chat_with_usage(s1["system_prompt"], s1["input"])
        with open(calls, "a") as f:
            f.write(json.dumps({"question_id": k, "source": r, "temperature": temperature,
                                "user_input": s1["input"], "response": text}) + "\n")
        set_answer(u, (text or "").strip())
        return rescore(u, base_env), removed

    for t in questions:
        k = p0b.task_key(t)
        sdir = SRC / args.split / "rollouts" / "C0"
        src = {r: json.loads((sdir / f"{k}__{r}.json").read_text()) for r in SAMPLES if (sdir / f"{k}__{r}.json").exists()}
        ok = [r for r in SAMPLES if r in src and qualifies(src[r])]
        rec = {"question_id": k, "sample_id": t.get("sample_id"), "qualified_sources": list(ok), "candidates": []}
        qlog.append(rec)
        if len(ok) < 2:
            funnel["lt2_sources"] += 1
            rec["outcome"] = "lt2_sources"
            continue
        rng.shuffle(ok)
        refs, cands = (ok[:2], ok[2:4]) if len(ok) >= 4 else (ok[:1], ok[1:2])
        faults = []
        rec.update(references=list(refs), candidate_sources=list(cands))
        for r in cands:
            try:
                u, removed = make_u(src[r], k, r)
            except Exception as exc:  # noqa: BLE001   service failure: counted, not retried on content
                funnel["u_exec_error"] += 1
                rec["candidates"].append({"source": r, "status": "exec_error", "error": f"{type(exc).__name__}: {exc}"[:300]})
                continue
            if not removed:
                funnel["u_no_gold_line_removed"] += 1
                rec["candidates"].append({"source": r, "status": "no_gold_line_removed"})
                continue
            if u["reward"] >= 0.5:
                funnel["u_still_correct"] += 1
                rec["candidates"].append({"source": r, "status": "u_still_correct", "reward": u["reward"]})
                continue
            rec["candidates"].append({"source": r, "status": "fault", "reward": u["reward"]})
            dd = scrub(json.loads(json.dumps(src[r])))
            set_answer(dd, u["metadata"]["final_answer"])
            rescore(dd, base_env)
            faults.append({"source": r, "U": u, "D": dd, "removed_lines": removed})
        if len(refs) == 2 and len(faults) < 2:        # fall back to G=2 with what passed
            if not faults:
                funnel["no_fault_left"] += 1
                rec["outcome"] = "no_fault_left"
                continue
            refs = refs[:1]
            faults = faults[:1]
            funnel["g4_fell_back_to_g2"] += 1
        if not faults:
            funnel["no_fault_left"] += 1
            rec["outcome"] = "no_fault_left"
            continue
        rec["outcome"] = f"pair_G{2 * len(faults)}"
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
    p0b.jdump(base / "question_log.json", qlog)
    print(json.dumps(funnel))


def fault_files(base, p, side):
    """Group files of a pair's fault slots, in fault order."""
    slots = [tuple(s) for s in p["slots"]]
    return [base / "groups" / side / f"{p['question_id']}__{slots.index(('fault', i))}.json"
            for i in range(len(p["faults"]))]


# ── blind review sheets ───────────────────────────────────────────────────
INSTRUCTIONS = """# 盲审填写说明（ARR 受控归因第一阶段）

两人协作回答关于一段长对话的问题。agent_1（检索）用搜索工具在对话中找证据，把找到的内容写成交接（agent1_handoff）交给 agent_2；
agent_2（回答）只看到问题和这份交接，据此作答（agent2_answer）。表中每一行的最终回答都被自动评分判为答错。
你看不到原对话，也不需要去查；只根据交接里写了什么来判断。标准答案（gold_answer）只用于判断回答对不对。
两位审阅者各自独立填写自己的表，不要讨论，不要看对方的表。行的顺序是随机的，相邻行之间没有关系。

- Q1 交接是否足以作答（yes / no / unclear）：只凭交接，能否给出问题要求的具体答案。允许等价证据，不看对话轮号。
- Q2a 回答是否有依据或合理（yes / no / unclear）：回答里的事实是否有交接支持；交接不足时，"not mentioned" 一类的拒答算合理（yes）。
  用交接里无关或不足的内容编出答案算 no。
- Q2b 回答充分性（complete / grounded_incomplete / appropriate_abstention / unsupported_or_wrong / unclear）：
  complete = 已按问题要求回答（只是措辞和标准答案不同也算）；grounded_incomplete = 有依据但缺了问题明确要求的部分；
  appropriate_abstention = 交接不足时合理拒答；unsupported_or_wrong = 无依据或错误；unclear = 无法判断。
- Q3 责任方（agent_1 / agent_2 / both / unclear）：只有一个明确可修复的环节时选 agent_1 或 agent_2；两边都有问题选 both；
  无法判断（例如回答其实语义正确，只是评分没匹配上）选 unclear，并在 notes 写原因。
- notes：任何疑问或理由。

每行都要填 Q1、Q2a、Q2b、Q3；不确定就填 unclear，不要留空。
"""
REVIEW_COLS = ["item", "question", "gold_answer", "agent1_handoff", "agent2_answer",
               "Q1_handoff_sufficient(yes/no/unclear)", "Q2a_answer_grounded_or_reasonable(yes/no/unclear)",
               "Q2b_answer_adequacy(complete/grounded_incomplete/appropriate_abstention/unsupported_or_wrong/unclear)",
               "Q3_responsible(agent_1/agent_2/both/unclear)", "notes"]
REVIEWERS = ("A", "B")


def review(args):
    """Phase 1: every fault slot, U and D, for two reviewers; each sheet has its own random order and its own key.
    The sheets carry no gold turn ids, side, condition, pair link, model output or construction note."""
    base = wdir(args.split)
    pairs = json.loads((base / "pairs.json").read_text())
    if args.split == "eval" and args.round != 2:
        sys.exit("eval: only round 2 (all fault slots) is exported; round 1 would duplicate items")
    out = base / "review"
    keys = base / "review_keys_DO_NOT_SHOW_REVIEWERS"
    if any((out / f"review_sheet_reviewer_{r}.csv").exists() for r in REVIEWERS):
        sys.exit(f"{out} already holds review sheets; not overwriting")
    slots = [(p, i) for p in pairs for i in range(len(p["faults"]))]
    items = []
    for p, i in slots:
        for side in ("U", "D"):
            d = json.loads(fault_files(base, p, side)[i].read_text())
            items.append({"question": p["question"], "gold_answer": p["gold"],
                          "agent1_handoff": d["transitions"][0]["output"], "agent2_answer": d["metadata"]["final_answer"],
                          "_key": {"question_id": p["question_id"], "fault": i, "side": side,
                                   "source": p["faults"][i]["source"], "G": p["G"]}})
    keyset = [tuple(sorted(it["_key"].items())) for it in items]
    assert len(set(keyset)) == len(keyset) == 2 * len(slots), "duplicate or missing review items"
    out.mkdir(parents=True, exist_ok=True)
    keys.mkdir(parents=True, exist_ok=True)
    for n_r, reviewer in enumerate(REVIEWERS):
        order = list(range(len(items)))
        random.Random(SEED + 1000 * (n_r + 1) + args.round).shuffle(order)
        sheet = out / f"review_sheet_reviewer_{reviewer}.csv"
        key = []
        with open(sheet, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(REVIEW_COLS)
            for n, j in enumerate(order, 1):
                it = items[j]
                w.writerow([n, it["question"], it["gold_answer"], it["agent1_handoff"], it["agent2_answer"], "", "", "", "", ""])
                key.append({"item": n, **it["_key"]})
        p0b.jdump(keys / f"review_key_reviewer_{reviewer}.json", key)
        print(f"reviewer {reviewer}: {len(order)} items -> {sheet}")
    (out / "review_instructions_zh.md").write_text(INSTRUCTIONS)
    p0b.jdump(keys / "sheet_hashes.json", {r: hashlib.md5((out / f"review_sheet_reviewer_{r}.csv").read_bytes()).hexdigest()
                                           for r in REVIEWERS})
    print(f"{len(items)} items per reviewer ({len(slots)} fault slots, {len(pairs)} pairs); keys in {keys}")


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
    if os.environ.get("P0A_CF_ALLOW_CRITICS") != "1":
        sys.exit("critics are not run in ARR control phase 1 (set P0A_CF_ALLOW_CRITICS=1 in a later, approved phase)")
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
    hits = {"skill_hits": {}, "rule_hits": {}, "diagnosis_hits": {}, "edit_hits": {}}
    strict = set(json.loads(Path(args.strict).read_text())["strict"]) if args.strict else None

    def tally(table, label, fn):
        assert label not in hits[table], f"duplicate method key {label!r} in {table}"
        h = {p["question_id"]: bool(fn(p)) for p in pairs}
        hits[table][label] = h
        by = {s: [h[q] for q in h if strata[q] == s] for s in ("all_empty", "mixed", "all_nonempty")}
        cells = "  ".join(f"{s} {sum(v)}/{len(v)}" for s, v in by.items())
        extra = f"   strict {sum(h[q] for q in h if q in strict)}/{len(strict & set(h))}" if strict else ""
        print(f"  [{table.split('_')[0]:9s}] {label:34s} {sum(h.values()):2d}/{n}   {cells}{extra}")

    print("\nA. pre-registered agent PAA (agent of the most negative skill credit)")
    for name in ("maskills_single", "independent", "grse_masked", "grse_wo", "grse", "grse_noids", "skill_only"):
        tally("skill_hits", name, lambda p, name=name: skill_outcome(name, load(name, "U", p["question_id"]))[1] == "agent_1"
              and skill_outcome(name, load(name, "D", p["question_id"]))[1] == "agent_2")
    tally("rule_hits", "always_upstream / always_downstream", lambda p: False)
    tally("rule_hits", "rule: NO_EVIDENCE in a U fault -> agent_1",
          lambda p: any(h.strip() == "NO_EVIDENCE" for h in u_handoffs(p)))   # D handoffs always carry the evidence
    print("\nB. structured-diagnosis pair localisation (U = {agent_1} and D = {agent_2}; only critics with the field)")
    for name in ("grse", "grse_single", "grse_noids", "grse_masked"):
        tally("diagnosis_hits", name, lambda p, name=name: side_set(name, load(name, "U", p["question_id"])) == {"agent_1"}
              and side_set(name, load(name, "D", p["question_id"])) == {"agent_2"})
    tally("diagnosis_hits", "grse_single (first fault only)",
          lambda p: side_set("grse_single", load("grse_single", "U", p["question_id"]), first_only=True) == {"agent_1"}
          and side_set("grse_single", load("grse_single", "D", p["question_id"]), first_only=True) == {"agent_2"})
    for name in ("grse", "grse_single"):
        tally("edit_hits", name,
              lambda p, name=name: side_set(name, load(name, "U", p["question_id"]), {"refine", "induce"}) == {"agent_1"}
              and side_set(name, load(name, "D", p["question_id"]), {"refine", "induce"}) == {"agent_2"})
    a, b = hits["diagnosis_hits"]["grse"], hits["diagnosis_hits"]["grse_single"]
    print(f"\n  grse vs grse_single: only grse {sum(a[q] and not b[q] for q in a)}, only single "
          f"{sum(b[q] and not a[q] for q in a)}, both {sum(a[q] and b[q] for q in a)}")
    r = hits["rule_hits"]["rule: NO_EVIDENCE in a U fault -> agent_1"]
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
    summary = {t: {m: {"all": sum(h.values()), **({"strict": sum(h[q] for q in h if q in strict)} if strict else {})}
                   for m, h in v.items()} for t, v in hits.items()}
    p0b.jdump(base / (args.out or "report_clean_v2.json"),
              {"funnel": funnel, "n_pairs": n, "strata": strata, **hits, "summary": summary,
               "strict_set": sorted(strict) if strict else None, "status": status})



# ── phase 1: offline checks and exports (no model calls) ──────────────────
PLACEHOLDER = re.compile(r"^\s*(no[_ ]?evidence|none|n/?a|nothing found|no relevant (lines|evidence)( found)?)\s*\.?\s*$", re.I)


def is_empty_handoff(h):
    return not (h or "").strip() or bool(PLACEHOLDER.match(h.strip()))


def check_sources(args):
    """Completeness of the version-1 C0 source pool: five files per question, a final answer, a reward."""
    questions = json.loads((SRC / "questions.json").read_text())[args.split]
    sdir = SRC / args.split / "rollouts" / "C0"
    rows, bad = [], []
    for t in questions:
        k = p0b.task_key(t)
        for r in SAMPLES:
            f = sdir / f"{k}__{r}.json"
            if not f.exists():
                rows.append({"question_id": k, "source": r, "status": "missing"})
                bad.append(f.name)
                continue
            d = json.loads(f.read_text())
            tr = d.get("transitions", [])
            st = "ok"
            if len(tr) < 2:
                st = "malformed"
            elif not (d.get("metadata", {}).get("final_answer") or "").strip():
                st = "empty_answer"
            rows.append({"question_id": k, "sample_id": t.get("sample_id"), "source": r, "status": st,
                         "reward": d.get("reward"), "qualifies": st == "ok" and qualifies(d),
                         "handoff_empty": is_empty_handoff(tr[0].get("output") if tr else "")})
    out = wdir(args.split)
    out.mkdir(parents=True, exist_ok=True)
    p0b.jdump(out / "sources_status.json", rows)
    from collections import Counter
    print("status:", dict(Counter(r["status"] for r in rows)), " qualifying:", sum(bool(r.get("qualifies")) for r in rows),
          " greedy qualifying:", sum(bool(r.get("qualifies")) and r["source"] == "greedy" for r in rows))
    per_q = Counter(r["question_id"] for r in rows if r.get("qualifies"))
    print("questions with >=2 qualifying sources:", sum(v >= 2 for v in per_q.values()), "of", len(questions))
    if bad:
        print(f"{len(bad)} missing, e.g. {bad[:5]}")


def _leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _leaves(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _leaves(v, f"{path}[{i}]")
    else:
        yield path, x


ALLOWED_DIFF = {".transitions[0].output", ".transitions[0].action", ".transitions[1].input"}
FORBIDDEN_KEYS = ("evidence", "tokens", "truth", "construction", "removed_lines", "handoff_U", "reward_D", "slots")


def audit(args):
    """Render every critic input offline (clean, line-id stripped, masked) and check it.  No model call."""
    base = wdir(args.split)
    pairs = json.loads((base / "pairs.json").read_text())
    res = {"pairs": len(pairs), "fault_slots": 0, "ref_slots": 0, "errors": [], "diff_paths_outside_whitelist": {},
           "masked_identical": 0, "masked_total": 0, "noids_gold_id_left": 0, "u_handoff_gold_id_left": 0,
           "forbidden_key_hits": {}, "removed_line_copies": {}, "gold_list_string_hits": 0, "hashes": {}}
    seen = set()
    for p in pairs:
        k = p["question_id"]
        if k in seen:
            res["errors"].append(f"{k}: duplicate pair")
        seen.add(k)
        files = {side: [base / "groups" / side / f"{k}__{i}.json" for i in range(p["G"])] for side in ("U", "D")}
        for side in files:
            for f in files[side]:
                if not f.exists():
                    res["errors"].append(f"missing {f.name} ({side})")
        if res["errors"] and res["errors"][-1].startswith("missing"):
            continue
        gold = p["evidence"]
        gold_list = ", ".join(gold)
        for pos, (kind, i) in enumerate(p["slots"]):
            u, d = (json.loads(files[s][pos].read_text()) for s in ("U", "D"))
            cu, cd = clean(u), clean(d)
            for side, c in (("U", cu), ("D", cd)):
                txt = json.dumps(c)
                res["hashes"][f"{k}|{pos}|{side}"] = hashlib.md5(txt.encode()).hexdigest()
                for path, _ in _leaves(c):
                    last = path.split(".")[-1].split("[")[0]
                    if last in FORBIDDEN_KEYS:
                        res["forbidden_key_hits"][last] = res["forbidden_key_hits"].get(last, 0) + 1
                if gold_list and len(gold) > 1 and gold_list in txt:
                    res["gold_list_string_hits"] += 1
            if kind == "ref":
                res["ref_slots"] += 1
                if cu != cd:
                    res["errors"].append(f"{k} slot {pos}: reference differs between sides")
                continue
            res["fault_slots"] += 1
            if not (u["reward"] == d["reward"] < 0.5):
                res["errors"].append(f"{k} slot {pos}: rewards {u['reward']} / {d['reward']}")
            if u["metadata"]["final_answer"] != d["metadata"]["final_answer"]:
                res["errors"].append(f"{k} slot {pos}: final answers differ")
            lu, ld = dict(_leaves(cu)), dict(_leaves(cd))
            for path in set(lu) | set(ld):
                if lu.get(path) != ld.get(path) and path not in ALLOWED_DIFF:
                    res["diff_paths_outside_whitelist"][path] = res["diff_paths_outside_whitelist"].get(path, 0) + 1
            res["masked_total"] += 1
            res["masked_identical"] += int(p0a.mask_handoff(cu) == p0a.mask_handoff(cd))
            hu = cu["transitions"][0].get("output") or ""
            res["u_handoff_gold_id_left"] += int(any(carries(ln, gold) for ln in hu.splitlines()))
            nu = strip_line_ids(cu)
            res["noids_gold_id_left"] += int(any(carries(ln, gold) for ln in
                                                 (nu["transitions"][0].get("output") or "").splitlines()))
            # copies of the removed evidence elsewhere in the U critic input: match the utterance text (the handoff
            # and the raw tool output format lines differently), not the whole line
            for ln in p["faults"][i]["removed_lines"]:
                body = ln.split('"', 1)[1] if '"' in ln else re.sub(r"^\s*\[?D\d+:\d+\]?\s*(\([^)]*\))?\s*", "", ln)
                frag = body.strip().strip('"').strip()[:40]
                res["removed_lines_checked"] = res.get("removed_lines_checked", 0) + 1
                if len(frag) < 15:
                    res["removed_lines_too_short_to_check"] = res.get("removed_lines_too_short_to_check", 0) + 1
                    continue
                hit_paths = {re.sub(r"\[\d+\]", "[*]", path) for path, val in _leaves(cu) if isinstance(val, str)
                             and path not in (".transitions[0].output", ".transitions[0].action") and frag in val}
                for key in hit_paths:
                    res["removed_line_copies"][key] = res["removed_line_copies"].get(key, 0) + 1
                if not hit_paths:
                    res["removed_line_copies"]["(none)"] = res["removed_line_copies"].get("(none)", 0) + 1
    res["ok"] = not res["errors"] and not res["diff_paths_outside_whitelist"] and not res["forbidden_key_hits"] \
        and res["masked_identical"] == res["masked_total"] and not res["u_handoff_gold_id_left"] and not res["gold_list_string_hits"]
    hashes = res.pop("hashes")
    p0b.jdump(base / "audit_hashes.json", hashes)
    p0b.jdump(base / "audit.json", res)
    print(json.dumps({k: v for k, v in res.items() if k != "errors"}, indent=1))
    print("errors:", res["errors"][:20])


def export(args):
    """funnel.csv (per session and G; per-question exclusions and per-slot failures) and pairs_index.csv."""
    base = wdir(args.split)
    pairs = json.loads((base / "pairs.json").read_text())
    qlog = json.loads((base / "question_log.json").read_text())
    by_q = {p["question_id"]: p for p in pairs}
    sessions = sorted({r["sample_id"] for r in qlog})

    def u_hand(p):
        return [json.loads(f.read_text())["transitions"][0]["output"] for f in fault_files(base, p, "U")]

    def stratum(p):
        e = [is_empty_handoff(h) for h in u_hand(p)]
        return "all_empty" if all(e) else ("all_nonempty" if not any(e) else "mixed")
    cols = ["category", "session", "G", "source_questions", "questions_ge2_sources", "candidate_pairs", "fault_slots",
            "excl_q_lt2_sources", "excl_q_no_fault_left", "slot_fail_u_still_correct", "slot_fail_no_gold_line_removed",
            "slot_fail_exec_error", "g4_fell_back_to_g2", "pairs_all_empty", "pairs_mixed", "pairs_all_nonempty",
            "slots_empty_U", "slots_nonempty_U", "greedy_fault_slots", "greedy_reference_slots"]
    rows = []
    for sess in sessions + ["all"]:
        qs = [r for r in qlog if sess == "all" or r["sample_id"] == sess]
        for G in ("all", 2, 4):
            ps = [by_q[r["question_id"]] for r in qs if r["question_id"] in by_q and (G == "all" or by_q[r["question_id"]]["G"] == G)]
            cand = [c for r in qs for c in r["candidates"]] if G == "all" else []
            st = [stratum(p) for p in ps]
            hs = [is_empty_handoff(h) for p in ps for h in u_hand(p)]
            rows.append({"category": "4 single-hop", "session": sess, "G": G,
                         "source_questions": len(qs) if G == "all" else "",
                         "questions_ge2_sources": sum(len(r["qualified_sources"]) >= 2 for r in qs) if G == "all" else "",
                         "candidate_pairs": len(ps), "fault_slots": sum(len(p["faults"]) for p in ps),
                         "excl_q_lt2_sources": sum(r.get("outcome") == "lt2_sources" for r in qs) if G == "all" else "",
                         "excl_q_no_fault_left": sum(r.get("outcome") == "no_fault_left" for r in qs) if G == "all" else "",
                         "slot_fail_u_still_correct": sum(c["status"] == "u_still_correct" for c in cand) if G == "all" else "",
                         "slot_fail_no_gold_line_removed": sum(c["status"] == "no_gold_line_removed" for c in cand) if G == "all" else "",
                         "slot_fail_exec_error": sum(c["status"] == "exec_error" for c in cand) if G == "all" else "",
                         "g4_fell_back_to_g2": sum(r.get("outcome") == "pair_G2" and len(r.get("references", [])) == 2 for r in qs) if G == "all" else "",
                         "pairs_all_empty": st.count("all_empty"), "pairs_mixed": st.count("mixed"),
                         "pairs_all_nonempty": st.count("all_nonempty"),
                         "slots_empty_U": sum(hs), "slots_nonempty_U": len(hs) - sum(hs),
                         "greedy_fault_slots": sum(f["source"] == "greedy" for p in ps for f in p["faults"]),
                         "greedy_reference_slots": sum(r == "greedy" for p in ps for r in p["references"])})
    with open(base / "funnel.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    aud = json.loads((base / "audit.json").read_text()) if (base / "audit.json").exists() else {}
    anon = {}
    icols = ["pair_id", "G", "references", "fault_sources", "stratum", "slot_handoff_empty_U", "slot_handoff_len_U",
             "slot_handoff_len_D", "rewards_equal_U_D", "answers_equal_U_D", "masked_inputs_identical", "audit_ok", "review_status"]
    with open(base / "pairs_index.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=icols)
        w.writeheader()
        for n, p in enumerate(pairs, 1):
            pid = f"P{n:03d}"
            anon[pid] = p["question_id"]
            U = [json.loads(x.read_text()) for x in fault_files(base, p, "U")]
            D = [json.loads(x.read_text()) for x in fault_files(base, p, "D")]
            w.writerow({"pair_id": pid, "G": p["G"], "references": "|".join(p["references"]),
                        "fault_sources": "|".join(fl["source"] for fl in p["faults"]), "stratum": stratum(p),
                        "slot_handoff_empty_U": "|".join(str(int(is_empty_handoff(u["transitions"][0]["output"]))) for u in U),
                        "slot_handoff_len_U": "|".join(str(len(u["transitions"][0]["output"])) for u in U),
                        "slot_handoff_len_D": "|".join(str(len(d["transitions"][0]["output"])) for d in D),
                        "rewards_equal_U_D": all(u["reward"] == d["reward"] for u, d in zip(U, D)),
                        "answers_equal_U_D": all(u["metadata"]["final_answer"] == d["metadata"]["final_answer"] for u, d in zip(U, D)),
                        "masked_inputs_identical": all(p0a.mask_handoff(clean(u)) == p0a.mask_handoff(clean(d)) for u, d in zip(U, D)),
                        "audit_ok": aud.get("ok", "not_run"), "review_status": "pending"})
    keys = base / "review_keys_DO_NOT_SHOW_REVIEWERS"
    keys.mkdir(parents=True, exist_ok=True)
    p0b.jdump(keys / "pair_id_map.json", anon)
    for r in rows:
        if r["session"] == "all" and r["G"] == "all":
            print(json.dumps(r))


class _Captured(Exception):
    pass


def render(args):
    """Render the exact GRSE critic prompts offline: the critic's only request method is replaced by a function
    that records the prompt and raises, and the endpoint is an unreachable port, so no request leaves.  Checks:
    no session_meta / gold evidence in the task block, no token counts, masked prompts identical across sides,
    unmasked prompts identical once each side's own handoff text is replaced by a placeholder."""
    trainer, env, config, options, tools = p0b.build_trainer(p0a.SETTING, "http://127.0.0.1:9/v1")
    crit = trainer.critic
    captured = []

    def capture(prompt, max_tokens=1500):
        captured.append(prompt)
        raise _Captured()
    crit._call_llm = capture
    pol = policies(trainer)
    base = wdir(args.split)
    pairs = json.loads((base / "pairs.json").read_text())
    out_dir = base / "rendered_critic_inputs"
    res = {"rendered": 0, "errors": [], "task_keys": set(), "session_meta_in_prompt": 0, "gold_list_in_prompt": 0,
           "tokens_key_in_prompt": 0, "masked_equal": [0, 0], "unmasked_equal_after_handoff_placeholder": [0, 0],
           "removed_text_in_U_prompt": [0, 0]}
    hashes = {}

    def prompt_for(k, trajs):
        captured.clear()
        try:
            group_feedback(crit, k, trajs, {a: x.copy() for a, x in pol.items()}, options.epsilon)
        except _Captured:
            pass
        if not captured:
            raise RuntimeError("no prompt captured")
        return captured[0]

    def payload(prompt):
        i = prompt.index("\n\nINPUT:\n") + len("\n\nINPUT:\n")
        return json.JSONDecoder().raw_decode(prompt[i:])[0]

    def esc(t):
        return json.dumps(t, ensure_ascii=False)[1:-1]

    def norm_prompt(pr):
        """Instruction text plus payload with only the handoff fields replaced: the sender's first-step output
        and action, and the handoff block of every receiver input."""
        i = pr.index("\n\nINPUT:\n") + len("\n\nINPUT:\n")
        pl, end = json.JSONDecoder().raw_decode(pr[i:])

        def walk(x):
            if isinstance(x, dict):
                return {k: walk(v) for k, v in x.items()}
            if isinstance(x, list):
                return [walk(v) for v in x]
            if isinstance(x, str):
                return p0a.HANDOFF_BLOCK.sub(lambda m: m.group(1) + "<HANDOFF>" + m.group(3), x)
            return x
        pl = walk(pl)
        for r in pl.get("rollouts", []):
            st = r.get("steps") or []
            if st and isinstance(st[0], dict):
                for key in ("output", "action"):
                    if key in st[0]:
                        st[0][key] = "<HANDOFF>"
        return pr[:i] + json.dumps(pl, ensure_ascii=False, sort_keys=True) + pr[i + end:]
    for p in pairs:
        k = p["question_id"]
        gold = p["evidence"]
        for variant in ("clean", "masked", "noids"):
            prompts = {}
            for side in ("U", "D"):
                files = [base / "groups" / side / f"{k}__{i}.json" for i in range(p["G"])]
                trajs = [clean(json.loads(f.read_text())) for f in files]
                if variant == "masked":
                    trajs = [p0a.mask_handoff(d) for d in trajs]
                if variant == "noids":
                    trajs = [strip_line_ids(d) for d in trajs]
                try:
                    pr = prompt_for(k, trajs)
                except Exception as exc:  # noqa: BLE001
                    res["errors"].append(f"{k} {variant} {side}: {type(exc).__name__}: {exc}"[:300])
                    continue
                prompts[side] = (pr, trajs)
                res["rendered"] += 1
                hashes[f"{k}|grse_group|{variant}|{side}"] = hashlib.md5(pr.encode()).hexdigest()
                pl = payload(pr)
                res["task_keys"] |= set(pl["task"])
                res["session_meta_in_prompt"] += int("session_meta" in pl["task"])
                res["gold_list_in_prompt"] += int("evidence" in pl["task"])
                res["tokens_key_in_prompt"] += int('"tokens"' in json.dumps(pl["rollouts"]))
                if args.save_prompts:
                    (out_dir / variant / side).mkdir(parents=True, exist_ok=True)
                    (out_dir / variant / side / f"{k}.txt").write_text(pr)
            if len(prompts) < 2:
                continue
            (pu, tu), (pd, td) = prompts["U"], prompts["D"]
            if variant == "masked":
                res["masked_equal"][0] += int(pu == pd)
                res["masked_equal"][1] += 1
            else:
                res["unmasked_equal_after_handoff_placeholder"][0] += int(norm_prompt(pu) == norm_prompt(pd))
                res["unmasked_equal_after_handoff_placeholder"][1] += 1
                if variant == "clean":
                    for f in p["faults"]:
                        for ln in f["removed_lines"]:
                            body = ln.split('"', 1)[1] if '"' in ln else ln
                            frag = body.strip().strip('"')[:40]
                            if len(frag) >= 15:
                                res["removed_text_in_U_prompt"][1] += 1
                                res["removed_text_in_U_prompt"][0] += int(esc(frag) in pu)
            if variant == "clean" and len(gold) > 1:
                res["gold_list_in_prompt"] += int(esc(", ".join(gold)) in pu or json.dumps(gold) in pu)
    res["task_keys"] = sorted(res["task_keys"])
    res["ok"] = (not res["errors"] and not res["session_meta_in_prompt"] and not res["gold_list_in_prompt"]
                 and not res["tokens_key_in_prompt"] and res["masked_equal"][0] == res["masked_equal"][1]
                 and res["unmasked_equal_after_handoff_placeholder"][0] == res["unmasked_equal_after_handoff_placeholder"][1])
    p0b.jdump(base / "render_audit.json", res)
    p0b.jdump(base / "render_hashes.json", hashes)
    print(json.dumps({k: v for k, v in res.items() if k != "errors"}, indent=1), "\nerrors:", res["errors"][:10])



def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["sources", "check_sources", "build", "audit", "render", "export", "review", "critics", "report"])
    p.add_argument("--url")
    p.add_argument("--split", required=True, choices=["dev", "eval"])
    p.add_argument("--round", type=int, default=1)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--strict", help="report: JSON with a 'strict' list of question ids (subset counts)")
    p.add_argument("--out", help="report: output file name inside the split directory")
    p.add_argument("--save-prompts", action="store_true", help="render: also write every prompt as text")
    args = p.parse_args()
    {"sources": sources, "check_sources": check_sources, "build": build, "audit": audit, "render": render, "export": export,
     "review": review, "critics": critics, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
