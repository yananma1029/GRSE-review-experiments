"""Read-only checks on exported scores. No model calls or access to training directories."""
from pathlib import Path
import csv, json, statistics as st
from collections import Counter
root = Path(__file__).resolve().parents[1]
def read(name):
    with (root/name).open() as f:
        return list(csv.DictReader(f))
def describe(xs):
    return f'n={len(xs)}, negative={sum(v<0 for v in xs)}, mean={st.mean(xs):.5f}, median={st.median(xs):.5f}'
cs = read('candidates.csv')
its = {(r['label'],int(r['iteration'])):r for r in read('iterations.csv')}
assert len(cs)==len({(r['label'],r['iteration'],r['agent']) for r in cs})==180 and len(its)==90
print('candidate counts',Counter((x['method'],x['status']) for x in cs))
print('file hash changed (may include metadata)',Counter((r['status'],r['lib_md5_before']!=r['lib_md5_after']) for r in cs))
for task in ('c1','c2','c4'):
    rows=[]; gaps=[]; flips=[]; residual=[]
    for (label,i),r in its.items():
        if f'/{task}/grse/' not in label: continue
        xs=[c for c in cs if c['label']==label and int(c['iteration'])==i and c['status']!='no_change']
        if not xs: continue
        b=float(r['gate_base_val']); prev=float(r['prev_val_avg_reward_68'])
        post=float(r['post_val_avg_reward_68'])
        assert all(float(x['base_val'])==b for x in xs)
        gaps.append(abs(b-prev))
        for x in xs:
            v=float(x['cand_val']); accept=x['status']=='accepted'
            assert accept==(v>=b-float(x['tolerance']))
            flips.append(accept!=(v>=prev-float(x['tolerance'])))
        cand=[float(x['cand_val']) for x in xs if x['status']=='accepted']
        if len(cand)==1: residual.append(post-cand[0])
        if len(cand)!=2: continue
        nxt=its.get((label,i+1),{}).get('gate_base_val','NA')
        alt=float(nxt) if nxt!='NA' else None
        rows.append(dict(label=label,iteration=i,I=post-sum(cand)+b,
            I_prior00=post-sum(cand)+prev,I_next11=alt-sum(cand)+b if alt is not None else None,
            joint_delta=post-b,vs_best=post-max(cand),vs_prev=post-prev))
    print(task,'base vs previous post abs gap',describe(gaps),'over .02',sum(x>.02 for x in gaps),
          'hypothetical switches with prior baseline',sum(flips),'/',len(flips))
    if residual: print('one accepted, post minus accepted score',describe(residual))
    for key in ['I','I_prior00','I_next11','joint_delta','vs_best','vs_prev']:
        print(key,describe([r[key] for r in rows if r[key]!=None]))
    print('joint below floor',sum(r['joint_delta']<-.02 for r in rows))
    if task=='c1':
        for run in '012':
            print('run',run,describe([r['I'] for r in rows if r['label'].endswith('/'+run)]))
        with (root/'analysis/multihop_sensitivity.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
            w.writeheader();w.writerows(rows)
bdir=root.parent/'skill_utility_vs_deletion_effect_20261222'
libs=json.loads((bdir/'manifest.json').read_text())['libraries']
for task in ['lc1','lc4']:
    timing={}
    for name,meta in libs.items():
        if meta['setting']!=task: continue
        f=bdir/'libraries'/name/'timing.jsonl'
        if not f.is_file(): continue
        for line in f.read_text().splitlines():
            r=json.loads(line)
            if r['phase'] in ('delete','grse_credit','mask_credit'):
                units={'delete':meta['rows']['deletion_eval'],'grse_credit':50,'mask_credit':250}
                timing.setdefault(r['phase'],[]).append(r['seconds']/units[r['phase']])
    for k,x in timing.items():
        print(task,k,'historical phase seconds / planned unit, n, min median max',len(x),*(round(y,3) for y in (min(x),st.median(x),max(x))))
