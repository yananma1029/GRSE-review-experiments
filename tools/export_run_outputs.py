#!/usr/bin/env python3
"""Pack the raw outputs of the review experiments into the layout of review_experiments/.

The experiment scripts write one small JSON file per rollout / critic call / deletion run.  This
script packs them per library (P0-B) or per condition (P0-A) into gzipped JSON-lines files with
readable names, and writes a manifest.  Nothing is filtered except:

* critic outputs that recorded a failed LLM call were moved to ``timeout_quarantine/`` by the
  experiment scripts and re-run; the quarantine is not exported (its size is in the manifest);
* the LoCoMo conversation that the environment embeds in every trajectory (``task.session_meta``,
  ~140 KB, identical for all questions of a conversation) is stored once per conversation in
  ``shared/locomo_conversations.jsonl.gz`` and replaced in the trajectory by
  ``{"see_shared": "<sample_id>", "sha256": ...}``.  ``load_trajectories`` in
  ``tools/read_outputs.py`` puts it back.

usage:
  python export_run_outputs.py skill_utility --work <p0b work dir> [--work <second work dir>] --out <dir>
  python export_run_outputs.py planted_failure --work <p0a work dir> --out <dir>   (also A': work_p0a_cf)
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

BENCH = {"lc1": "locomo-multihop", "lc2": "locomo-temporal", "lc4": "locomo-singlehop", "pw": "phantomwiki"}
METHOD = {"grse": "grse-trained", "mask": "maskills-trained"}


def readable(lib):
    """lc1_grse_r1_it5 -> locomo-multihop__grse-trained__run1__iter5"""
    bench, method, run, it = lib.split("_")
    return f"{BENCH[bench]}__{METHOD[method]}__run{run[1:]}__iter{it[2:]}"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Conversations:
    """Collects each LoCoMo conversation once and strips it from the trajectories."""

    def __init__(self):
        self.seen = {}

    def strip(self, traj):
        task = traj.get("task") or {}
        meta = task.get("session_meta")
        if meta is None:
            return traj
        text = json.dumps(meta, ensure_ascii=False, sort_keys=True)
        key = task.get("sample_id")
        digest = sha(text)
        if key in self.seen:
            assert self.seen[key][0] == digest, f"conversation {key} differs between trajectories"
        else:
            self.seen[key] = (digest, meta)
        task = dict(task, session_meta={"see_shared": key, "sha256": digest})
        return dict(traj, task=task)

    def write(self, path):
        if not self.seen:
            return 0
        path.parent.mkdir(parents=True, exist_ok=True)
        old = {}
        if path.exists():
            with gzip.open(path, "rt") as f:
                old = {r["sample_id"]: r for r in map(json.loads, f)}
        for key, (digest, meta) in self.seen.items():
            assert key not in old or old[key]["sha256"] == digest
            old[key] = {"sample_id": key, "sha256": digest, "session_meta": meta}
        with gzip.open(path, "wt") as f:
            for key in sorted(old):
                f.write(json.dumps(old[key], ensure_ascii=False) + "\n")
        return len(old)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with gzip.open(path, "wt") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    return n


def load(p):
    return json.loads(p.read_text())


def count(d):
    return sum(1 for _ in d.rglob("*.json")) if d.exists() else 0


def export_questions(data, target, conv):
    """{split: [task, ...]} with the LoCoMo conversation stripped as in the trajectories."""
    data = {split: [conv.strip({"task": t})["task"] for t in tasks] if isinstance(tasks, list) else tasks
            for split, tasks in data.items()}
    text = json.dumps(data, ensure_ascii=False, sort_keys=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        with gzip.open(target, "rt") as f:
            assert f.read() == text, f"{target}: questions differ between sites"
        return
    with gzip.open(target, "wt") as f:
        f.write(text)


# ── P0-B: skill utility vs. deletion effect ───────────────────────────────
def export_skill_utility(args):
    out = Path(args.out)
    conv = Conversations()
    manifest = {"libraries": {}, "id_map": {}}
    for work in map(Path, args.work):
        libs = load(work / "libraries.json")
        for lib in sorted(libs):
            src = work / "libs" / lib
            if not (src / "delete.done").exists():
                continue
            name = readable(lib)
            dst = out / "libraries" / name
            rows = []
            for p in sorted((src / "rollouts").glob("*.json")):
                qid, sample = p.stem.rsplit("__", 1)
                rows.append({"question_id": qid, "sample": sample, "trajectory": conv.strip(load(p))})
            n_roll = write_jsonl(dst / "diagnosis_rollouts.jsonl.gz", rows)
            n_grse = write_jsonl(dst / "grse_critic_credits.jsonl.gz",
                                 ({"question_id": p.stem, **load(p)} for p in sorted((src / "grse_credit").glob("*.json"))))
            n_mask = write_jsonl(dst / "maskills_critic_credits.jsonl.gz",
                                 ({"question_id": p.stem.rsplit("__", 1)[0], "sample": p.stem.rsplit("__", 1)[1], **load(p)}
                                  for p in sorted((src / "mask_credit").glob("*.json"))))
            n_del = write_jsonl(dst / "deletion_eval.jsonl.gz",
                                ({"condition": p.parent.name, "question_id": p.stem.rsplit("__", 1)[0],
                                  "repeat": int(p.stem.rsplit("__r", 1)[1]), **load(p)}
                                 for p in sorted((src / "delete").glob("*/*.json"))))
            snap = work.parent / "snapshots" / lib
            for f in sorted(snap.glob("agent_*/*")):
                target = dst / "skill_library" / f.parent.name / f.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(f.read_text())
            if (src / "timing.jsonl").exists():
                (dst / "timing.jsonl").write_text((src / "timing.jsonl").read_text())
            manifest["id_map"][lib] = name
            manifest["libraries"][name] = {
                "source_id": lib, "source_site": str(work), **{k: v for k, v in libs[lib].items() if k != "skills"},
                "rows": {"diagnosis_rollouts": n_roll, "grse_critic_credits": n_grse,
                         "maskills_critic_credits": n_mask, "deletion_eval": n_del},
                "quarantined_failed_calls": {ph: count(work / "timeout_quarantine" / lib / ph)
                                             for ph in ("grse_credit", "mask_credit")}}
            print(f"{lib} -> {name}: {n_roll} rollouts, {n_grse}+{n_mask} credits, {n_del} deletion runs", flush=True)
        for q in sorted(work.glob("questions_*.json")):
            export_questions(load(q), out / "questions" / f"{BENCH[q.stem.split('_', 1)[1]]}.json.gz", conv)
        log = work / "repair_log.jsonl"
        if log.exists():
            with open(out / "repair_log.jsonl", "a") as f:
                f.write(log.read_text())
    manifest["locomo_conversations"] = conv.write(out / "shared" / "locomo_conversations.jsonl.gz")
    merge_manifest(out, manifest)


# ── P0-A: planted failures ────────────────────────────────────────────────
def export_planted_failure(args):
    work, out = Path(args.work[0]), Path(args.out)
    conv = Conversations()
    manifest = {"splits": {}}
    if (work / "questions.json").exists():
        export_questions(load(work / "questions.json"), out / "questions.json.gz", conv)
    if (work / "conditions.json").exists():
        out.mkdir(parents=True, exist_ok=True)
        (out / "conditions.json").write_text((work / "conditions.json").read_text())
    for split_dir in sorted(p for p in work.iterdir() if p.is_dir()):
        split = split_dir.name
        info = {"rollouts": {}, "critics": {}}
        # "rollouts" (versions 1-2) or "groups" (A' counterfactual pairs: <question>__<position in group>)
        for sub in ("rollouts", "groups"):
            for cond_dir in sorted((split_dir / sub).glob("*")):
                rows = []
                for p in sorted(cond_dir.glob("*.json")):
                    qid, sample = p.stem.rsplit("__", 1)
                    rows.append({"condition": cond_dir.name, "question_id": qid, "sample": sample,
                                 "trajectory": conv.strip(load(p))})
                info["rollouts"][f"{sub}/{cond_dir.name}"] = write_jsonl(
                    out / split / sub / f"{cond_dir.name}.jsonl.gz", rows)
        for crit_dir in sorted((split_dir / "critics").glob("*")):
            rows = [{"critic": crit_dir.name, "condition": p.parent.name, "question_id": p.stem, **load(p)}
                    for p in sorted(crit_dir.glob("*/*.json"))]
            info["critics"][crit_dir.name] = write_jsonl(out / split / "critics" / f"{crit_dir.name}.jsonl.gz", rows)
        for p in sorted(split_dir.glob("*.json")) + sorted(split_dir.glob("*.md")) + sorted(split_dir.glob("*.csv")) \
                + sorted(split_dir.glob("review/*")):
            (out / split / p.relative_to(split_dir)).parent.mkdir(parents=True, exist_ok=True)
            (out / split / p.relative_to(split_dir)).write_text(p.read_text())
        info["quarantined_failed_calls"] = count(split_dir / "timeout_quarantine")
        manifest["splits"][split] = info
        print(split, json.dumps(info), flush=True)
    manifest["locomo_conversations"] = conv.write(out / "shared" / "locomo_conversations.jsonl.gz")
    merge_manifest(out, manifest)


def merge_manifest(out, new):
    path = out / "manifest.json"
    old = load(path) if path.exists() else {}
    for k, v in new.items():
        old[k] = {**old.get(k, {}), **v} if isinstance(v, dict) else v
    files = {}
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files[str(p.relative_to(out))] = hashlib.md5(p.read_bytes()).hexdigest()
    old["file_md5"] = files
    path.write_text(json.dumps(old, indent=1, ensure_ascii=False) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("experiment", choices=["skill_utility", "planted_failure"])
    p.add_argument("--work", action="append", required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    {"skill_utility": export_skill_utility, "planted_failure": export_planted_failure}[args.experiment](args)


if __name__ == "__main__":
    main()
