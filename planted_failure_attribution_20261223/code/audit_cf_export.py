"""Offline dev-only audit. Never reads the held-out split."""
from pathlib import Path
import csv,json,re,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'tools'))
from read_outputs import read_jsonl,load_trajectories
dev=root/'outputs_v3_dev_counterfactual_pairs/dev'
pairs=json.loads((dev/'pairs.json').read_text())
review=dev/'review'
key=json.loads((review/'review_key_DO_NOT_SHOW_REVIEWERS.json').read_text())
def read(f):
    with (review/f).open(encoding='utf-8-sig') as inp:
        return {int(r[0]):r[1:9] for r in list(csv.reader(inp))[1:]}
a,b=read('review_sheet.csv'),read('review_sheet_1.csv')
assert all(a[i][:5]==b[i][:5] for i in a)
print('agreement', [sum(a[i][j]==b[i][j] for i in a) for j in [5,6,7]])
def mask(t):
    t=json.loads(json.dumps(t))
    s,h=t['transitions']
    s['output']=s['action']='HIDDEN'
    h['input'],n=re.subn(r'(Agent 1 said:\n).*?(\n\nUsing ONLY)',r'\1HIDDEN\2',h['input'],flags=re.S)
    assert n==1
    return t
def groups(side):
    return {(r['question_id'],int(r['sample'])):r['trajectory'] for r in load_trajectories(dev/f'groups/{side}.jsonl.gz')}
u,d=groups('U'),groups('D')
assert u.keys()==d.keys() and len(u)==sum(p['G'] for p in pairs)
assert all(mask(u[k])==mask(d[k]) for k in u)
def diag(name):
    return {(r['question_id'],r['condition']):{x['agent'] for x in r['failure_analysis']} for r in read_jsonl(dev/f'critics/{name}.jsonl.gz')}
full,hidden=diag('grse'),diag('grse_masked')
rows=[]
for p in pairs:
    q=p['question_id']
    rec=dict(q=q,G=p['G'],greedy='greedy' in p['references'],faults=0,empty_U=0,empty_D=0)
    for j,(kind,i) in enumerate(p['slots']):
        k=q,j
        if kind=='ref':
            assert u[k]==d[k]
            continue
        rec['faults']+=1
        rec['greedy'] |= p['faults'][i]['source']=='greedy'
        for side,g in [('U',u),('D',d)]:
            rec['empty_'+side]+=g[k]['transitions'][0]['output']=='NO_EVIDENCE'
        assert u[k]['reward']==d[k]['reward']<.5
        assert u[k]['metadata']['final_answer']==d[k]['metadata']['final_answer']
    for name,method in [('full',full),('masked',hidden)]:
        rec[name]=int(method[q,'U']=={'agent_1'} and method[q,'D']=={'agent_2'})
    rec['empty_rule']=int(rec['empty_U']>0 and not rec['empty_D'])
    items=[t for t in key if t['question_id']==q]
    rec['reviewed_first']=int(len(items)==2)
    rec['consensus_first']=int(bool(items) and all(s[t['item']][7].strip().replace(' ','_')==p['truth'][t['side']] for t in items for s in [a,b]))
    rows.append(rec)
print({k:sum(r[k] for r in rows) for k in rows[0] if k!='q'})
for flag in ['empty_rule','consensus_first','G']:
    for level in sorted(set(r[flag] for r in rows)):
        subset=[r for r in rows if r[flag]==level]
        print(flag,level,len(subset),sum(r['full'] for r in subset))
print('discordant full only / empty only',sum(r['full']>r['empty_rule'] for r in rows),sum(r['full']<r['empty_rule'] for r in rows))
for side,g in [('U',u),('D',d)]:
    faults=[r for r in g.values() if r['reward']<.5]
    print(side,'gold ID visible',sum(any('['+e+']' in r['transitions'][0]['output'] for e in r['task']['evidence']) for r in faults),len(faults))
