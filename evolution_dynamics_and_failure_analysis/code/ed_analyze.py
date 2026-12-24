"""Evolution dynamics + structured failure analysis from the per-run extracts (ed_extract.py output).

Usage: python -I ed_analyze.py outdir_1 [outdir_2 ...] -- result_dir
CPU only, reads extracts only. Correct = not declined and F1 >= 0.5 (paper appendix definition).
"""
import collections, csv, glob, json, os, sys
import numpy as np

args = sys.argv[1:]
cut = args.index("--")
INS, RES = args[:cut], args[cut + 1]
os.makedirs(RES, exist_ok=True)
SEED, B = 20261224, 10000
FULL = 1.0 - 1e-6

runs = {}
for d in INS:
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        r = json.load(open(f))
        runs[r["label"]] = r
print("runs loaded", len(runs))


def bench(lab):
    return lab.split("/")[0]


PROTOCOL = {"lc": "LoCoMo test split, greedy (eval_temperature 0); per-iteration test = protocol of the table (iteration 5)",
            "mq": "MuSiQue training-time eval (100 q, eval_temperature unset = sampling); NOT the paper's 500-q greedy test",
            "hp": "HotpotQA training-time eval; NOT the paper's 500-q greedy test",
            "pw": "PhantomWiki: only iteration 0 and 5 saved in the run; paper uses separate 3-pass final eval"}


def protocol(lab):
    return PROTOCOL[bench(lab)]


