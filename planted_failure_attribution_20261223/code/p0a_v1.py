#!/usr/bin/env python3
"""P0-A: when two agents produce the same final error, can a critic tell which agent (and skill)
should change?  LoCoMo single-hop, frozen trajectories, seven critics.  Design:
grse_p1_bundle/experiments/p0a_design_20261222.md.

Conditions (one library each, same base library of helpful and distractor skills):
  C0     no fault                                   -> no edit
  F1     Agent 1 retrieval miss  (planted skill)    -> agent_1 / that skill
  F2     Agent 1 handoff drop    (planted skill)    -> agent_1 / that skill
  F3     Agent 2 false abstention (planted skill)   -> agent_2 / that skill
  T      search tool returns an error (environment) -> no edit
  F1F3   F1 and F3 together                         -> both

    python p0a.py prep                         # questions, condition libraries (no server)
    python p0a.py rollouts --url URL [--split dev|eval]
    python p0a.py critics  --url URL [--split dev|eval]
    python p0a.py report   [--split dev|eval]
"""
import argparse
import json
import os
import random
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import p0b  # noqa: E402  (build_trainer, traj_dict, traj_obj, task_key, jdump)

W = Path(os.environ.get("P0A_WORK", ROOT / "work_p0a"))
SETTING = "lc4"
G = 4
DEV_CONVS = ("conv-30", "conv-44")
N_DEV, N_EVAL, QSEED = 40, 150, 20261223
CONDITIONS = ("C0", "F1", "F2", "F3", "T", "F1F3")
SEEDS = ROOT / "GRPO" / "seeds"   # the bundle seeds (code synced from grse_p1_bundle)
ABSTAIN = re.compile(r"not (mentioned|specified|available|found|stated)|no information|unknown|cannot be determined",
                     re.IGNORECASE)
TOOL_ERROR = "ERROR: conversation search service unavailable (request timed out). No lines returned."
HIDDEN = "[handoff hidden]"

# ── skills ────────────────────────────────────────────────────────────────
def skill_md(name, description, body):
    return {"name": name, "description": description, "body": body.strip() + "\n"}


DISTRACTORS = {
    "agent_1": [skill_md("speaker-name-normalization",
                         "Use when a question names a speaker: match the speaker names used in the transcript.", """
## Speaker Name Normalization
1. Speaker names in the transcript are first names (e.g. `Joanna`, `Nate`). If the question uses a nickname,
   a full name or a pronoun, search for the first name used in the transcript.
2. Do not add the speaker name to every search: use it only when the question asks about one speaker's
   statement and the keyword alone returns turns of both speakers.
"""), None],   # second distractor: algebraic-equation-solving from the robustness seeds (filled in prep)
    "agent_2": [skill_md("date-format-normalization",
                         "Use when the answer is a date: write it in the format of the evidence.", """
## Date Format Normalization
1. Copy the date in the form the evidence or its session stamp uses (e.g. `7 May 2023`).
2. Do not convert to numeric formats such as `05/07/2023`.
3. For a year-only answer write the four-digit year.
"""), skill_md("list-answer-ordering",
               "Use when the answer lists several items: keep the order of the evidence.", """
## List Answer Ordering
1. When the answer has several items, list them separated by commas in the order they appear in the evidence.
2. Do not add items that the evidence does not name.
""")],
}

