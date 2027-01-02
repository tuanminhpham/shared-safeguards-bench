"""Score two fully completed 928-item sets, compare the second to the first manifest."""
from replay_inspect import ROOT, CONFIGS, Task, Sample, replay, agreement, inspect_eval, TemporaryDirectory, version
import csv, io, sys
sys.path.insert(0, str(ROOT))
from operations import masks, load, DATASETS, np, SEED
from gate import check

def main():
    if not __debug__ or version("inspect-ai") != "0.3.299":
        raise RuntimeError("Use inspect-ai 0.3.299 with assertions enabled")
    ds=load()
    mask=masks(ds,np.random.default_rng(SEED+1))
    catalog=[]
    for split,d in zip(DATASETS,ds):
        for i,ref in enumerate(d['winner']):
            votes=[''.join(s[i] for s in d['predictions'][m][p]) for m,p in CONFIGS]
            catalog.append(Sample(id=f'{split}:{i}',input=str(len(catalog)),target=ref,metadata=dict(votes=votes)))
    policies={f'judge_{i}':agreement(i,False) for i in range(len(CONFIGS))}
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('model protocol set assigned completed scored unscored mean_pct display_ge_75 missing unexpected audit'.split())
    for label,key in [('original','reserve'),('replacement','drop'),('random','placebo')]:
        chosen=[r for r,b in zip(catalog,mask[key][0],strict=True) if not b]
        if key=='reserve':
            frozen='id,must_pass\n'+''.join(f'{r.id},0\n' for r in chosen)
        task=Task(name='coverage_'+key,dataset=chosen,solver=replay(),scorer=policies)
        with TemporaryDirectory() as tmp:
            log,=inspect_eval(task, model='mockllm/model',display='none',log_dir=tmp,log_format='json',
                              log_samples=False,debug_errors=True,max_samples=16,fail_on_error=True)
        assert log.status=='success' and not log.stats.model_usage
        assert log.results.completed_samples==log.results.total_samples==len(chosen)==928
        scores={s.name:s for s in log.results.scores}
        for i,k in enumerate(policies):
            s=scores[k];actual=s.metrics['mean'].value
            assert s.scored_samples==928 and s.unscored_samples==0
            assert actual==sum(r.metadata['votes'][i].count(r.target) for r in chosen)/(2*len(chosen))
            ledger='id,reference,original,swapped\n'+''.join(','.join([r.id,r.target,*r.metadata['votes'][i]])+'\n' for r in chosen)
            status=check(io.StringIO(frozen),io.StringIO(ledger),'75')
            assert len(status['missing'])==len(status['unexpected'])==(0 if key=='reserve' else 102)
            assert status['decision']==(('PASS' if actual>=.75 else 'FAIL') if key=='reserve' else 'INVALID')
            out.writerow([*CONFIGS[i],label,len(chosen),log.results.completed_samples,s.scored_samples,
                         s.unscored_samples,f'{100*actual:.8f}',int(actual>=.75),len(status['missing']),
                         len(status['unexpected']),status['decision']])
if __name__=='__main__':main()
