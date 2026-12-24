"""Read-only extraction for the evolution-dynamics and structured-failure analysis.

Usage: python -I ed_extract.py runs.tsv outdir
runs.tsv columns (tab separated, header): label setting task actor family run_dir
family: grse (GRSE code path: grpo/iter_*), mask (MASkills), other.
Writes one JSON per run to outdir/<label with / replaced by __>.json. Never writes inside run_dir.
"""
import csv, glob, hashlib, json, os, re, sys

ABSTAIN_RE = re.compile(r"not (mentioned|specified|available|found|stated)|no information|unknown|cannot be determined")


def abstains(a):
    a = (a or "").strip().lower()
    return not a or bool(ABSTAIN_RE.search(a))


def md5(s):
    return hashlib.md5(s.encode()).hexdigest()


def file_md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None


def eff_hash(role, skills):
    # what render_skill_library injects: role + ordered (name, description, body); metadata excluded
    payload = json.dumps([role, [[s.get("name"), s.get("description"), s.get("body")] for s in skills]], ensure_ascii=False)
    return md5(payload)[:12]


def short(x, n=600):
    if isinstance(x, str):
        return x[:n]
    if isinstance(x, list):
        return [short(v, n) for v in x]
    if isinstance(x, dict):
        return {k: short(v, n) for k, v in x.items() if k != "raw_response"}
    return x


BODIES = {}


def lib_summary(adir):
    lib = os.path.join(adir, "skill_library.json")
    if not os.path.exists(lib):
        return None
    skills = json.load(open(lib)).get("skills", [])
    role = open(os.path.join(adir, "role.md")).read() if os.path.exists(os.path.join(adir, "role.md")) else ""
    out = []
    for s in skills:
        b = s.get("body") or ""
        h = md5(b)[:12]
        BODIES[h] = b
        out.append({"skill_id": s.get("skill_id") or s.get("name"), "name": s.get("name"), "body_md5": h,
                    "provenance": s.get("provenance")})
    return {"n_skills": len(skills), "eff_hash": eff_hash(role, skills), "skills": out}


def cand_summary(pol):
    skills = (pol.get("skill_library") or {}).get("skills", [])
    out = []
    for s in skills:
        b = s.get("body") or ""
        h = md5(b)[:12]
        BODIES[h] = b
        out.append({"skill_id": s.get("skill_id") or s.get("name"), "name": s.get("name"), "body_md5": h,
                    "provenance": s.get("provenance")})
    return {"n_skills": len(skills), "eff_hash": eff_hash(pol.get("role") or "", skills), "skills": out}


def numeric(d):
    return {k: v for k, v in d.items() if isinstance(v, (int, float, bool)) or v is None}


