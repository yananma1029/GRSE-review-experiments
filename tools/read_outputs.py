#!/usr/bin/env python3
"""Read the packed review-experiment outputs.

    from read_outputs import read_jsonl, load_trajectories
    rows = read_jsonl("skill_utility_vs_deletion_effect_20261222/libraries/<lib>/grse_critic_credits.jsonl.gz")
    trajs = load_trajectories("skill_utility_vs_deletion_effect_20261222/libraries/<lib>/diagnosis_rollouts.jsonl.gz")

``load_trajectories`` puts the LoCoMo conversation (``task.session_meta``) back into each trajectory
from ``shared/locomo_conversations.jsonl.gz`` of the same experiment and checks its sha256, so the
result is the trajectory exactly as the experiment script saved it.
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path


def read_jsonl(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(line) for line in f]


def _shared_file(path):
    for parent in Path(path).resolve().parents:
        cand = parent / "shared" / "locomo_conversations.jsonl.gz"
        if cand.exists():
            return cand
    return None


_CACHE = {}


def conversations(path):
    shared = _shared_file(path)
    if shared is None:
        return {}
    if shared not in _CACHE:
        _CACHE[shared] = {r["sample_id"]: r for r in read_jsonl(shared)}
    return _CACHE[shared]


def restore(traj, convs):
    meta = (traj.get("task") or {}).get("session_meta")
    if isinstance(meta, dict) and "see_shared" in meta:
        rec = convs[meta["see_shared"]]
        text = json.dumps(rec["session_meta"], ensure_ascii=False, sort_keys=True)
        assert hashlib.sha256(text.encode()).hexdigest() == meta["sha256"], meta["see_shared"]
        traj = dict(traj, task=dict(traj["task"], session_meta=rec["session_meta"]))
    return traj


def load_trajectories(path):
    """Rows of a rollouts file, with the full trajectory restored under ``trajectory``."""
    convs = conversations(path)
    return [dict(r, trajectory=restore(r["trajectory"], convs)) for r in read_jsonl(path)]


if __name__ == "__main__":
    rows = load_trajectories(sys.argv[1]) if "rollouts" in sys.argv[1] else read_jsonl(sys.argv[1])
    print(f"{len(rows)} rows; first row keys: {list(rows[0])}")
