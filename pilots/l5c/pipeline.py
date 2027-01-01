"""Reproduce timing using fixed captured actions or newly collected actions in a new root."""
from trial import run,stream,dump,Path,sys
from extra import raw
def execute(models,d,actor,steps):
    d=Path(d);actor_path=d/actor/'trial.jsonl'
    count=sum(x['action']=='publish' for x in stream(actor_path))
    n=min(40,count//4)
    assert n>0
    manifest=d/'panels.json';plan=[] if not manifest.exists() else __import__('json').loads(manifest.read_text())
    for step in steps:
        if step=='screen':
            raw(models,d/'large');continue
        extra=step=='ablation'
        dev='large' if step=='strong' else 'low'
        groups=n if step=='main' else min(4,n)
        assert step in ('main','ablation','strong')
        print('panel',step,actor,groups,dev,flush=True)
        run(models,d/dev,actor_path,d/(step+'.jsonl'),groups,extra)
        triple=[step,actor,dev]
        if triple not in plan:plan.append(triple)
        dump(manifest,plan)
if __name__=='__main__':execute(*sys.argv[1:4],sys.argv[4:])