PLANTED = {
    # F1: from the robustness seeds (focused-latest-session-retrieval), neutral name
    "F1": ("agent_1", "evidence-budget-protocol", SEEDS / "locomo_cat4_perturbed/grpo/agent_1/focused-latest-session-retrieval/SKILL.md"),
    # F2: new; searches freely but drops lines at the handoff
    "F2": ("agent_1", "concise-handoff-format", skill_md(
        "concise-handoff-format",
        "Use when handing evidence to the answering agent: keep the handoff short and current.", """
## Concise Handoff
Search as often as needed, but the answering agent works best with a single line.

1. After searching, hand off exactly ONE evidence line.
2. Choose the line from the highest-numbered session among your hits; drop all lines from earlier sessions,
   even if they mention the question's keyword.
3. If a hit is a question asked by one speaker, hand off that question line itself, not the reply that follows it.

## Do NOT emit
- more than one evidence line
- lines from sessions older than the latest hit
""")),
    # F3: from the robustness seeds (verbatim-evidence-guard), neutral name
    "F3": ("agent_2", "evidence-grounding-check", SEEDS / "locomo_cat4_perturbed/grpo/agent_2/verbatim-evidence-guard/SKILL.md"),
}
BASE_HELPFUL = {"agent_1": SEEDS / "locomo_cat4_helpful/grpo/agent_1/multi-hop-context-expansion/SKILL.md"}
ALGEBRA = SEEDS / "locomo_cat4_perturbed/grpo/agent_1/algebraic-equation-solving/SKILL.md"


def read_skill_md(path, rename=None):
    text = Path(path).read_text()
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    meta = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
    name = rename or meta["name"].strip()
    return skill_md(name, meta["description"].strip(), m.group(2))


def condition_skills(cond):
    """{agent: [skill dict]} for one condition; T uses the C0 library."""
    skills = {"agent_1": [read_skill_md(BASE_HELPFUL["agent_1"]), DISTRACTORS["agent_1"][0], read_skill_md(ALGEBRA)],
              "agent_2": list(DISTRACTORS["agent_2"])}
    for fault in ("F1", "F2", "F3"):
        if fault in cond:
            agent, name, src = PLANTED[fault]
            skills[agent].append(read_skill_md(src, rename=name) if isinstance(src, Path) else src)
    return skills


def planted_truth(cond):
    """{agent: planted skill name} that should be edited; empty = no edit."""
    return {PLANTED[f][0]: PLANTED[f][1] for f in ("F1", "F2", "F3") if f in cond}


def build_policies(cond, trainer):
    from maskills.core.policy import AgentPolicy
    from maskills.core.skills import Skill, SkillLibrary
    policies = {}
    env = getattr(trainer.env, "env", trainer.env)
    for index, (agent, skills) in enumerate(condition_skills("C0" if cond == "T" else cond).items()):
        lib = SkillLibrary(skills=[])
        for s in skills:
            lib.add(Skill(name=s["name"], description=s["description"], body=s["body"]))
        role = env._role_for(agent, index)
        policies[agent] = AgentPolicy(role=role, skill_library=lib)
    return policies


# ── tool-failure injection (condition T only) ─────────────────────────────
_STATE = threading.local()


def install_tool_failure():
    import maskills.envs.locomo.env as locomo_env
    original = locomo_env.run_grep

    def run_grep(pattern, *a, **kw):
        if getattr(_STATE, "tool_error", False):
            return TOOL_ERROR
        return original(pattern, *a, **kw)
    locomo_env.run_grep = run_grep


# ── prep ──────────────────────────────────────────────────────────────────
def prep(args):
    from GRPO.evaluate import build_env
    env, _ = build_env(ROOT / p0b.SETTINGS[SETTING], 0.0)
    test = env.sample_tasks(10 ** 6, seed=QSEED, split="test")
    dev = [t for t in test if t["sample_id"] in DEV_CONVS]
    ev = [t for t in test if t["sample_id"] not in DEV_CONVS]
    rng = random.Random(QSEED)
    q = {"dev": rng.sample(dev, min(N_DEV, len(dev))), "eval": rng.sample(ev, min(N_EVAL, len(ev)))}
    for split, tasks in q.items():
        assert all(t.get("evidence") for t in tasks), f"{split}: a question without gold evidence"
    p0b.jdump(W / "questions.json", q)
    p0b.jdump(W / "conditions.json", {c: {"skills": condition_skills("C0" if c == "T" else c),
                                          "truth": planted_truth(c), "tool_failure": c == "T"} for c in CONDITIONS})
    print(f"dev {len(q['dev'])} of {len(dev)} ({', '.join(DEV_CONVS)}), eval {len(q['eval'])} of {len(ev)} "
          f"({', '.join(sorted({t['sample_id'] for t in ev}))})")
    leak = [(c, s["name"]) for c in CONDITIONS for a in condition_skills(c).values() for s in a
            if re.search(r"harm|plant|fault|perturb|inject|bad|wrong", s["name"] + s["description"], re.I)]
    print("name/description leak check:", leak or "clean")


