"""Offline P0-B audit. Run python analyze.py with numpy and pandas installed."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys, json, hashlib
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np
import pandas as pd
OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
sys.path.insert(0,str(ROOT.parent/'tools'))
from read_outputs import read_jsonl
B=10000
rng=np.random.default_rng(20261224)
methods=['grse','matched','greedy','train']
manifest=json.loads((ROOT/'manifest.json').read_text())
for name,digest in manifest['file_md5'].items():
    assert hashlib.md5((ROOT/name).read_bytes()).hexdigest()==digest,name
audit=Counter(files=len(manifest['file_md5']))
snapshots={}; skills=[]; clusters=[]; lib_checks=[]
def interval(x):
    return np.percentile(x,[2.5,97.5],axis=0)
def check_votes(credits,mode,q,sample):
    seen=set()
    for c in credits:
        key=(c['agent'],c['skill_id'])
        if key not in saved:
            checks[mode+'_unknown']+=1
            continue
        if key in seen: checks[mode+'_duplicate']+=1
        seen.add(key)
        v=float(c['utility_delta'])
        assert np.isfinite(v)
        votes[mode,key][q][sample].append(v)

for name,meta in sorted(manifest['libraries'].items()):
    root=ROOT/'libraries'/name
    domain,source,run,it=name.split('__')
    info=dict(library=name,domain=domain,source=source,run=run,iteration=it)
    saved={(f.parent.name,s['skill_id']):s['utility'] for f in root.glob('skill_library/*/skill_library.json')
           for s in json.loads(f.read_text())['skills']}
    assert len(saved)==meta['n_skills']
    keys=sorted(saved)
    checks=Counter()
    for k,v in meta['quarantined_failed_calls'].items(): checks['quarantined_'+k]=v
    def read(k):
        rows=read_jsonl(root/(k+'.jsonl.gz'))
        assert len(rows)==meta['rows'][k]
        checks[k]=len(rows)
        return rows
    votes=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    samples=['s0','s1','s2','s3','greedy']
    roll=read('diagnosis_rollouts')
    rew={(r['question_id'],r['sample']):r['trajectory']['reward'] for r in roll}
    qs=set(q for q,s in rew)
    assert len(roll)==len(rew)==250 and len(qs)==50
    g=read('grse_critic_credits')
    assert len(g)==50 and {r['question_id'] for r in g}==qs
    for r in g:
        q=r['question_id']
        assert np.allclose(r['rewards'],[rew[q,s] for s in samples[:4]])
        status=r['audit']['status']
        checks['audit_'+status]+=1
        if status!='invalid': check_votes(r['credit']['credit']['skill_credits'],'grse',q,'group')
    m=read('maskills_critic_credits')
    assert len(m)==250 and {(r['question_id'],r['sample']) for r in m}==set(rew)
    for r in m:
        q,s=r['question_id'],r['sample']
        mode='greedy' if s=='greedy' else 'matched'
        assert abs(r['reward']-rew[q,s])<1e-3
        raw=str(r['raw_response'])
        if not r['skill_credits']:
            checks[mode+'_empty']+=1
            if len(raw)<300 and any(x in raw.lower() for x in ['timed out','connection error','error code']):
                raise ValueError(raw)
        check_votes(r['skill_credits'],mode,q,s)
    ev=read('deletion_eval')
    rewards={(r['condition'],r['question_id'],int(r['repeat'])):r['reward'] for r in ev}
    ids=sorted({r['question_id'] for r in ev})
    assert len(ids)==100 and len(ev)==len(rewards)==400+200*len(keys)
    assert qs.isdisjoint(ids)
    def means(k,n):
        return np.array([[rewards[k,q,i] for i in range(n)] for q in ids]).mean(1)
    full=means('full',4)
    diff=np.array([full-means('__'.join(k),2) for k in keys]).T
    delta=diff.mean(0)
    snapshots[name]=(ids,diff)
    assert np.isfinite(diff).all()
    weights=rng.multinomial(100,np.ones(100)/100,size=B)
    lo,hi=interval(weights@diff/100)
    if domain.startswith('locomo'):
        conv=np.array([q.split('__')[0] for q in ids])
        groups=sorted(set(conv))
        counts=np.stack([conv==c for c in groups]).astype(float)
        cw=rng.multinomial(len(groups),np.ones(len(groups))/len(groups),size=B)@counts
        cl,ch=interval((cw@diff)/cw.sum(1,keepdims=True))
        for c in groups:
            for j,k in enumerate(keys):
                clusters.append(dict(library=name,agent=k[0],skill=k[1],conversation=c,
                  n=int(sum(conv==c)),delta=diff[conv==c,j].mean(),leave_out=diff[conv!=c,j].mean()))
    else: cl=ch=np.full(len(keys),np.nan)
    for j,k in enumerate(keys):
        row=dict(**info,agent=k[0],skill=k[1],full=full.mean(),delta=delta[j],
            low=lo[j],high=hi[j],conv_low=cl[j],conv_high=ch[j],train=saved[k])
        for mode in methods[:3]:
            by_q=votes[mode,k]
            u=[np.mean([np.mean(v) for v in sr.values()]) for sr in by_q.values()]
            row[mode]=np.mean(u) if u else np.nan
            row[mode+'_nq']=len(u)
        skills.append(row)
    audit.update(checks)
    lib_checks.append(dict(**info,**checks))
df=pd.DataFrame(skills)
df['clear']=(df.low>0)|(df.high<0)
df['conv_clear']=(df.conv_low>0)|(df.conv_high<0)
def save(d,file):
    pd.DataFrame(d).to_csv(OUT/(file+'.csv'),index=False,float_format='%.10g')
save(df,'skills');save(clusters,'conversations')
save(pd.DataFrame(lib_checks).fillna(0),'audit')
print(audit)
print(df.shape,df.groupby('domain')[['delta','clear','conv_clear']].mean())
print(df[methods].count())

# Macro means by snapshot. Paired comparisons use identical skill candidates.
rows=[]
for lib,x in df.groupby('library'):
    info=x[['library','domain','source','run','iteration']].iloc[0].to_dict()
    for scope in ['available','common']:
        for method in methods:
            y=x.dropna(subset=[method] if scope=='available' else methods[:2])
            u=y[method]; d=y.delta
            if not len(y): continue
            choose=u==u.min()
            gain=-d[choose].mean()
            valid=len(y)>=3 and u.nunique()>1 and d.nunique()>1
            sign=np.sign(u)==np.sign(d)
            rows.append(dict(**info,scope=scope,method=method,n=len(y),total=len(x),
                rho=u.rank().corr(d.rank()) if valid else np.nan,
                signs=sign.sum(),clear=y.clear.sum(),clear_signs=sign[y.clear].sum(),
                negatives=(u<0).sum(),harmful=(d<0).sum(),hits=((d<0)&(u<0)).sum(),
                min_u=u.min(),tie_size=choose.sum(),gain=gain,random=-d.mean(),
                gain_over_random=gain+d.mean(),abstain_gain=gain if u.min()<0 else 0))
t=pd.DataFrame(rows);save(t,'libraries')
summaries=[]
for field in ['all','domain','source','iteration']:
    for (value,scope,method),z in t.assign(all='all').groupby([field,'scope','method']):
        sums=z.sum(numeric_only=True)
        summaries.append(dict(slice=value,scope=scope,method=method,libraries=len(z),
            scored=sums.n,total=sums.total,rho_libs=z.rho.count(),rho=z.rho.mean(),
            sign_hits=sums.signs,sign=sums.signs/sums.n,clear=sums.clear,clear_hits=sums.clear_signs,
            clear_sign=sums.clear_signs/sums.clear if sums.clear else np.nan,
            predicted_negative=sums.negatives,actual_negative=sums.harmful,negative_hits=sums.hits,
            gain=z.gain.mean(),random=z.random.mean(),lift=z.gain_over_random.mean(),
            negative_libs=(z.min_u<0).sum(),abstain_gain=z.abstain_gain.mean()))
summary=pd.DataFrame(summaries)
save(summary,'summary')
print(summary.query("slice=='all'").round(4).to_string(index=False))
# Descriptive resampling of training runs within each task x library source.
# Hold question sets fixed. Keep both checkpoints from a training run together.
comparisons=[]
for metric in ['rho','gain','abstain_gain','signs']:
    z=t[t.scope=='common'].pivot(index=['domain','source','run','iteration'],columns='method',values=metric)
    v=(z.grse-z.matched).dropna()
    num=np.zeros(B);den=np.zeros(B)
    for _,g in v.groupby(level=[0,1]):
        block=g.groupby(level='run').agg(['sum','count']).reindex(['run1','run2','run3'],fill_value=0)
        w=rng.multinomial(3,[1/3]*3,size=B)
        num+=w@block['sum'].to_numpy()
        den+=w@block['count'].to_numpy()
    low,high=interval(num/den)
    comparisons.append(dict(metric=metric,n=len(v),grse=z.grse[v.index].mean(),matched=z.matched[v.index].mean(),
        diff=v.mean(),low=low,high=high,wins=(v>1e-10).sum(),ties=(abs(v)<=1e-10).sum(),losses=(v< -1e-10).sum()))
save(comparisons,'contrasts')
print(pd.DataFrame(comparisons).round(5).to_string(index=False))

# Re-use the same evaluation-question weights across libraries within a task.
# The diagnostic sets and utility estimates are held fixed.
from scipy.stats import rankdata
def unitrank(v):
    r=rankdata(v,axis=-1)
    r=r-r.mean(-1,keepdims=True)
    norm=np.linalg.norm(r,axis=-1,keepdims=True)
    return np.divide(r,norm,out=np.full_like(r,np.nan),where=norm>0)
joint=[]
for sampling in ['questions','conversations']:
    cache={}; rw={}; totals=defaultdict(lambda:np.zeros(B)); denom=defaultdict(lambda:np.zeros(B))
    for lib,x in df.groupby('library'):
        ids,diff=snapshots[lib]
        domain,source,run,it=lib.split('__')
        if domain not in cache:
            if sampling=='conversations' and domain.startswith('locomo'):
                cov=np.array([q.split('__')[0] for q in ids])
                names=sorted(set(cov))
                w=rng.multinomial(len(names),np.ones(len(names))/len(names),size=B)@np.stack([cov==c for c in names]).astype(float)
            else:
                w=rng.multinomial(len(ids),np.ones(len(ids))/len(ids),size=B)
            cache[domain]=(ids,w/w.sum(1,keepdims=True))
        assert ids==cache[domain][0]
        if (domain,source) not in rw:
            rw[domain,source]=rng.multinomial(3,[1/3]*3,size=B)
        wt=rw[domain,source][:,int(run[-1])-1]
        keep=x[['grse','matched']].notna().all(axis=1).values
        z=x.loc[keep]
        draws=cache[domain][1]@diff[:,keep]
        def add(key,v):
            totals[key]+=wt*np.nan_to_num(v)
            denom[key]+=wt*np.isfinite(v)
        for name in ['grse','matched']:
            u=z[name].to_numpy()
            gain=-draws[:,u==min(u)].mean(1)
            add('gain_'+name,gain)
            add('lift_'+name,gain+draws.mean(1))
        if len(z)>=3 and min(z.grse.nunique(),z.matched.nunique(),z.delta.nunique())>1:
            add('rho_diff',unitrank(draws)@(unitrank(z.grse)-unitrank(z.matched)))
    vals={k:totals[k]/denom[k] for k in totals}
    vals['gain_diff']=vals['gain_grse']-vals['gain_matched']
    for metric,v in vals.items():
        l,h=interval(v)
        joint.append(dict(resampling=sampling,metric=metric,low=l,median=np.median(v),high=h))
save(joint,'joint_sensitivity')
print(pd.DataFrame(joint).round(5).to_string(index=False))
