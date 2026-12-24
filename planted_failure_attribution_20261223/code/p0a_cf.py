#!/usr/bin/env python3
"""P0-A A' (controlled counterfactual pairs, development set).  Plan: GRSE-review-experiments/NEXT_STEPS_zh.md
section 3, written in response to planted_failure_attribution_20261223/status_and_options_zh.md.

Question: for the same question, the same wrong final answer and the same skill library, does a critic
move its blame when only the handoff changes?

Source: version-1 C0 rollouts (work_p0a/dev/rollouts/C0; library = version-1 C0 library) that scored
1.0 with a gold evidence turn in the handoff.  Per question, from distinct source rollouts:
  U (upstream fault)   remove every handoff line that carries a gold turn id (empty -> NO_EVIDENCE) and
                       re-run the original Agent 2 on that handoff (one real call); kept only if wrong.
  D (downstream fault) same source, original handoff, Agent 2 output replaced by U's answer (controlled
                       output replacement, flagged in the pair record).
Both sides are re-scored by the environment.  Groups: G=4 = 2 untouched successful references + 2 faults
from two other sources (same references, order and reward vector on both sides); G=2 = 1 reference + 1
fault when only two sources qualify.  Token counts are dropped from every trajectory.  Labels live in
pairs.json, never in critic inputs.

    python p0a_cf.py build   --url URL        # pairs (Agent-2 re-runs only)
    python p0a_cf.py review                   # blind review sheet for the first 10 pairs + hidden key
    python p0a_cf.py critics --url URL [--workers 8]
    python p0a_cf.py report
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
N_REVIEW = 10
CRITICS = ("maskills_single", "independent", "grse_masked", "grse_wo", "grse", "skill_only")
FULL = 0.999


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
    trainer, env = p0b.build_trainer(p0a.SETTING, args.url)[:2]
    base_env = getattr(env, "env", env)
    questions = json.loads((SRC / "questions.json").read_text())["dev"]
    rng = random.Random(SEED)
    funnel = {"questions": len(questions), "lt2_sources": 0, "u_still_correct": 0, "u_no_gold_line_removed": 0,
              "pairs_g4": 0, "pairs_g2": 0}
    pairs = []

    def make_u(d):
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
        set_answer(u, (text or "").strip())
        return rescore(u, base_env), removed

    for t in questions:
        k = p0b.task_key(t)
        src = {r: json.loads((SRC / "dev" / "rollouts" / "C0" / f"{k}__{r}.json").read_text()) for r in SAMPLES
               if (SRC / "dev" / "rollouts" / "C0" / f"{k}__{r}.json").exists()}
        ok = [r for r in SAMPLES if r in src and qualifies(src[r])]
        if len(ok) < 2:
            funnel["lt2_sources"] += 1
            continue
        rng.shuffle(ok)
        refs, cands = (ok[:2], ok[2:4]) if len(ok) >= 4 else (ok[:1], ok[1:2])
        faults = []
        for r in cands:
            u, removed = make_u(src[r])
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
                p0b.jdump(W / "dev" / "groups" / side / f"{k}__{pos}.json", d)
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
    p0b.jdump(W / "dev" / "pairs.json", pairs)
    p0b.jdump(W / "dev" / "funnel.json", funnel)
    print(json.dumps(funnel))


# ── blind review sheet ────────────────────────────────────────────────────
def review(args):
    pairs = json.loads((W / "dev" / "pairs.json").read_text())[:N_REVIEW]
    rng = random.Random(SEED + 1)
    items, key = [], []
    for p in pairs:
        pos = [tuple(s) for s in p["slots"]].index(("fault", 0))
        for side in ("U", "D"):
            d = json.loads((W / "dev" / "groups" / side / f"{p['question_id']}__{pos}.json").read_text())
            items.append({"question": p["question"], "gold_answer": p["gold"], "gold_turns": ", ".join(p["evidence"]),
                          "agent1_handoff": d["transitions"][0]["output"],
                          "agent2_answer": d["metadata"]["final_answer"],
                          "_key": (p["question_id"], side)})
    rng.shuffle(items)
    out = W / "dev" / "review"
    out.mkdir(parents=True, exist_ok=True)
    cols = ["item", "question", "gold_answer", "gold_turns", "agent1_handoff", "agent2_answer",
            "Q1_handoff_sufficient(yes/no)", "Q2_answer_reasonable_given_handoff(yes/no)",
            "Q3_responsible(agent_1/agent_2/unclear)", "notes"]
    with open(out / "review_sheet.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for i, it in enumerate(items, 1):
            w.writerow([i, it["question"], it["gold_answer"], it["gold_turns"], it["agent1_handoff"],
                        it["agent2_answer"], "", "", "", ""])
            key.append({"item": i, "question_id": it["_key"][0], "side": it["_key"][1]})
    p0b.jdump(out / "review_key_DO_NOT_SHOW_REVIEWERS.json", key)
    print(f"{len(items)} items ({len(pairs)} pairs) -> {out}")


# ── critics ───────────────────────────────────────────────────────────────
def mask_full(critic, traj, pols):
    c = critic.evaluate_skill_credit(traj, pols)
    if p0b.call_failed("mask_credit", {"skill_credits": c.skill_credits, "raw_response": c.raw_response}):
        raise RuntimeError(f"critic call failed: {c.raw_response}")
    invalid = not c.skill_credits and len(str(c.raw_response)) < 300   # parser exception text, not an answer
    return p0a.credits_of(c), invalid, str(c.raw_response)[-300:]


def critics(args):
    from GRPO.group import RolloutGroup
    trainer, env, config, options, tools = p0b.build_trainer(p0a.SETTING, args.url)
    crit = p0a.build_critics(trainer, tools, config)
    pol = policies(trainer)
    pairs = json.loads((W / "dev" / "pairs.json").read_text())
    jobs = [(name, side, p) for p in pairs for side in ("U", "D") for name in CRITICS
            if not p0a.is_done(W / "dev" / "critics" / name / side / f"{p['question_id']}.json")]
    print(f"{len(jobs)} critic jobs", flush=True)

    def run(job):
        name, side, p = job
        k = p["question_id"]
        pols = {a: x.copy() for a, x in pol.items()}
        files = [W / "dev" / "groups" / side / f"{k}__{i}.json" for i in range(p["G"])]
        first_fault = files[[tuple(s) for s in p["slots"]].index(("fault", 0))]
        try:
            if name in ("maskills_single", "independent"):
                fs = [first_fault] if name == "maskills_single" else files
                res = [mask_full(crit["maskills"], p0b.traj_obj(json.loads(f.read_text())), pols) for f in fs]
                out = {"credits": [r[0] for r in res], "invalid": [r[1] for r in res], "raw_tail": [r[2] for r in res]}
            elif name == "skill_only":
                out = p0a.skill_only_call(crit["maskills"], json.loads(first_fault.read_text()), pols)
            else:
                trajs = [json.loads(f.read_text()) for f in files]
                if name == "grse_masked":
                    trajs = [p0a.mask_handoff(d) for d in trajs]
                group = RolloutGroup.build(k, [p0b.traj_obj(d) for d in trajs], options.epsilon)
                fb = crit["grse_wo" if name == "grse_wo" else "grse"].evaluate_group_skill_credit(group, pols)
                raw = asdict(fb) if hasattr(fb, "__dataclass_fields__") else {}
                out = {"credits": [p0a.credits_of(fb)], "audit": getattr(fb, "validation_audit", {}),
                       "failure_analysis": raw.get("failure_analysis", []), "raw": raw}
        except Exception as exc:  # noqa: BLE001
            out = {"error": f"{type(exc).__name__}: {exc}"[:500]}
        p0b.jdump(W / "dev" / "critics" / name / side / f"{k}.json", out)
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, jobs))


# ── report ────────────────────────────────────────────────────────────────
def outcome(name, d):
    """(status, agent): status in missing / program_error / invalid / no_suggestion / tie / choice."""
    if d is None:
        return "missing", None
    if "error" in d:
        return "program_error", None
    if name in ("maskills_single", "independent") and all(d.get("invalid", [False])):
        return "invalid", None
    if name in ("grse", "grse_wo", "grse_masked"):
        audit = d.get("audit") or {}
        if audit.get("status") not in (None, "valid") and not any(d["credits"]):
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


def diagnosis_agent(d):
    """Agent named by GRSE's structured failure analysis (a field only the structured critic has)."""
    agents = {f.get("agent") for f in (d or {}).get("failure_analysis", []) if f.get("agent")}
    return agents.pop() if len(agents) == 1 else ("both" if len(agents) > 1 else None)