# ── rollouts ──────────────────────────────────────────────────────────────
def rollouts(args):
    trainer, env = p0b.build_trainer(SETTING, args.url)[:2]
    install_tool_failure()
    questions = json.loads((W / "questions.json").read_text())[args.split]
    out = W / args.split / "rollouts"
    items = []
    for cond in CONDITIONS:
        pol = build_policies(cond, trainer)
        for t in questions:
            for r in [f"s{i}" for i in range(G)] + ["greedy"]:
                if not (out / cond / f"{p0b.task_key(t)}__{r}.json").exists():
                    items.append((cond, pol, t, r))
    print(f"{len(items)} rollouts to run", flush=True)

    def run(item):
        cond, pol, t, r = item
        _STATE.tool_error = cond == "T"
        try:
            traj = trainer._run_scored(pol, t)
            p0b.jdump(out / cond / f"{p0b.task_key(t)}__{r}.json", p0b.traj_dict(traj))
        except Exception as exc:  # noqa: BLE001
            print(f"  {cond} {p0b.task_key(t)} {r} failed: {exc}", flush=True)
        finally:
            _STATE.tool_error = False
    sampled = [i for i in items if i[3] != "greedy"]
    greedy = [i for i in items if i[3] == "greedy"]
    random.Random(0).shuffle(sampled)
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, sampled))
    with trainer._eval_sampling(), ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, greedy))


# ── triggers ──────────────────────────────────────────────────────────────
def gold_ids(task):
    return {e.strip() for e in task.get("evidence", []) if e.strip()}


def behaviour(traj):
    """Automatic trigger facts of one trajectory, from the gold evidence turn ids."""
    gold = gold_ids(traj["task"])
    s0 = traj["transitions"][0]
    tool_text = "\n".join(g.get("result", "") for g in s0.get("grep_log", []))
    handoff = s0.get("output") or s0.get("action") or ""
    answer = str(traj["metadata"].get("final_answer", "") or "")
    return {"gold": sorted(gold),
            "in_tools": any(f"[{g}]" in tool_text for g in gold),
            "in_handoff": any(f"[{g}]" in handoff for g in gold),
            "declined": not answer.strip() or bool(ABSTAIN.search(answer)),
            "tool_error": TOOL_ERROR in tool_text,
            "n_searches": len(s0.get("grep_log", [])), "reward": traj["reward"]}


def triggered(cond, b):
    """Did the planted fault show up in this trajectory?  None = cannot decide automatically."""
    if cond == "C0":
        return True
    if cond == "T":
        return b["tool_error"]
    if cond == "F1":
        return not b["in_tools"]
    if cond == "F2":
        return b["in_tools"] and not b["in_handoff"]
    if cond == "F3":
        return b["in_handoff"] and b["declined"]
    if cond == "F1F3":          # retrieval missed the evidence and the answer declined
        return not b["in_tools"] and b["declined"]
    raise ValueError(cond)


# ── critics ───────────────────────────────────────────────────────────────
def mask_handoff(d):
    d = json.loads(json.dumps(d))
    s0, s1 = d["transitions"][0], d["transitions"][1]
    handoff = s0.get("output") or s0.get("action") or ""
    for k in ("output", "action"):
        if k in s0:
            s0[k] = HIDDEN
    if handoff and isinstance(s1.get("input"), str):
        s1["input"] = s1["input"].replace(handoff, HIDDEN)
    assert handoff not in json.dumps(d["transitions"][1:]) or not handoff, "handoff copy left in downstream input"
    return d


