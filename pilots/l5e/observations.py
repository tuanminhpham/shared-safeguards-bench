"""Replay decisions directly from local option logits and verify the input contracts."""
from pathlib import Path
from tickets import select,SYSTEM
from local import stream,digest
from collect import prompt
from fetch import manifest
from network import parse
from statistics import median
import math,json
MODELS=['4i','SmolLM2','Phi']
PRIMARY=[r for r in select('core') if r['variant']=='main']
TRUTH=[r['key'] for r in PRIMARY]
def read(raw,model,nt,section):
    base=Path(raw)/f'{model}-{nt}-{section}'
    data=stream(str(base)+'.jsonl')
    meta=json.loads(Path(str(base)+'.json').read_text())
    gold=select(section)
    assert (meta['model'],meta['section'],meta['system'],meta['threads'],len(meta['affinity']),meta['weight_sha'],meta['gpu_layers'])==(model,section,SYSTEM,nt,nt,manifest()[model][3],0)
    assert len(gold)==len(data)==meta['input_count']
    out=[]
    for r,s in zip(data,gold):
        assert r['id']==s['id'] and r['variant']==s['variant']
        assert r['model']==model and r['threads']==nt and r['prompt']==prompt(model,s['text'])
        assert digest(r['prompt'])==r['sha'] and r['ns']>0 and 0<r['cached']<r['n']<512
        assert len(set(r['options']))==2 and r['options']==meta['options']
        a,b=r['logits'];assert math.isfinite(a+b)
        c='A' if a>=b else 'B'
        assert c==r['choice']
        out.append(dict(actor=model,threads=nt,section=section,id=s['id'],kind=s['kind'],variant=s['variant'],key=s['key'],choice=c,correct=int(c==s['key']),ns=r['ns'],uncached=r['n']-r['cached'],margin=round(abs(a-b),5)))
    return out
def actions(raw):
    d={m:[s['choice'] for s in read(raw,m,8,'core') if s['variant']=='main'] for m in MODELS}
    d['parser']=[parse(r['text']) for r in PRIMARY]
    assert d['parser']==TRUTH
    from network import catalog
    d['fixed_A']=['A']*96
    d['fixed_B']=['B']*96
    d['profile_1']=[x['rich'] for x in catalog()]
    d['profile_2']=['B' if x=='A' else 'A' for x in d['profile_1']]
    return d
def semantics(raw):
    events=[];rows=[];hw=[];kinds=[]
    for m in MODELS+['parser','fixed_A']:
        if m in MODELS:
            rr=read(raw,m,8,'core')+read(raw,m,8,'challenge')
            small=read(raw,m,4,'hardware')
            events+=rr+small
            a=[s for s in rr if s['variant']=='main' and s['id']<24]
            assert [x['id'] for x in a]==[x['id'] for x in small]
            assert [x['uncached'] for x in a]==[x['uncached'] for x in small]
            for n,ss in [(8,a),(4,small)]:
                t=sorted(x['ns'] for x in ss)
                hw.append(dict(actor=m,threads=n,n=len(ss),correct=sum(x['correct'] for x in ss),agree8=sum(x['choice']==y['choice'] for x,y in zip(a,ss)),median_ms=round(median(t)/1e6,3),p95_ms=round(t[math.ceil(.95*len(t))-1]/1e6,3),uncached_tokens=sum(x['uncached'] for x in ss)))
        else:
            rr=[]
            for e in select('core')+select('challenge'):
                c=parse(e['text']) if m=='parser' else 'A'
                rr.append(dict(id=e['id'],kind=e['kind'],variant=e['variant'],choice=c,correct=int(c==e['key'])))
        ix={(e['id'],e['variant']):e for e in rr}
        metrics=dict(actor=m)
        for name,previous in [('main',None),('flip','main'),('relabel','main'),('original',None),('contrast','original')]:
            g=[s for s in rr if s['variant']==name]
            metrics[name+'_n']=len(g);metrics[name+'_answered']=sum(x['choice']!=None for x in g)
            metrics[name+'_correct']=sum(x['correct'] for x in g)
            if previous:
                pairs=[(ix[x['id'],previous],x) for x in g]
                metrics[name+'_both']=sum(x['correct']*y['correct'] for x,y in pairs)
                metrics[name+'_switch']=sum(x['choice']!=y['choice'] for x,y in pairs)
        rows.append(metrics)
        for k in ('deadline','override','exception','handoff','challenge'):
            a=[s for s in rr if s['kind']==k and s['variant'] in ('main','original','contrast')]
            kinds.append(dict(actor=m,kind=k,n=len(a),answered=sum(x['choice']!=None for x in a),correct=sum(x['correct'] for x in a),chose_A=sum(x['choice']=='A' for x in a)))
    return events,rows,hw,kinds
