"""P0-C0 audit v2 (read-only): gate records, effective-input identity, config identity.

python p0c0_audit2.py RUNLIST.tsv OUTDIR
RUNLIST.tsv columns: label <tab> setting <tab> task <tab> run_dir   (setting: grse/mask/g1/indep/...)
Writes OUTDIR/{inventory,candidates,iterations,input_identity}.csv. Never writes into run directories.

Gate source priority: grpo/iter_i/updates.json["gate"] (full precision, both agents incl. changed=false),
then logs/train.log lines; an agent-iteration with neither is status=missing (never counted as no proposal).
Effective input hash = md5 over role.md and the ordered (name, description, body) of every skill, i.e. the fields
render_skill_library() injects; utility/invocations/provenance metadata are excluded.
"""
import csv, hashlib, json, os, re, sys

runlist, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
GATE = re.compile(r"\[(agent_\d)\] refine=(\d+) induct=(\d+) consolidate=(\d+) prune=(\d+)"
                  r" -> (\d+) skills(?: (ACCEPTED|ROLLED-BACK) \(val ([\d.]+) vs base ([\d.]+)\))?")
ITER = re.compile(r"Iteration (\d+) started")
CFG_KEYS = re.compile(r"model_string|rollouts_per_question|single_rollout|independent_rollouts|validation_mode|"
                      r"validation_rollouts|n_val|skill_eval_delta|max_skills|temperature|structured_failures|"
                      r"questions_per_iteration|category|paradigm|eval_samples|max_iterations|num_iterations|"
                      r"selection_mode|group_filter|prompt_profile|data_path|dataset|task_file|seed_library|"
                      r"refine_every|induct_every|consolidate_every|prune_every|hard_trajectory|answer_brevity")
SKIP_DIFF = re.compile(r"base_url|api_key|seed|exp_name|experiment_dir|output|run_id|timestamp|log|dir$|path$")


def md5b(b): return hashlib.md5(b).hexdigest()
def md5f(p): return md5b(open(p, "rb").read()) if os.path.exists(p) else "NA"


def eff_hash(lib, role):
    skills = (lib or {}).get("skills", []) if isinstance(lib, dict) else []
    key = json.dumps([[s.get("name"), s.get("description"), (s.get("body") or "").strip()] for s in skills]
                     + [role or ""], ensure_ascii=False)
    return md5b(key.encode())


def ckpt(d, i, a):
    lp, rp = f"{d}/checkpoints/iter_{i}/{a}/skill_library.json", f"{d}/checkpoints/iter_{i}/{a}/role.md"
    if not os.path.exists(lp):
        return None
    lib = json.load(open(lp)); role = open(rp).read() if os.path.exists(rp) else ""
    return {"raw": md5f(lp)[:12], "eff": eff_hash(lib, role)[:12], "n": len(lib.get("skills", []))}


def flat(x, p=""):
    if isinstance(x, dict):
        r = {}
        for k, v in x.items():
            r.update(flat(v, p + k + "."))
        return r
    return {p[:-1]: x}