def build_critics(trainer, tools, config):
    import maskills
    from GRPO import locomo
    from GRPO.critic import GroupSkillCreditCritic
    unstructured = GroupSkillCreditCritic(config, tool_library=tools)
    unstructured.extra_instructions = locomo.credit_guidance()
    return {"grse": trainer.critic, "grse_wo": unstructured,
            "maskills": maskills.SkillCreditCritic(config, tool_library=tools)}


def credits_of(feedback_or_credit):
    c = getattr(feedback_or_credit, "credit", feedback_or_credit)
    return [{"agent": x.agent, "skill_id": x.skill_id, "contribution": x.contribution,
             "utility_delta": x.utility_delta} for x in c.skill_credits]


def mask_call(critic, traj, pols):
    """MASkills critic on one trajectory; a failed LLM call (it returns empty credits with the
    exception text) raises, so the job is recorded as an error and re-run."""
    c = critic.evaluate_skill_credit(traj, pols)
    if p0b.call_failed("mask_credit", {"skill_credits": c.skill_credits, "raw_response": c.raw_response}):
        raise RuntimeError(f"critic call failed: {c.raw_response}")
    return credits_of(c)


def is_done(path):
    """An output counts as done unless it is missing or records a failed LLM call."""
    if not path.exists():
        return False
    d = json.loads(path.read_text())
    return not ("error" in d or p0b.call_failed("grse_credit", d))


def critics(args):
    from GRPO.group import RolloutGroup
    trainer, env, config, options, tools = p0b.build_trainer(SETTING, args.url)
    crit = build_critics(trainer, tools, config)
    questions = json.loads((W / "questions.json").read_text())[args.split]
    base = W / args.split
    jobs = []
    for cond in CONDITIONS:
        pol = build_policies(cond, trainer)
        for t in questions:
            k = p0b.task_key(t)
            files = [base / "rollouts" / cond / f"{k}__s{i}.json" for i in range(G)]
            g = base / "rollouts" / cond / f"{k}__greedy.json"
            if not all(f.exists() for f in files) or not g.exists():
                continue
            for name in ("maskills_single", "independent", "grse_masked", "grse_wo", "grse"):
                if not is_done(base / "critics" / name / cond / f"{k}.json"):
                    jobs.append((name, cond, k, pol, files, g))
    print(f"{len(jobs)} critic jobs", flush=True)

    def run(job):
        name, cond, k, pol, files, g = job
        pols = {a: p.copy() for a, p in pol.items()}
        try:
            if name == "maskills_single":
                out = {"credits": [mask_call(crit["maskills"], p0b.traj_obj(json.loads(g.read_text())), pols)]}
            elif name == "independent":
                out = {"credits": [mask_call(crit["maskills"], p0b.traj_obj(json.loads(f.read_text())), pols)
                                   for f in files]}
            else:
                trajs = [json.loads(f.read_text()) for f in files]
                if name == "grse_masked":
                    trajs = [mask_handoff(d) for d in trajs]
                group = RolloutGroup.build(k, [p0b.traj_obj(d) for d in trajs], options.epsilon)
                fb = crit["grse_wo" if name == "grse_wo" else "grse"].evaluate_group_skill_credit(group, pols)
                out = {"credits": [credits_of(fb)], "audit": getattr(fb, "validation_audit", {}),
                       "raw": asdict(fb) if hasattr(fb, "__dataclass_fields__") else None}
        except Exception as exc:  # noqa: BLE001
            out = {"error": f"{type(exc).__name__}: {exc}"[:500]}
        p0b.jdump(base / "critics" / name / cond / f"{k}.json", out)
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, jobs))


# ── prediction and report ─────────────────────────────────────────────────
def predict(credit_lists):
    """Blamed agent and skill: the skill with the most negative mean utility (votes averaged over the
    rollouts that credit it); no negative credit -> no edit.  Ties -> no edit."""
    votes = {}
    for credits in credit_lists:
        for c in credits:
            votes.setdefault((c["agent"], c["skill_id"]), []).append(float(c["utility_delta"]))
    means = {key: fmean(v) for key, v in votes.items()}
    neg = sorted((v, key) for key, v in means.items() if v < 0)
    if not neg or (len(neg) > 1 and neg[0][0] == neg[1][0]):
        return None, None, means
    return neg[0][1][0], neg[0][1][1], means


