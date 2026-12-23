import json,glob,sys,collections,os
W=sys.argv[1]
c=collections.Counter()
for lib in sorted(os.listdir(W+"/libs")):
    for f in glob.glob(f"{W}/libs/{lib}/mask_credit/*.json"):
        d=json.load(open(f)); r=str(d.get("raw_response",""))
        c[(lib,"mask","to" if ("timed out" in r.lower() or "error" in r.lower()[:40]) else "ok")]+=1
    for f in glob.glob(f"{W}/libs/{lib}/grse_credit/*.json"):
        s=open(f).read()
        c[(lib,"grse","err" if '"error"' in s[:30] else ("to" if "APITimeoutError" in s or "timed out" in s.lower() else "ok"))]+=1
    for f in glob.glob(f"{W}/libs/{lib}/rollouts/*.json"):
        s=open(f).read()
        if "APITimeoutError" in s or "Request timed out" in s: c[(lib,"roll","to")]+=1
        else: c[(lib,"roll","ok")]+=1
    for f in glob.glob(f"{W}/libs/{lib}/delete/*/*.json"):
        s=open(f).read()
        c[(lib,"del","to" if ("timed out" in s.lower()) else "ok")]+=1
libs=sorted({k[0] for k in c})
print("lib mask(ok/to) grse(ok/to/err) roll(ok/to) del(ok/to)")
for l in libs:
    g=lambda p,s:c[(l,p,s)]
    print(l, f"{g('mask','ok')}/{g('mask','to')}", f"{g('grse','ok')}/{g('grse','to')}/{g('grse','err')}", f"{g('roll','ok')}/{g('roll','to')}", f"{g('del','ok')}/{g('del','to')}")