def wcsv(name, rows, keys=None):
    keys = keys or list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(RES, name), "w", newline="") as f:
        w = csv.DictWriter(f, keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def correct(s):
    return (not s[2]) and (s[1] or 0) >= 0.5


def test_iters(r):
    return sorted(int(k.split("/")[1]) for k in (r.get("states") or {}) if k.startswith("test/"))


def mean_f1(m):
    return 100 * float(np.mean([(v[1] or 0) for v in m.values()])) if m else None


def lib_size(r, it):
    c = (r.get("checkpoints") or {}).get(str(it))
    if not c or not c.get("agents"):
        return None
    return sum(a["n_skills"] for a in c["agents"].values())


def gate_counts(r, it):
    g = (((r.get("grpo") or {}).get(str(it)) or {}).get("gate") or {}).get("per_agent")
    if g is None:
        return None, None
    return sum(bool(v.get("changed")) for v in g.values()), sum(bool(v.get("changed") and v.get("accepted")) for v in g.values())


# MASkills gate outcomes from the earlier audit (train.log); key (label, iteration)
MASK_GATE = collections.defaultdict(lambda: [0, 0])
for p in ["/rodata/mi2c/banerjeei/m350052/GRSE-review-experiments/edit_effectiveness_audit_20261224/candidates.csv"]:
    for c in csv.DictReader(open(p)):
        if c["method"] == "mask":
            k = (c["label"], int(c["iteration"]))
            if c["status"] in ("accepted", "rejected"):
                MASK_GATE[k][0] += 1
                MASK_GATE[k][1] += c["status"] == "accepted"

# ---------------------------------------------------------------- inventory
inv = []
for lab, r in sorted(runs.items()):
    ti = test_iters(r)
    vi = sorted(int(k.split("/")[1]) for k in (r.get("states") or {}) if k.startswith("val/"))
    g = r.get("grpo") or {}
    fa_field = any(gr.get("has_failure_analysis_field") for it in g.values() for gr in it.get("groups", []))
    ck = sorted(int(k) for k in (r.get("checkpoints") or {}))
    stats5 = ((r.get("checkpoints") or {}).get(str(max(ck))) or {}).get("training_stats", {}) if ck else {}
    recomputed = mean_f1(r["states"].get(f"test/{max(ti)}")) if ti else None
    inv.append({"label": lab, "benchmark": bench(lab), "actor": r["actor"], "task": r["task"], "setting": r["setting"],
                "role": r["role"], "family": r["family"], "run_dir": r["run_dir"], "found": r["found"],
                "config_md5": r.get("config_md5"), "options_md5": r.get("options_md5"),
                "checkpoint_iters": " ".join(map(str, ck)), "test_iters_saved": " ".join(map(str, ti)),
                "test_n_per_iter": " ".join(str(len(r["states"][f"test/{i}"])) for i in ti),
                "val_iters_saved": " ".join(map(str, vi)),
                "val_n_per_iter": " ".join(str(len(r["states"][f"val/{i}"])) for i in vi),
                "grpo_iters": len(g), "credit_files_per_iter": " ".join(str(len(g[k].get("groups", []))) for k in sorted(g, key=int)),
                "structured_diagnosis_field": "yes" if fa_field else ("no" if g else "N/A"),
                "lib_size_per_iter": " ".join(str(lib_size(r, i)) for i in ck),
                "test_f1_last_recomputed": None if recomputed is None else round(recomputed, 2),
                "test_f1_last_training_stats": None if stats5.get("test_avg_f1") is None else round(100 * stats5["test_avg_f1"], 2),
                "duplicate_episode_ids": json.dumps(r.get("duplicate_episode_ids")) if r.get("duplicate_episode_ids") else "",
                "test_curve_available": "yes" if len([i for i in ti if i >= 1]) >= 2 else ("final only" if ti else "no per-iteration test saved")})
wcsv("inventory.csv", inv)

# ---------------------------------------------------------------- curves
curve_rows, run_rows = [], []
CURVE = {}  # label -> {it: {tid: state}}
for lab, r in sorted(runs.items()):
    ti = [i for i in test_iters(r)]
    if len([i for i in ti if i >= 1]) < 2:
        continue
    st = {i: r["states"][f"test/{i}"] for i in ti}
    CURVE[lab] = st
    for i in ti:
        m = st[i]
        ch, ac = gate_counts(r, i)
        if r["family"] == "mask" and (lab, i) in MASK_GATE:
            ch, ac = MASK_GATE[(lab, i)]
        curve_rows.append({"label": lab, "benchmark": bench(lab), "actor": r["actor"], "task": r["task"], "setting": r["setting"],
                           "role": r["role"], "protocol": protocol(lab), "iteration": i, "n_test": len(m), "f1": round(mean_f1(m), 3),
                           "correct_rate": round(100 * np.mean([correct(v) for v in m.values()]), 3),
                           "declined_rate": round(100 * np.mean([bool(v[2]) for v in m.values()]), 3),
                           "lib_size": lib_size(r, i), "agents_changed": ch, "agents_accepted": ac,
                           "note": "iteration 0 = empty library (same run)" if i == 0 else ""})
    s = {i: mean_f1(st[i]) for i in ti}
    row = {"label": lab, "benchmark": bench(lab), "actor": r["actor"], "task": r["task"], "setting": r["setting"], "role": r["role"], "protocol": protocol(lab)}
    for i in range(0, 6):
        row[f"S{i}"] = None if i not in s else round(s[i], 3)
    if 1 in s and 5 in s:
        row["S5_minus_S1"] = round(s[5] - s[1], 3)
        row["peak_minus_S5"] = round(max(s[i] for i in range(1, 6) if i in s) - s[5], 3)
        c1 = {t for t, v in st[1].items() if correct(v)}
        n1 = set(st[1]) - c1
        both = set(st[1]) & set(st[5])
        c1b, n1b = c1 & both, n1 & both
        row["retention_1to5"] = round(100 * sum(correct(st[5][t]) for t in c1b) / len(c1b), 2) if c1b else None
        row["repair_1to5"] = round(100 * sum(correct(st[5][t]) for t in n1b) / len(n1b), 2) if n1b else None
        row["n_correct_at1"], row["n_notcorrect_at1"] = len(c1b), len(n1b)
        flips = []
        for i in range(1, 5):
            if i in st and i + 1 in st:
                cm = set(st[i]) & set(st[i + 1])
                br = sum(correct(st[i][t]) and not correct(st[i + 1][t]) for t in cm)
                fx = sum((not correct(st[i][t])) and correct(st[i + 1][t]) for t in cm)
                flips.append(f"{i}->{i+1}:-{br}/+{fx}")
        row["adjacent_flips_broke_fixed"] = " ".join(flips)
    if 0 in s and 5 in s:
        row["S5_minus_S0"] = round(s[5] - s[0], 3)
    run_rows.append(row)
wcsv("curves_by_run.csv", curve_rows)
wcsv("run_summary.csv", run_rows)

# ---------------------------------------------------------------- contrasts (bootstrap)
rng = np.random.default_rng(SEED)
groups = collections.defaultdict(list)
for lab in CURVE:
    r = runs[lab]
    if r["role"] != "table":
        continue
    groups[(bench(lab), r["actor"], r["task"], r["setting"])].append(lab)

PAIRS = [("grse", "mask", ""), ("grse", "indep", ""), ("grse", "g1", ""), ("grse", "wo", ""),
         ("g1", "mask", "G=1 vs MASkills also differs in training decoding and method; not a structure effect")]


def gain_matrix(labs, ids, a, b):
    return np.array([[((CURVE[l][b][t][1] or 0) - (CURVE[l][a][t][1] or 0)) * 100 for t in ids] for l in labs])


contr, sess_rows = [], []
for (bm, actor, task, s1) in sorted({k for k in groups}):
    for x, y, note in PAIRS:
        if s1 != x or (bm, actor, task, y) not in groups:
            continue
        LA, LB = groups[(bm, actor, task, x)], groups[(bm, actor, task, y)]
        for a, b in ((1, 5), (0, 5)):
            if not all(a in CURVE[l] and b in CURVE[l] for l in LA + LB):
                continue
            idsets = [set(CURVE[l][a]) & set(CURVE[l][b]) for l in LA + LB]
            allids = set.union(*[set(CURVE[l][a]) | set(CURVE[l][b]) for l in LA + LB])
            ids = sorted(set.intersection(*idsets))
            GA, GB = gain_matrix(LA, ids, a, b), gain_matrix(LB, ids, a, b)
            obs = GA.mean() - GB.mean()
            n = len(ids)
            W = rng.multinomial(n, [1 / n] * n, size=B).astype(float) / n  # shared question weights
            ra = rng.integers(0, len(LA), size=(B, len(LA)))
            rb = rng.integers(0, len(LB), size=(B, len(LB)))
            PA, PB = W @ GA.T, W @ GB.T  # B x runs
            da = np.take_along_axis(PA, ra, 1).mean(1) - np.take_along_axis(PB, rb, 1).mean(1)
            row = {"benchmark": bm, "actor": actor, "task": task, "method_a": x, "method_b": y, "from_iter": a, "to_iter": b,
                   "n_runs_a": len(LA), "n_runs_b": len(LB), "n_common_questions": n, "n_any_questions": len(allids),
                   "coverage": round(n / len(allids), 4),
                   "gain_a": round(GA.mean(), 3), "gain_b": round(GB.mean(), 3), "diff_of_gains": round(obs, 3),
                   "boot_q_run_ci95": f"[{np.percentile(da, 2.5):.2f}, {np.percentile(da, 97.5):.2f}]",
                   "boot_q_run_frac_le0": round(float((da <= 0).mean()), 4), "boot_B": B, "seed": SEED, "note": note, "protocol": PROTOCOL[bm]}
            if bm == "lc":
                conv = [t.split("__")[0] for t in ids]
                cs = sorted(set(conv))
                ci = np.array([cs.index(c) for c in conv])
                cnt = rng.multinomial(len(cs), [1 / len(cs)] * len(cs), size=B)  # B x conv
                Wc = cnt[:, ci].astype(float)
                Wc /= Wc.sum(1, keepdims=True)
                PA2, PB2 = Wc @ GA.T, Wc @ GB.T
                ds = np.take_along_axis(PA2, ra, 1).mean(1) - np.take_along_axis(PB2, rb, 1).mean(1)
                row["boot_session_run_ci95"] = f"[{np.percentile(ds, 2.5):.2f}, {np.percentile(ds, 97.5):.2f}]"
                row["n_sessions"] = len(cs)
                pos = 0
                for c in cs:
                    m = ci == cs.index(c)
                    dd = GA[:, m].mean() - GB[:, m].mean()
                    pos += dd > 0
                    sess_rows.append({"actor": actor, "task": task, "method_a": x, "method_b": y, "from_iter": a, "to_iter": b,
                                      "session": c, "n_questions": int(m.sum()), "gain_a": round(GA[:, m].mean(), 3),
                                      "gain_b": round(GB[:, m].mean(), 3), "diff": round(dd, 3)})
                row["sessions_diff_gt0"] = f"{pos}/{len(cs)}"
            contr.append(row)
wcsv("contrasts.csv", contr)
wcsv("contrasts_by_session.csv", sess_rows)

# ---------------------------------------------------------------- anchors (paper Table ablation_percat, Qwen F1; work-order S1->S5)
TABLE = {"multi-hop": {"grse": 53.4, "mask": 46.7, "wo": 53.0, "g1": 51.5, "indep": 50.7},
         "temporal": {"grse": 73.4, "mask": 72.8, "wo": 72.7, "g1": 72.8, "indep": 71.2},
         "open-domain": {"grse": 43.3, "mask": 40.4, "wo": 41.2, "g1": 40.6, "indep": 43.5},
         "single-hop": {"grse": 59.1, "mask": 59.0, "wo": 64.7, "g1": 59.5, "indep": 60.8}}
WO_ANCHOR = {"grse": (50.68, 53.45), "mask": (51.58, 46.70), "indep": (53.49, 50.75), "g1": (52.07, 51.51)}
anc = []
for t, d in TABLE.items():
    for st_, v in d.items():
        labs = groups.get(("lc", "qwen", t, st_), [])
        if not labs:
            anc.append({"task": t, "setting": st_, "table_f1": v, "n_runs": 0}); continue
        s5 = np.mean([mean_f1(CURVE[l][5]) for l in labs])
        s1 = np.mean([mean_f1(CURVE[l][1]) for l in labs])
        row = {"task": t, "setting": st_, "n_runs": len(labs), "table_f1": v, "recomputed_S5": round(s5, 2), "match_0.05": abs(round(s5, 1) - v) < 0.051,
               "recomputed_S1": round(s1, 2)}
        if t == "multi-hop" and st_ in WO_ANCHOR:
            row["workorder_S1_S5"] = f"{WO_ANCHOR[st_][0]}->{WO_ANCHOR[st_][1]}"
            row["workorder_match"] = abs(s1 - WO_ANCHOR[st_][0]) < 0.006 and abs(s5 - WO_ANCHOR[st_][1]) < 0.006
        anc.append(row)
wcsv("anchor_check.csv", anc)

# ---------------------------------------------------------------- diagnosis coverage / types / linkage
TOOL_UNCERTAIN = {"tool_failure", "uncertain", "tool_error", "unknown"}
cov, ftype, link, link_diag, chains = [], collections.Counter(), [], [], []
ftype_q = collections.defaultdict(set)
for lab, r in sorted(runs.items()):
    if r["family"] != "grse" or not r.get("grpo"):
        continue
    for its in sorted(r["grpo"], key=int):
        it = int(its)
        g = r["grpo"][its]
        grs = g.get("groups", [])
        cc = g.get("critic_coverage") or {}
        has_field = any(x.get("has_failure_analysis_field") for x in grs)
        prev = (r.get("checkpoints") or {}).get(str(it - 1)) or {}
        empty_before = lib_size(r, it - 1) == 0
        st = collections.Counter(x.get("audit_status") for x in grs)
        n_any = sum(bool(x.get("failure_analysis")) for x in grs)
        n_fail = sum(any(dg.get("action") in ("refine", "induce") for dg in (x.get("failure_analysis") or [])) for x in grs)
        full_ref = sum(max([v for v in (x.get("rewards") or []) if v is not None] or [0]) >= FULL for x in grs)
        equal = sum(len(set(round(v, 9) for v in (x.get("rewards") or []) if v is not None)) <= 1 for x in grs)
        cites = sum(bool(dg.get("successful_contrast")) for x in grs for dg in (x.get("failure_analysis") or []))
        ndiag = sum(len(x.get("failure_analysis") or []) for x in grs)
        NA = "N/A (no critic audit saved)"
        if not cc and not any(x.get("audit_status") for x in grs):
            cc = {k: NA for k in ("critic_requested_groups", "critic_valid_groups", "critic_repaired_groups", "critic_partial_groups", "critic_invalid_groups")}
        cov.append({"label": lab, "benchmark": bench(lab), "actor": r["actor"], "task": r["task"], "setting": r["setting"], "role": r["role"],
                    "iteration": it, "library_empty_before": empty_before, "credit_files": len(grs),
                    "critic_requested_groups": cc.get("critic_requested_groups"), "valid": cc.get("critic_valid_groups", st.get("valid")),
                    "repaired": cc.get("critic_repaired_groups", st.get("repaired")), "partial": cc.get("critic_partial_groups", st.get("partial")),
                    "invalid": cc.get("critic_invalid_groups", st.get("invalid")),
                    "audit_status_counts_from_files": json.dumps(dict(st)),
                    "missing_vs_requested": (cc.get("critic_requested_groups") - len(grs)) if isinstance(cc.get("critic_requested_groups"), int) else "N/A",
                    "no_diagnosis_groups": cc.get("critic_no_diagnosis_groups") if has_field else "N/A",
                    "groups_with_any_diagnosis": n_any if has_field else "N/A",
                    "groups_with_edit_diagnosis": n_fail if has_field else "N/A",
                    "n_diagnoses": ndiag if has_field else "N/A",
                    "groups_with_full_score_reference": full_ref, "groups_all_rewards_equal": equal,
                    "rollouts_per_group": " ".join(sorted({str(len(x.get('rewards') or [])) for x in grs})),
                    "diagnoses_citing_success_contrast": cites if has_field else "N/A"})
        if not has_field:
            continue
        # failure type x action
        for x in grs:
            rw = [v for v in (x.get("rewards") or []) if v is not None]
            fr = "full_ref" if rw and max(rw) >= FULL else "no_full_ref"
            eq = "equal" if len(set(round(v, 9) for v in rw)) <= 1 else "unequal"
            for dg in x.get("failure_analysis") or []:
                k = (bench(lab), r["actor"], r["task"], r["setting"], r["role"], dg.get("agent"), dg.get("failure_type"), dg.get("action"),
                     fr, eq, "empty_library" if empty_before else "with_skills")
                ftype[k] += 1
                ftype_q[k].add((lab, x.get("task_id") or x.get("group_id")))
        # linkage per agent / skill
        before = {a: {s["skill_id"]: s["body_md5"] for s in v["skills"]} for a, v in (prev.get("agents") or {}).items()}
        cand = {a: {s["skill_id"]: s["body_md5"] for s in v["skills"]} for a, v in (g.get("candidates") or {}).items()}
        gate = ((g.get("gate") or {}).get("per_agent") or {})
        agents = sorted(set(before) | set(cand) | {dg.get("agent") for x in grs for dg in (x.get("failure_analysis") or []) if dg.get("agent")})
        for a in agents:
            bf, cd = before.get(a, {}), cand.get(a)
            diags = [(x, dg) for x in grs for dg in (x.get("failure_analysis") or []) if dg.get("agent") == a]
            ga = gate.get(a, {})
            added = sorted(set(cd or {}) - set(bf)) if cd is not None else []
            for sid in sorted(set(bf) | set(cd or {})):
                ch = "no candidate saved" if cd is None else ("added" if sid not in bf else "removed" if sid not in cd else
                                                               "rewritten" if bf[sid] != cd[sid] else "unchanged")
                ref = [dg for x, dg in diags if dg.get("skill_id") == sid and dg.get("action") == "refine"]
                non = [dg for x, dg in diags if dg.get("skill_id") == sid and dg.get("action") == "none"]
                link.append({"label": lab, "actor": r["actor"], "task": r["task"], "setting": r["setting"], "role": r["role"],
                             "iteration": it, "agent": a, "skill_id": sid, "body_before": bf.get(sid), "body_candidate": (cd or {}).get(sid),
                             "change": ch, "n_refine_diagnoses": len(ref), "n_none_diagnoses_on_skill": len(non),
                             "gradient_verdict": (((g.get("gradients") or {}).get(a) or {}).get(sid) or {}).get("verdict"),
                             "gate_changed": ga.get("changed"), "gate_accepted": ga.get("accepted")})
            n_ind = sum(dg.get("action") == "induce" for x, dg in diags)
            link.append({"label": lab, "actor": r["actor"], "task": r["task"], "setting": r["setting"], "role": r["role"],
                         "iteration": it, "agent": a, "skill_id": "(agent-level: induce)", "change": f"added {len(added)}",
                         "n_induce_diagnoses": n_ind, "n_none_diagnoses_agent": sum(dg.get("action") == "none" for x, dg in diags),
                         "gate_changed": ga.get("changed"), "gate_accepted": ga.get("accepted")})
            for x, dg in diags:
                act, sid = dg.get("action"), dg.get("skill_id")
                if act == "refine":
                    if cd is None:
                        status = "no candidate saved"
                    elif not sid or sid not in bf:
                        status = "unlinkable: skill id not in library before"
                    else:
                        status = "target rewritten" if sid in cd and cd[sid] != bf[sid] else ("target removed" if sid not in cd else "target unchanged")
                elif act == "induce":
                    status = "new skill added for agent same iteration" if added else ("no candidate saved" if cd is None else "no new skill")
                else:
                    status = "none (no edit proposed by this diagnosis)"
                tool_unc = dg.get("failure_type") in TOOL_UNCERTAIN
                link_diag.append({"label": lab, "actor": r["actor"], "task": r["task"], "setting": r["setting"], "role": r["role"],
                                  "iteration": it, "agent": a, "task_id": x.get("task_id"), "failure_type": dg.get("failure_type"),
                                  "action": act, "skill_id": sid, "linkage": status, "gate_changed": ga.get("changed"),
                                  "gate_accepted": ga.get("accepted"), "tool_or_uncertain_with_edit": tool_unc and act != "none",
                                  "cites_success": bool(dg.get("successful_contrast"))})
                chains.append((lab, it, a, x, dg, status, ga, bf, cd))

wcsv("diagnosis_coverage.csv", cov)
rows = []
for k, n in sorted(ftype.items(), key=lambda kv: [str(v) for v in kv[0]]):
    rows.append(dict(zip(["benchmark", "actor", "task", "setting", "role", "agent", "failure_type", "action", "reference", "reward_spread",
                          "library_state"], k), n_diagnoses=n, n_distinct_questions=len(ftype_q[k])))
wcsv("failure_type_action.csv", rows)
wcsv("edit_linkage.csv", link)
wcsv("edit_linkage_by_diagnosis.csv", link_diag)
json.dump({"n_chains": len(chains)}, open(os.path.join(RES, "_chains_meta.json"), "w"))

# ---------------------------------------------------------------- plots
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ORDER = ["grse", "mask", "indep", "g1", "wo"]
NAMES = {"grse": "GRSE", "mask": "MASkills", "indep": "G=4 indep.", "g1": "G=1", "wo": "w/o structure"}
for actor in ("qwen", "gemma"):
    for tasks, tag in ((["multi-hop", "temporal", "single-hop"], "lc_main3"), (["open-domain"], "lc_open_domain")):
        sets = [s for s in ORDER if any(r["actor"] == actor and r["task"] in tasks and r["setting"] == s and r["role"] == "table" and l in CURVE
                                        for l, r in runs.items())]
        if not sets:
            continue
        fig, axs = plt.subplots(len(tasks), len(sets), figsize=(2.3 * len(sets) + 0.6, 2.1 * len(tasks) + 0.5), sharey="row", squeeze=False)
        for i, t in enumerate(tasks):
            for j, s in enumerate(sets):
                ax = axs[i][j]
                labs = [l for l, r in runs.items() if r["actor"] == actor and r["task"] == t and r["setting"] == s and r["role"] == "table" and l in CURVE]
                its = list(range(0, 6))
                ys = []
                for l in labs:
                    xs = [k for k in its if k in CURVE[l]]
                    y = [mean_f1(CURVE[l][k]) for k in xs]
                    ax.plot(xs, y, color="#9c9c9c", lw=0.8)
                    ys.append(dict(zip(xs, y)))
                xs = [k for k in its if ys and all(k in d for d in ys)]
                if xs:
                    ax.plot(xs, [np.mean([d[k] for d in ys]) for k in xs], color="#257de0", lw=2, marker="o", ms=4)
                ax.set_xticks(range(0, 6))
                ax.grid(axis="y", color="#e5e5e5", lw=0.6)
                for sp in ("top", "right"):
                    ax.spines[sp].set_visible(False)
                if i == 0:
                    ax.set_title(f"{NAMES[s]} (n={len(labs)})", fontsize=9)
                if j == 0:
                    ax.set_ylabel(f"{t}\ntest F1", fontsize=9)
                if i == len(tasks) - 1:
                    ax.set_xlabel("iteration (0 = empty library)", fontsize=8)
                ax.tick_params(labelsize=8)
        fig.suptitle(f"LoCoMo, {actor} actor: test F1 per iteration (grey = single run, blue = mean; exploratory)", fontsize=9)
        fig.tight_layout()
        fig.savefig(os.path.join(RES, f"curves_{tag}_{actor}.png"), dpi=160)
        plt.close(fig)
print("done")
