#!/usr/bin/env python3
"""P0-B: does a critic's predicted skill utility agree with the effect of deleting the skill?

Every frozen library (GRSE and MASkills runs, iterations 2 and 5) is run in the same team
environment (GRPO, selection_mode "all", the run's own config). Predictors and the deletion
effect use disjoint questions:

  rollouts     diagnosis questions (train split): G=4 sampled team rollouts + 1 greedy rollout
  grse_credit  GRSE structured critic on each question's 4 rollouts (one vote per question)
  mask_credit  MASkills critic, in its own process with its benchmark's patches:
                 matched = each of the same 4 rollouts alone, averaged per question
                 native  = the greedy rollout alone
  delete       evaluation questions (test split, fixed sample): the full library R_FULL times and
               the library without each skill R_MASK times, sampled decoding; per question and skill
               Delta = mean R(K) - mean R(K without k)  (positive: the skill helps)

    python p0b.py prep                      # snapshot list + question sets (no server)
    python p0b.py worker --url URL --site S # claim libraries of site S and run all phases
    python p0b.py mask_credit --lib ID --url URL
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, is_dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for p in (str(ROOT), str(ROOT / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)
W = Path(os.environ.get("P0B_WORK", ROOT / "work"))
SETTINGS = {"lc1": "GRPO/configs/locomo_cat1_structured.json", "lc2": "GRPO/configs/locomo_cat2_structured.json",
            "lc4": "GRPO/configs/locomo_cat4_structured.json", "pw": "GRPO/configs/phantomwiki_structured.json"}
N_DIAG, N_EVAL, G, R_FULL, R_MASK = 50, 100, 4, 4, 2
PILOT = int(os.environ.get("P0B_PILOT", "0"))   # >0: first PILOT diagnosis and 2*PILOT evaluation questions
QSEED = 20261222


def jdump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, default=lambda o: asdict(o) if is_dataclass(o) else str(o)))
    os.replace(tmp, path)


def runtime_config(setting, url):
    data = json.loads((ROOT / SETTINGS[setting]).read_text())
    for key in ("llm", "actor_llm", "optimizer_llm", "critic_llm"):
        if isinstance(data["base"].get(key), dict):
            data["base"][key]["base_url"] = url
    data["base"]["experiment_dir"] = str(W / "_stores")
    out = W / "_runtime" / f"{setting}_{url.split(':')[-1].split('/')[0]}_{os.getpid()}.json"
    jdump(out, data)
    return out, data


def build_trainer(setting, url):
    """The GRSE trainer as GRPO.train builds it (no checkpoint, no baseline round)."""
    from maskills.config.base import LocomoConfig
    from maskills.envs import make_env

    from GRPO.client import SamplingLLMClient
    from GRPO.config import GroupConfig
    from GRPO.critic import GroupSkillCreditCritic
    from GRPO.optimizer import GroupSkillOptimizer
    from GRPO.store import GroupRunStore
    from GRPO.trainer import GroupSkillTrainer
    path, data = runtime_config(setting, url)
    env_name = data.get("env", "language")
    base = dict(data["base"])
    base.update(skill_evolution=True, inject_skill_library=False)
    config = LocomoConfig.from_dict(base)
    options = GroupConfig(**data.get("grpo", {}))
    env = make_env(env_name, config)
    if env_name == "locomo":
        env.task_loader.split_by_conversation(*data.get("conversation_split", [2, 2, 6]), seed=options.split_seed)
    env.llm_client = SamplingLLMClient(config.get_actor_llm(), options.temperature)
    if hasattr(env, "reward_gen"):
        env.reward_gen.set_client(env.llm_client.raw_client)
    assert options.selection_mode == "all", "P0-B assumes full skill injection"
    tools = env.get_tool_library() if hasattr(env, "get_tool_library") else ""
    critic_cls = GroupSkillCreditCritic
    if options.structured_failures:
        from GRPO.failure_analysis import StructuredSkillCreditCritic
        critic_cls = StructuredSkillCreditCritic
    critic = critic_cls(config, tool_library=tools)
    if options.structured_failures:
        critic.category_analysis = options.category_analysis
    trainer = GroupSkillTrainer(config=config, env=env, critic=critic,
                                optimizer=GroupSkillOptimizer(config.get_optimizer_llm(), tool_library=tools),
                                group_config=options, store=GroupRunStore(config.experiment_dir, None))
    if options.prompt_profile == "locomo":
        from GRPO import locomo
        locomo.install(trainer.optimizer, trainer.critic)
    return trainer, env, config, options, tools


def task_key(task):
    return str(task.get("task_id") or task.get("question"))


def traj_dict(t):
    return {"task": t.task, "transitions": t.steps, "reward": t.reward, "metadata": t.metadata,
            "skill_trace": t.skill_trace}


def traj_obj(d):
    from maskills.core.base import Trajectory
    return Trajectory(task=d["task"], steps=d["transitions"], reward=d["reward"],
                      metadata=d.get("metadata", {}), skill_trace=d.get("skill_trace", {}))


def lib_dir(lib):
    return W / "libs" / lib


def load_lib(lib):
    from GRPO.evaluate import load_policies
    return load_policies(ROOT / "snapshots" / lib)


# ── prep ───────────────────────────────────────────────────────────────────
def prep(args):
    """Question sets per setting, and the library list with content hashes."""
    from GRPO.evaluate import build_env
    for setting, cfg in SETTINGS.items():
        out = W / f"questions_{setting}.json"
        if out.exists():
            continue
        env, config = build_env(ROOT / cfg, 0.0)
        train = env.sample_tasks(10 ** 6, seed=QSEED, split="train")
        test = env.sample_tasks(10 ** 6, seed=QSEED, split="test")
        rng = random.Random(QSEED)
        diag = rng.sample(train, min(N_DIAG, len(train)))
        ev = rng.sample(test, min(N_EVAL, len(test)))
        jdump(out, {"diag": diag, "eval": ev, "n_train_pool": len(train), "n_test_pool": len(test)})
        print(f"{setting}: diag {len(diag)} of {len(train)} train, eval {len(ev)} of {len(test)} test")
    libs = {}
    for snap in sorted((ROOT / "snapshots").iterdir()):
        skills = {}
        for agent in sorted(p for p in snap.iterdir() if p.is_dir()):
            lib = json.loads((agent / "skill_library.json").read_text())
            skills[agent.name] = [{"skill_id": s["skill_id"], "name": s["name"], "utility": s.get("utility"),
                                   "hash": hashlib.sha256(f"{s['name']}\n{s['description']}\n{s['body']}".encode()).hexdigest()[:12]}
                                  for s in lib["skills"]]
        h = hashlib.sha256(json.dumps({a: sorted(x["hash"] for x in v) for a, v in skills.items()}).encode()).hexdigest()[:12]
        libs[snap.name] = {"setting": snap.name.split("_")[0], "skills": skills, "hash": h,
                           "n_skills": sum(map(len, skills.values()))}
    first = {}
    for name, info in libs.items():
        key = (info["setting"], info["hash"])
        info["duplicate_of"] = first.get(key)
        first.setdefault(key, name)
    jdump(W / "libraries.json", libs)
    uniq = [n for n, i in libs.items() if not i["duplicate_of"]]
    print(f"{len(libs)} snapshots, {len(uniq)} distinct libraries, "
          f"{sum(libs[n]['n_skills'] for n in uniq)} skills to delete")


# ── phases ────────────────────────────────────────────────────────────────
def phase_rollouts(trainer, env, lib, policies, questions, workers):
    out = lib_dir(lib) / "rollouts"
    todo = [(t, r) for t in questions for r in range(G) if not (out / f"{task_key(t)}__s{r}.json").exists()]

    def run(item):
        t, r = item
        try:
            traj = trainer._run_scored(policies, t)
            jdump(out / f"{task_key(t)}__s{r}.json", traj_dict(traj))
        except Exception as exc:  # noqa: BLE001
            print(f"  rollout {task_key(t)} s{r} failed: {exc}", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(run, todo))
    greedy = [t for t in questions if not (out / f"{task_key(t)}__greedy.json").exists()]
    if greedy:
        with trainer._eval_sampling():
            def run_g(t):
                try:
                    jdump(out / f"{task_key(t)}__greedy.json", traj_dict(trainer._run_scored(policies, t)))
                except Exception as exc:  # noqa: BLE001
                    print(f"  greedy {task_key(t)} failed: {exc}", flush=True)
            with ThreadPoolExecutor(workers) as ex:
                list(ex.map(run_g, greedy))


def load_rollouts(lib, questions):
    out, groups = lib_dir(lib) / "rollouts", {}
    for t in questions:
        k = task_key(t)
        sampled = [out / f"{k}__s{r}.json" for r in range(G)]
        if all(p.exists() for p in sampled):
            groups[k] = {"sampled": [json.loads(p.read_text()) for p in sampled],
                         "greedy": json.loads((out / f"{k}__greedy.json").read_text()) if (out / f"{k}__greedy.json").exists() else None}
    return groups


def phase_grse_credit(trainer, lib, policies, questions, workers):
    from GRPO.group import RolloutGroup
    out = lib_dir(lib) / "grse_credit"
    groups = load_rollouts(lib, questions)

    def run(k):
        if (out / f"{k}.json").exists():
            return
        group = RolloutGroup.build(k, [traj_obj(d) for d in groups[k]["sampled"]], trainer.group_config.epsilon)
        try:
            fb = trainer.critic.evaluate_group_skill_credit(group, {a: p.copy() for a, p in policies.items()})
            jdump(out / f"{k}.json", {"rewards": [t.reward for t in group.trajectories], "advantages": group.advantages,
                                      "credit": asdict(fb), "audit": getattr(fb, "validation_audit", {})})
        except Exception as exc:  # noqa: BLE001
            jdump(out / f"{k}.json", {"error": f"{type(exc).__name__}: {exc}"[:500]})
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(run, list(groups)))


def mask_credit(args):
    """MASkills critic on the saved rollouts, with the patches of the MASkills runner of the benchmark."""
    lib = args.lib
    setting = lib.split("_")[0]
    if setting == "pw":
        from train_longmemeval_maskills import install_patches
        install_patches()
    else:
        from maskills.experiments import locomo_percat
        locomo_percat.install_runtime_patches()
    import maskills
    from maskills.config.base import LocomoConfig
    from maskills.envs import make_env
    path, data = runtime_config(setting, args.url)
    base = dict(data["base"])
    base.update(skill_evolution=True, inject_skill_library=False)
    config = LocomoConfig.from_dict(base)
    env = make_env(data.get("env", "locomo"), config)
    tools = env.get_tool_library() if hasattr(env, "get_tool_library") else ""
    critic = maskills.SkillCreditCritic(config, tool_library=tools)
    policies = load_lib(lib)
    questions = json.loads((W / f"questions_{setting}.json").read_text())["diag"]
    questions = questions[:PILOT] if PILOT else questions
    groups = load_rollouts(lib, questions)
    out = lib_dir(lib) / "mask_credit"
    items = [(k, name, d) for k, g in groups.items()
             for name, d in [(f"s{r}", x) for r, x in enumerate(g["sampled"])] + [("greedy", g["greedy"])]
             if d is not None and not (out / f"{k}__{name}.json").exists()]

    def run(item):
        k, name, d = item
        c = critic.evaluate_skill_credit(traj_obj(d), {a: p.copy() for a, p in policies.items()})
        jdump(out / f"{k}__{name}.json", c.to_dict() if hasattr(c, "to_dict") else asdict(c))
    with ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(run, items))
    print(f"mask_credit {lib}: {len(items)} critic calls", flush=True)


def phase_delete(trainer, lib, policies, questions, workers):
    out = lib_dir(lib) / "delete"
    conds = [("full", None, None, R_FULL)]
    for agent, p in policies.items():
        for s in p.skill_library:
            conds.append((f"{agent}__{s.skill_id}", agent, s.skill_id, R_MASK))
    items = []
    for name, agent, sid, reps in conds:
        if agent is None:
            pol = policies
        else:
            pol = {a: p.copy() for a, p in policies.items()}
            assert pol[agent].skill_library.remove(sid)
        for t in questions:
            for r in range(reps):
                if not (out / name / f"{task_key(t)}__r{r}.json").exists():
                    items.append((name, pol, t, r))

    def run(item):
        name, pol, t, r = item
        try:
            traj = trainer._run_scored(pol, t)
            jdump(out / name / f"{task_key(t)}__r{r}.json", {"reward": traj.reward,
                                                             "answer": traj.metadata.get("final_answer", "")})
        except Exception as exc:  # noqa: BLE001
            print(f"  delete {name} {task_key(t)} r{r} failed: {exc}", flush=True)
    random.Random(0).shuffle(items)   # interleave conditions against server drift
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(run, items))


def run_library(args, lib, trainer, env):
    setting = lib.split("_")[0]
    q = json.loads((W / f"questions_{setting}.json").read_text())
    if PILOT:
        q = {"diag": q["diag"][:PILOT], "eval": q["eval"][:2 * PILOT]}
    policies = load_lib(lib)
    log = lib_dir(lib) / "timing.jsonl"
    for phase in ("rollouts", "grse_credit", "mask_credit", "delete"):
        done = lib_dir(lib) / f"{phase}.done"
        if done.exists():
            continue
        t0 = time.time()
        print(f"{time.strftime('%F %T')} {lib} {phase} start", flush=True)
        if phase == "rollouts":
            phase_rollouts(trainer, env, lib, policies, q["diag"], args.workers)
        elif phase == "grse_credit":
            phase_grse_credit(trainer, lib, policies, q["diag"], args.workers)
        elif phase == "mask_credit":
            rc = subprocess.call([sys.executable, str(Path(__file__).resolve()), "mask_credit", "--lib", lib,
                                  "--url", args.url, "--workers", str(args.workers)])
            if rc:
                print(f"{lib} mask_credit rc={rc}", flush=True)
                return False
        else:
            phase_delete(trainer, lib, policies, q["eval"], args.workers)
        dt = time.time() - t0
        with open(log, "a") as f:
            f.write(json.dumps({"phase": phase, "seconds": round(dt), "host": os.uname().nodename,
                                "url": args.url, "end": time.strftime("%F %T")}) + "\n")
        done.touch()
        print(f"{time.strftime('%F %T')} {lib} {phase} done {dt / 60:.1f} min", flush=True)
    return True


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def worker(args):
    libs = json.loads((W / "libraries.json").read_text())
    order = [n for n, i in libs.items() if not i["duplicate_of"] and i.get("site", "all") in (args.site, "all")]
    order.sort(key=lambda n: (not n.endswith("_it5"), n.split("_")[2], n))   # final libraries first, runs interleaved
    if args.only:
        order = [n for n in order if n in args.only]
    trainers = {}
    for lib in order:
        claim = W / "claims" / lib
        if (lib_dir(lib) / "delete.done").exists():
            continue
        me = f"{os.uname().nodename}:{args.url}"
        try:
            claim.mkdir(parents=True)
        except FileExistsError:
            # Resume only a claim of this host whose process has ended (never steal a live one).
            who = (claim / "who").read_text().split() if (claim / "who").exists() else []
            if len(who) < 2 or who[0].split(":")[0] != os.uname().nodename or not who[1].isdigit() \
                    or pid_alive(int(who[1])):
                continue
        (claim / "who").write_text(f"{me} {os.getpid()} {time.strftime('%F %T')}\n")
        setting = lib.split("_")[0]
        if setting not in trainers:
            trainers[setting] = build_trainer(setting, args.url)[:2]
        ok = run_library(args, lib, *trainers[setting])
        print(f"{time.strftime('%F %T')} {lib} {'finished' if ok else 'FAILED'}", flush=True)
    print(f"{time.strftime('%F %T')} worker {args.url} queue empty", flush=True)


def call_failed(phase, d):
    """True if a saved critic output records a failed LLM call (client timeout, connection error)
    instead of a model answer.  Parse errors of a real answer are the critic's own output and stay."""
    if "error" in d:
        return True
    if phase == "mask_credit":
        r = str(d.get("raw_response", ""))
        return not d.get("skill_credits") and len(r) < 300 and (
            "timed out" in r.lower() or "connection error" in r.lower() or r.startswith("Error code"))
    audit = d.get("audit") or {}
    return audit.get("accepted_diagnoses", 0) == 0 and any(
        str(i.get("error", "")).startswith("LLM call failed")
        for a in audit.get("attempts", []) for i in a.get("issues", []))


