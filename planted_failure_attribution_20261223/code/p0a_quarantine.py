"""Move P0-A critic outputs that may record a failed LLM call to work_p0a/<split>/timeout_quarantine."""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
import p0b
base = Path("work_p0a") / sys.argv[1]
moved = {}
for f in sorted((base / "critics").glob("*/*/*.json")):
    name = f.parts[-3]; d = json.loads(f.read_text())
    if "error" in d:
        bad = True
    elif name in ("maskills_single", "independent"):
        bad = any(len(c) == 0 for c in d["credits"])     # pre-fix files kept no raw text: re-run every empty answer
    else:
        bad = p0b.call_failed("grse_credit", d)
    if bad:
        dst = base / "timeout_quarantine" / f.relative_to(base / "critics")
        dst.parent.mkdir(parents=True, exist_ok=True); f.rename(dst)
        moved[name] = moved.get(name, 0) + 1
print(moved)
