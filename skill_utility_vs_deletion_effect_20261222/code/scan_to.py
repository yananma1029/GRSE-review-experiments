"""Count critic outputs that record a failed LLM call (same rule as p0b.call_failed), per library.
usage: python3 scan_to.py <work dir>     (run from the directory that holds p0b.py)"""
import ast, collections, glob, json, os, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p0b.py")).read()
fn = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "call_failed"][0]
ns = {}
exec(compile(ast.Module([fn], []), "call_failed", "exec"), ns)
W = sys.argv[1]
print("lib grse(ok/failed) mask(ok/failed) rollouts deletion_runs")
for lib in sorted(os.listdir(f"{W}/libs")):
    c = collections.Counter()
    for ph in ("grse_credit", "mask_credit"):
        for f in glob.glob(f"{W}/libs/{lib}/{ph}/*.json"):
            c[(ph, ns["call_failed"](ph, json.load(open(f))))] += 1
    n_roll = len(glob.glob(f"{W}/libs/{lib}/rollouts/*.json"))
    n_del = len(glob.glob(f"{W}/libs/{lib}/delete/*/*.json"))
    print(lib, f"{c[('grse_credit', False)]}/{c[('grse_credit', True)]}",
          f"{c[('mask_credit', False)]}/{c[('mask_credit', True)]}", n_roll, n_del)