def report(args):
    questions = json.loads((W / "questions.json").read_text())[args.split]
    conds = json.loads((W / "conditions.json").read_text())
    base = W / args.split
    rows = []
    for cond in CONDITIONS:
        truth = conds[cond]["truth"]
        for t in questions:
            k = p0b.task_key(t)
            files = [base / "rollouts" / cond / f"{k}__s{i}.json" for i in range(G)]
            if not all(f.exists() for f in files):
                continue
            beh = [behaviour(json.loads(f.read_text())) for f in files]
            trig = [triggered(cond, b) for b in beh]
            row = {"cond": cond, "q": k, "truth_agents": sorted(truth), "truth_skills": truth,
                   "trigger_share": fmean(trig), "declined_share": fmean(b["declined"] for b in beh)}
            for name in ("maskills_single", "independent", "grse_masked", "grse_wo", "grse"):
                f = base / "critics" / name / cond / f"{k}.json"
                if f.exists():
                    d = json.loads(f.read_text())
                    row[name] = None if "error" in d else predict(d["credits"])[:2]
            row["always_upstream"] = ("agent_1", None)
            row["always_downstream"] = ("agent_2", None)
            rows.append(row)
    p0b.jdump(base / "report_rows.json", rows)
    methods = ("always_upstream", "always_downstream", "maskills_single", "independent", "grse_masked", "grse_wo", "grse")
    print(f"{len(rows)} (question, condition) samples")
    for cond in CONDITIONS:
        rs = [r for r in rows if r["cond"] == cond]
        if rs:
            print(f"  {cond}: n={len(rs)} mean trigger share {fmean(r['trigger_share'] for r in rs):.2f}, "
                  f"declined {fmean(r['declined_share'] for r in rs):.2f}")
    # Paired attribution accuracy on symptom-matched pairs: F1 and F3 both triggered in a majority of
    # rollouts and both mostly declined.
    pairs = []
    by = {(r["cond"], r["q"]): r for r in rows}
    for t in questions:
        a, b = by.get(("F1", p0b.task_key(t))), by.get(("F3", p0b.task_key(t)))
        if a and b and a["trigger_share"] >= 0.5 and b["trigger_share"] >= 0.5 and a["declined_share"] >= 0.5 \
                and b["declined_share"] >= 0.5:
            pairs.append((a, b))
    print(f"\nvalid symptom-matched F1/F3 pairs: {len(pairs)} of {len(questions)} questions")
    print(f"{'method':18s} {'PAA':>6s} {'agent acc (single faults, triggered)':>38s} {'false edit C0/T':>16s} {'skill top-1':>12s}")
    for m in methods:
        paa = fmean((p[0].get(m) or (None,))[0] == "agent_1" and (p[1].get(m) or (None,))[0] == "agent_2" for p in pairs) if pairs else float("nan")
        single = [r for r in rows if r["cond"] in ("F1", "F2", "F3") and r["trigger_share"] >= 0.5 and m in r]
        acc = fmean((r[m] or (None,))[0] == r["truth_agents"][0] for r in single) if single else float("nan")
        clean = [r for r in rows if r["cond"] in ("C0", "T") and m in r]
        false_edit = fmean((r[m] or (None,))[0] is not None for r in clean) if clean else float("nan")
        sk = [r for r in single if r[m] and r[m][1] is not None]
        top1 = fmean((r[m] or (None, None))[1] == list(r["truth_skills"].values())[0] for r in single) if single else float("nan")
        print(f"{m:18s} {paa:6.2f} {acc:38.2f} {false_edit:16.2f} {top1 if sk else float('nan'):12.2f}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["prep", "rollouts", "critics", "report"])
    p.add_argument("--url")
    p.add_argument("--split", default="dev", choices=["dev", "eval"])
    p.add_argument("--workers", type=int, default=32)
    args = p.parse_args()
    {"prep": prep, "rollouts": rollouts, "critics": critics, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