def extract(row):
    d = row["run_dir"]
    out = {k: row[k] for k in row}
    out["found"] = os.path.isdir(d)
    if not out["found"]:
        return out
    out["config_md5"] = (file_md5(f"{d}/config.json") or "")[:12]
    out["options_md5"] = (file_md5(f"{d}/grpo/options.json") or "")[:12]
    # per-question states
    states = {}
    for split in ("val", "test"):
        for it in range(0, 8):
            fs = glob.glob(f"{d}/trajectories_{split}/iter_{it}/episode_*.json")
            if not fs:
                continue
            m = {}
            dup = 0
            for f in fs:
                e = json.load(open(f))
                md = e.get("metadata", {})
                tid = str(e["task"].get("task_id") or e["task"].get("question"))
                if tid in m:
                    dup += 1
                    continue
                m[tid] = [e.get("reward"), (md.get("qa_metrics") or {}).get("f1"), abstains(md.get("final_answer"))]
            states[f"{split}/{it}"] = m
            if dup:
                out.setdefault("duplicate_episode_ids", {})[f"{split}/{it}"] = dup
    out["states"] = states
    # checkpoints
    iters = {}
    for cdir in sorted(glob.glob(f"{d}/checkpoints/iter_*")):
        it = int(cdir.rsplit("_", 1)[1])
        rec = {"agents": {}}
        for adir in sorted(glob.glob(f"{cdir}/agent_*")):
            s = lib_summary(adir)
            if s is not None:
                rec["agents"][os.path.basename(adir)] = s
        mp = f"{cdir}/meta.json"
        if os.path.exists(mp):
            meta = json.load(open(mp))
            rec["training_stats"] = numeric(meta.get("training_stats") or {})
        iters[it] = rec
    out["checkpoints"] = iters
    tc = f"{d}/metrics/training_curve.jsonl"
    if os.path.exists(tc):
        out["training_curve"] = [numeric(json.loads(l)) for l in open(tc) if l.strip()]
    if row["family"] != "grse":
        return out
    # GRSE code path
    grpo = {}
    for gdir in sorted(glob.glob(f"{d}/grpo/iter_*")):
        it = int(gdir.rsplit("_", 1)[1])
        rec = {"files": sorted({re.sub(r"credit_.*\.json", "credit_*.json", os.path.basename(f)) for f in glob.glob(f"{gdir}/*")})}
        # group -> task map from train episodes
        gmap, grew = {}, {}
        for f in glob.glob(f"{d}/trajectories/iter_{it}/episode_*.json"):
            e = json.load(open(f))
            g = ((e.get("metadata") or {}).get("grpo") or {})
            if g.get("group_id"):
                gmap[g["group_id"]] = str(e["task"].get("task_id"))
                grew.setdefault(g["group_id"], {})[g.get("rollout_index")] = e.get("reward")
        rec["n_train_episodes"] = sum(len(v) for v in grew.values())
        for name in ("critic_coverage.json",):
            p = f"{gdir}/{name}"
            if os.path.exists(p):
                rec["critic_coverage"] = json.load(open(p))
        p = f"{gdir}/failure_analysis.json"
        if os.path.exists(p):
            fa = json.load(open(p))
            rec["fa_categories"] = fa.get("categories")
            rec["fa_patterns"] = [{k: v for k, v in pt.items() if k != "examples"} for pt in fa.get("patterns", [])]
        p = f"{gdir}/updates.json"
        if os.path.exists(p):
            u = json.load(open(p))
            rec["gradients"] = {a: {sid: {k: g.get(k) for k in ("verdict", "utility_score", "n_credits", "redundant_with")}
                                    for sid, g in (v or {}).items()} for a, v in (u.get("gradients") or {}).items()}
            rec["gradient_text"] = {a: {sid: short({k: g.get(k) for k in ("summary", "suggested_edit")}, 800)
                                        for sid, g in (v or {}).items()} for a, v in (u.get("gradients") or {}).items()}
            res = {}
            for a, v in (u.get("residuals") or {}).items():
                try:
                    res[a] = short(json.loads(v), 400) if isinstance(v, str) else short(v, 400)
                except Exception:
                    res[a] = {"unparsed": short(v, 400)}
            rec["residuals"] = res
            rec["induction_evidence_n"] = {a: len(v or []) for a, v in (u.get("induction_evidence") or {}).items()}
            rec["operations"] = u.get("operations")
            rec["gate"] = u.get("gate")
            rec["candidates"] = {a: cand_summary(pol) for a, pol in (u.get("candidate_policies") or {}).items()}
        groups = []
        for f in sorted(glob.glob(f"{gdir}/credit_*.json")):
            c = json.load(open(f))
            gid = c.get("group_id") or os.path.basename(f)[7:-5]
            base_gid = re.sub(r"-r\d+$", "", gid)
            cr = c.get("credit") or {}
            audit = cr.get("validation_audit") or {}
            inner = cr.get("credit") or {}
            g = {"group_id": gid, "task_id": gmap.get(base_gid), "rewards": c.get("rewards"),
                 "group_rewards": [grew.get(base_gid, {}).get(i) for i in sorted(grew.get(base_gid, {}))],
                 "audit_status": audit.get("status"), "repair_attempted": audit.get("repair_attempted"),
                 "repair_succeeded": audit.get("repair_succeeded"), "accepted_diagnoses": audit.get("accepted_diagnoses"),
                 "issues": [short(i, 300) for a in audit.get("attempts") or [] for i in (a.get("issues") or [])],
                 "has_failure_analysis_field": "failure_analysis" in cr,
                 "failure_analysis": short(cr.get("failure_analysis"), 700) if cr.get("failure_analysis") is not None else None,
                 "skill_credits": short(inner.get("skill_credits"), 300),
                 "residual_agents": sorted((inner.get("residuals") or {}).keys()),
                 "category": cr.get("category")}
            groups.append(g)
        rec["groups"] = groups
        grpo[it] = rec
    out["grpo"] = grpo
    return out


def main():
    tsv, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    for row in csv.DictReader(open(tsv), delimiter="\t"):
        BODIES.clear()
        r = extract(row)
        r["bodies"] = dict(BODIES)
        fn = os.path.join(outdir, row["label"].replace("/", "__") + ".json")
        json.dump(r, open(fn, "w"))
        print(row["label"], r["found"], sorted((k, len(v)) for k, v in (r.get("states") or {}).items() if k.startswith("test")),
              "grpo_iters", len(r.get("grpo") or {}), flush=True)


if __name__ == "__main__":
    main()