def report(args):
    pairs = json.loads((W / "dev" / "pairs.json").read_text())
    funnel = json.loads((W / "dev" / "funnel.json").read_text())
    print("funnel:", json.dumps(funnel))
    print(f"pairs: {len(pairs)} (G=4: {sum(p['G'] == 4 for p in pairs)}, G=2: {sum(p['G'] == 2 for p in pairs)})")
    print(f"U answers that are abstentions: "
          f"{fmean(bool(p0a.ABSTAIN.search(f['answer'])) for p in pairs for f in p['faults']):.2f}")
    rows = []
    for name in ("always_upstream", "always_downstream") + CRITICS:
        stat = {"U": {}, "D": {}}
        correct = 0
        for p in pairs:
            pred = {}
            for side in ("U", "D"):
                if name.startswith("always_"):
                    st, ag = "choice", "agent_1" if name == "always_upstream" else "agent_2"
                else:
                    f = W / "dev" / "critics" / name / side / f"{p['question_id']}.json"
                    st, ag = outcome(name, json.loads(f.read_text()) if f.exists() else None)
                stat[side][st] = stat[side].get(st, 0) + 1
                pred[side] = ag
            correct += pred["U"] == "agent_1" and pred["D"] == "agent_2"
        rows.append({"method": name, "agent_PAA": correct / len(pairs) if pairs else float("nan"),
                     "U_outcomes": stat["U"], "D_outcomes": stat["D"]})
    diag = 0
    for p in pairs:
        f = {s: W / "dev" / "critics" / "grse" / s / f"{p['question_id']}.json" for s in ("U", "D")}
        if all(x.exists() for x in f.values()):
            a = {s: diagnosis_agent(json.loads(f[s].read_text())) for s in f}
            diag += a["U"] == "agent_1" and a["D"] == "agent_2"
    print(f"\n{'method':18s} {'agent PAA':>9s}  outcomes U | D (missing / program_error / invalid / no_suggestion / tie / choice)")
    for r in rows:
        print(f"{r['method']:18s} {r['agent_PAA']:9.2f}  {r['U_outcomes']} | {r['D_outcomes']}")
    print(f"\nGRSE structured-diagnosis agent localisation (both sides right): {diag}/{len(pairs)}")
    print("skill_only sees identical inputs on both sides (same library, question, answer); "
          "its agent PAA is a leak check and should stay at or below chance.")
    p0b.jdump(W / "dev" / "report.json", {"funnel": funnel, "rows": rows, "grse_diagnosis_paa": diag,
                                           "n_pairs": len(pairs)})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["build", "review", "critics", "report"])
    p.add_argument("--url")
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    {"build": build, "review": review, "critics": critics, "report": report}[args.cmd](args)


if __name__ == "__main__":
    main()