def quarantine_failed(lib):
    """Move failed critic outputs of a library aside; returns {phase: count}."""
    moved = {}
    for phase in ("grse_credit", "mask_credit"):
        for f in sorted((lib_dir(lib) / phase).glob("*.json")):
            if call_failed(phase, json.loads(f.read_text())):
                dst = W / "timeout_quarantine" / lib / phase / f.name
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    dst = dst.with_name(f"{f.stem}.{int(time.time())}.json")
                f.rename(dst)
                moved[phase] = moved.get(phase, 0) + 1
    return moved


def repair(args):
    """Re-run critic calls that failed on the client side, for libraries whose four phases are done."""
    libs = json.loads((W / "libraries.json").read_text())
    order = [n for n, i in libs.items() if i.get("site", "all") in (args.site, "all")]
    if args.only:
        order = [n for n in order if n in args.only]
    trainers = {}
    for lib in sorted(order):
        if not (lib_dir(lib) / "delete.done").exists():
            continue
        claim = W / "claims_repair" / lib
        try:
            claim.mkdir(parents=True)
        except FileExistsError:
            who = (claim / "who").read_text().split() if (claim / "who").exists() else []
            if len(who) < 2 or who[0].split(":")[0] != os.uname().nodename or not who[1].isdigit() \
                    or pid_alive(int(who[1])):
                continue
        (claim / "who").write_text(f"{os.uname().nodename}:{args.url} {os.getpid()} {time.strftime('%F %T')}\n")
        setting = lib.split("_")[0]
        q = json.loads((W / f"questions_{setting}.json").read_text())["diag"]
        for rnd in range(3):
            moved = quarantine_failed(lib)
            # Outputs that are missing (e.g. quarantined by an earlier repair that was stopped) count too.
            groups = load_rollouts(lib, q)
            miss_g = sum(not (lib_dir(lib) / "grse_credit" / f"{k}.json").exists() for k in groups)
            miss_m = sum(not (lib_dir(lib) / "mask_credit" / f"{k}__{n}.json").exists()
                         for k, g in groups.items() for n in [f"s{r}" for r in range(G)] + ["greedy"]
                         if n != "greedy" or g["greedy"] is not None)
            if miss_g:
                moved["grse_credit"] = max(moved.get("grse_credit", 0), miss_g)
            if miss_m:
                moved["mask_credit"] = max(moved.get("mask_credit", 0), miss_m)
            print(f"{time.strftime('%F %T')} {lib} repair round {rnd}: {moved or 'nothing to redo'}", flush=True)
            with open(W / "repair_log.jsonl", "a") as f:
                f.write(json.dumps({"lib": lib, "round": rnd, "moved": moved, "host": os.uname().nodename,
                                    "url": args.url, "timeout": os.environ.get("MASKILLS_LLM_TIMEOUT"),
                                    "time": time.strftime("%F %T")}) + "\n")
            if not moved:
                break
            if "grse_credit" in moved:
                if setting not in trainers:
                    trainers[setting] = build_trainer(setting, args.url)[:2]
                phase_grse_credit(trainers[setting][0], lib, load_lib(lib), q, args.workers)
            if "mask_credit" in moved:
                subprocess.call([sys.executable, str(Path(__file__).resolve()), "mask_credit", "--lib", lib,
                                 "--url", args.url, "--workers", str(args.workers)])
    print(f"{time.strftime('%F %T')} repair {args.url} done", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["prep", "worker", "mask_credit", "repair"])
    p.add_argument("--url")
    p.add_argument("--site", default="all")
    p.add_argument("--lib")
    p.add_argument("--only", nargs="*")
    p.add_argument("--workers", type=int, default=32)
    args = p.parse_args()
    {"prep": prep, "worker": worker, "mask_credit": mask_credit, "repair": repair}[args.cmd](args)


if __name__ == "__main__":
    main()