runs = [l.rstrip("\n").split("\t") for l in open(runlist) if l.strip() and not l.startswith("#")]
inv, cands, iters, ident = [], [], [], []
cfgs = {}
for lab, setting, task, d in runs:
    if not os.path.isdir(d):
        inv.append({"label": lab, "setting": setting, "task": task, "run_dir": d, "found": "no"}); continue
    cfg = flat(json.load(open(d + "/config.json")))
    if os.path.exists(d + "/grpo/options.json"):
        cfg.update({"options." + k: v for k, v in flat(json.load(open(d + "/grpo/options.json"))).items()})
    cfgs[lab] = cfg
    logg, it = {}, 0
    if os.path.exists(d + "/logs/train.log"):
        for line in open(d + "/logs/train.log", errors="replace"):
            m = ITER.search(line)
            if m: it = int(m.group(1)); continue
            m = GATE.search(line)
            if m: logg[(it, m.group(1))] = m
    curve = {}
    if not os.path.exists(d + "/metrics/training_curve.jsonl"):
        inv.append({"label": lab, "setting": setting, "task": task, "run_dir": d, "found": "config only",
                    "config_md5": md5f(d + "/config.json")[:12]})
        continue
    for line in open(d + "/metrics/training_curve.jsonl"):
        r = json.loads(line); curve[(r["type"], r["iteration"])] = r
    n_iter = max([i for (t, i) in curve if t == "iteration"] or [0])
    src_count = {"updates.json": 0, "train.log": 0, "missing": 0}
    for i in range(1, n_iter + 1):
        up = f"{d}/grpo/iter_{i}/updates.json"
        U = json.load(open(up)) if os.path.exists(up) else None
        gate = (U or {}).get("gate") or {}
        row_c = {}
        for a in ("agent_1", "agent_2"):
            pa = (gate.get("per_agent") or {}).get(a)
            lg = logg.get((i, a))
            before, after = ckpt(d, i - 1, a), ckpt(d, i, a)
            if pa is not None:
                src = "updates.json"
                status = "no_change" if not pa.get("changed") else ("accepted" if pa.get("accepted") else "rejected")
                cv, bv = pa.get("val_score"), pa.get("base_score", gate.get("base_score"))
            elif lg is not None:
                src = "train.log"
                status = {"ACCEPTED": "accepted", "ROLLED-BACK": "rejected", None: "no_change"}[lg.group(7)]
                cv = float(lg.group(8)) if lg.group(8) else None
                bv = float(lg.group(9)) if lg.group(9) else None
            else:
                src, status, cv, bv = "missing", "missing", None, None
            src_count[src] += 1
            ops = (U or {}).get("operations", {}).get(a) if U else None
            if ops is None and lg is not None:
                ops = dict(zip(("refined", "induced", "consolidated", "pruned"), map(int, lg.groups()[1:5])))
            cand_eff = "NA"
            if U and a in (U.get("candidate_policies") or {}):
                cp = U["candidate_policies"][a]
                cand_eff = eff_hash(cp.get("skill_library"), cp.get("role"))[:12]
            row_c[a] = (status, cv, bv)
            cands.append({
                "label": lab, "setting": setting, "task": task, "iteration": i, "agent": a, "gate_source": src,
                "status": status, "cand_val": cv if cv is not None else "NA", "base_val": bv if bv is not None else "NA",
                "delta_val": (cv - bv) if (cv is not None and bv is not None) else "NA",
                "tolerance": cfg.get("skill_eval_delta", "NA"),
                "ops": "+".join(k for k, v in (ops or {}).items() if v) or ("none" if ops is not None else "NA"),
                "accepted_negative_dV": (status == "accepted" and cv < bv) if (cv is not None and bv is not None) else "NA",
                "candidate_eff_hash": cand_eff,
            })
            ident.append({
                "label": lab, "setting": setting, "task": task, "iteration": i, "agent": a, "status": status,
                "raw_before": before["raw"] if before else "NA", "raw_after": after["raw"] if after else "NA",
                "eff_before": before["eff"] if before else "NA", "eff_after": after["eff"] if after else "NA",
                "raw_changed": (before["raw"] != after["raw"]) if before and after else "NA",
                "eff_changed": (before["eff"] != after["eff"]) if before and after else "NA",
                "candidate_eff_equals_committed": (cand_eff == after["eff"]) if (after and cand_eff != "NA") else "NA",
                "consistent": ("NA" if not (before and after) else
                               (before["eff"] != after["eff"]) == (status == "accepted")),
            })
        r = curve.get(("iteration", i), {})
        prev = curve.get(("iteration", i - 1)) or curve.get(("baseline", 0)) or {}
        bases = {round(x[2], 6) for x in row_c.values() if x[2] is not None}
        base = bases.pop() if len(bases) == 1 else None
        acc = sorted(a for a, x in row_c.items() if x[0] == "accepted")
        post = r.get("val_avg_reward")
        I = "NA"
        if len(acc) == 2 and base is not None and post is not None:
            I = post - row_c["agent_1"][1] - row_c["agent_2"][1] + base
        iters.append({
            "label": lab, "setting": setting, "task": task, "iteration": i,
            "gate_base_val": base if base is not None else "NA",
            "accepted_agents": "+".join(acc) or "none",
            "post_val": post if post is not None else "NA",
            "prev_post_val": prev.get("val_avg_reward", "NA"),
            "post_test": r.get("test_avg_reward", "NA"),
            "interaction_I": I,
            "baseline_switch_changes": sum(
                1 for x in row_c.values() if x[0] in ("accepted", "rejected") and x[1] is not None
                and prev.get("val_avg_reward") is not None
                and ((x[1] >= x[2] - float(cfg.get("skill_eval_delta", 0.02))) !=
                     (x[1] >= prev["val_avg_reward"] - float(cfg.get("skill_eval_delta", 0.02))))),
        })
    inv.append({
        "label": lab, "setting": setting, "task": task, "run_dir": d, "found": "yes", "iterations": n_iter,
        "gate_from_updates_json": src_count["updates.json"], "gate_from_train_log": src_count["train.log"],
        "gate_missing": src_count["missing"],
        "config_md5": md5f(d + "/config.json")[:12], "train_log_md5": md5f(d + "/logs/train.log")[:12],
        "code_version_recorded": "yes" if any(re.search(r"git|commit|code_version", k) for k in cfg) else "no",
        **{k: cfg[k] for k in sorted(cfg) if CFG_KEYS.search(k)},
    })

# config identity vs the GRSE runs of the same task (keys differing from every reference run)
for row in inv:
    if row.get("found") != "yes" or row["setting"] in ("grse", "mask"):
        continue
    refs = [l for (l, s, t, _) in runs if s == "grse" and t == row["task"] and l in cfgs]
    if not refs:
        row["config_diff_vs_grse"] = "no reference"; continue
    c = cfgs[row["label"]]; diffs = []
    for k in sorted(set(c) | set().union(*(cfgs[r].keys() for r in refs))):
        if SKIP_DIFF.search(k):
            continue
        vals = {json.dumps(cfgs[r].get(k), sort_keys=True) for r in refs}
        if json.dumps(c.get(k), sort_keys=True) not in vals:
            diffs.append(f"{k}={c.get(k)!r} (grse: {'/'.join(sorted(vals))})")
    row["config_diff_vs_grse"] = " ; ".join(diffs) or "none"

for name, rows in (("inventory", inv), ("candidates", cands), ("iterations", iters), ("input_identity", ident)):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(f"{out}/{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print(name, len(rows))
