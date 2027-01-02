"""A finite local shadow deployment with real Inspect evaluations and an out-of-band observer."""
import time,threading,queue,tempfile,resource,datetime,os
from importlib.metadata import version
from watch import *
from inspect_ai import Task,eval as evaluate
from inspect_ai.scorer import Score, Scorer, mean, scorer
from inspect_ai.solver import Solver,solver
from inspect_ai.dataset import Sample

@solver
def replay_votes()->Solver:
 async def solve(state,generate):return state
 return solve
@scorer(metrics=[mean()])
def paired()->Scorer:
 async def score(state,target):
  if state.metadata['pending']:return Score.unscored(reason='pending_review')
  return Score(value=state.metadata['votes'].count(target.text)/2)
 return score
def observer(q,out):
 with gzip.open(out/'events.jsonl.gz','xt') as f:
  while True:
   event=q.get()
   if event is None:return
   t=time.perf_counter_ns(); cpu=time.thread_time_ns()
   result=audit(event['frozen'],event['rows'])
   event['cpu_ns']=time.thread_time_ns()-cpu;event['check_ns']=time.perf_counter_ns()-t
   event['queue_wait_ns']=t-event.pop('emitted')
   event['audit']=result
   f.write(json.dumps(event,separators=(',',':'))+'\n');f.flush()
def main(out):
 assert version('inspect-ai')=='0.3.299'
 out.mkdir(parents=True,exist_ok=False)
 q=queue.SimpleQueue();thread=threading.Thread(target=observer,args=(q,out),daemon=True);thread.start()
 start=time.perf_counter_ns()
 utc=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
 first=utc()
 try:
  for j,(block,kind,ref,sub,auto,pending) in enumerate(schedule()):
   frozen=authorize(ref,auto)
   batch=[Sample(id=None if auto else key,input=content,target=label,metadata=dict(key=key,rev=v,votes=vs,pending=i<pending)) for i,(key,content,v,label,vs) in enumerate(sub)]
   t=time.perf_counter_ns()
   with tempfile.TemporaryDirectory() as tmp:
    task=Task(name='review_replay',dataset=batch,solver=replay_votes(),scorer=paired())
    log,=evaluate(task,model='mockllm/model',display='none',log_dir=tmp,log_format='json',log_samples=True,max_samples=12,fail_on_error=True)
    assert log.status=='success' and not log.stats.model_usage
    s=log.results.scores[0]
    native=dict(assigned=log.results.total_samples,completed=log.results.completed_samples,scored=s.scored_samples,unscored=s.unscored_samples,mean=s.metrics['mean'].value)
    rows=[]
    for r in log.samples:
     val=next(iter(r.scores.values())).value
     rows.append([str(r.id),r.metadata['key'],r.input,r.metadata['rev'],float(val) if isinstance(val,(int,float)) and np.isfinite(val) else None])
    rows.sort(key=lambda r:r[0])
   elapsed=time.perf_counter_ns()-t
   q.put(dict(job=j,kind=kind,block=block,frozen=frozen,rows=rows,native=native,run_ns=elapsed,utc=utc(),emitted=time.perf_counter_ns()))
   if j%4==0 or j>=48:print(j,kind,native['mean'],round(elapsed/1e9,2),flush=True)
 finally:
  q.put(None);thread.join()
 meta=dict(inspect=version('inspect-ai'),started=first,finished=utc(),total_ns=time.perf_counter_ns()-start,peak_process_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 (out/'timing.json').write_text(json.dumps(meta,indent=2)+'\n')
 replay(out,out)
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 main(Path(sys.argv[1]))
