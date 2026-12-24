#!/usr/bin/env python3
"""Run only the deletion phase of one P0-B library on another server, ahead of its worker.
phase_delete skips existing outputs, so the worker later runs only what is left; .done markers are
left to the worker.   usage: python p0b_delete_only.py --lib ID --url URL [--workers N]"""
import argparse
import json
import time

import p0b

p = argparse.ArgumentParser()
p.add_argument("--lib", required=True)
p.add_argument("--url", required=True)
p.add_argument("--workers", type=int, default=32)
a = p.parse_args()
setting = a.lib.split("_")[0]
trainer = p0b.build_trainer(setting, a.url)[0]
q = json.loads((p0b.W / f"questions_{setting}.json").read_text())
t0 = time.time()
p0b.phase_delete(trainer, a.lib, p0b.load_lib(a.lib), q["eval"], a.workers)
print(f"{time.strftime('%F %T')} {a.lib} delete-only done {(time.time() - t0) / 60:.1f} min", flush=True)
