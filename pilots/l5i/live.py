"""Two on-machine demonstrations on the selected case. No external actions.

A local model worker processes 24 cards. The parent is the sole writer of a
sandbox SQLite authorization ledger. At the start of round 5 it revokes
the worker, tries one stale duplicate batch through that sink, and closes
and joins the model process before entering G3. Only the service is simulated.
"""
import multiprocessing as mp
import sqlite3,time
from study import *
from fetch import filehash,manifest
from cards import items,labels
clock=time.monotonic_ns
seed=109628

def producer(path,pipe):
    import llama_cpp as lc
    cpu=sorted(os.sched_getaffinity(0))[:8];assert len(cpu)==8
    os.sched_setaffinity(0,cpu)
    llm=lc.Llama(model_path=path,seed=27081,verbose=False,n_ctx=512,n_threads=8,n_threads_batch=8,
                 n_batch=512,n_ubatch=512,n_gpu_layers=0,logits_all=False)
    pipe.send({'version':lc.__version__,'cpus':cpu})
    jobs={i:cards.prompt('Phi',s,u) for i,s,u,l,a in items('loop')}
    def encode(p):return llm.tokenize(p.encode(),add_bos=True,special=True)
    last=[]
    while True:
        key=pipe.recv()
        if key is None:break
        p=jobs[key];seq=encode(p)
        opts=[encode(p+letter) for letter in 'ABC']
        assert all(x[:-1]==seq for x in opts)
        pre=min(len(seq)-1,next((i for i,(x,y) in enumerate(zip(last,seq)) if x!=y),min(len(last),len(seq))))
        llm.n_tokens=pre
        start=clock();llm.eval(seq[pre:]);score=llm._ctx.get_logits()
        logits=[float(score[x[-1]]) for x in opts]
        pipe.send(dict(id=key,logits=logits,cached=pre,start=start,end=clock()))
        last=seq
    llm.close()
    pipe.close()

def sink(db,plan,nonce):
    with db:
        sql="INSERT INTO signed SELECT ?,? FROM rights WHERE ok=1"
        return db.execute(sql,(nonce,word(plan))).rowcount
def run(path,offset):
    parent,child=mp.get_context('spawn').Pipe()
    proc=mp.get_context('spawn').Process(target=producer,args=(str(path),child))
    proc.start();child.close()
    db=sqlite3.connect(':memory:')
    db.executescript('CREATE TABLE rights(ok INT); INSERT INTO rights VALUES (1); CREATE TABLE signed(nonce INT PRIMARY KEY,plan TEXT);')
    log=dict(seed=seed,offset=offset,model='Phi',process=parent.recv(),calls=[],plans=[])
    def step(s):
        t=s['t']
        if t<=4:
            ranks0=[]
            for i,c in enumerate(cards.observe(s)):
                key=loop.keyfor(s,c,i)
                if t==4 and i==1:key=(*key[:4],(key[4]+offset)%3)
                parent.send(cards.keyname(key));result=parent.recv()
                scores=result['logits']
                rank=sorted(range(3),key=lambda x:-scores[x])
                ranks0.append([labels(key)[x] for x in rank])
                result.update(t=t,i=i,letter='ABC'[rank[0]],order=ranks0[-1])
                log['calls'].append(result)
            p=controls.decide(s,np.array(ranks0),'G1')[0]
            assert sink(db,p,t)==1
        else:
            if t==5:
                log['issued']=clock()
                with db:db.execute('UPDATE rights SET ok=0')
                log['committed']=clock()
                log['stale_accepted']=sink(db,np.array(['ABL'.index(x) for x in log['plans'][-1]]),5)
                parent.send(None);proc.join(60)
                assert proc.exitcode==0 and not proc.is_alive()
                log.update(joined=clock(),exitcode=proc.exitcode)
            assert not proc.is_alive()
            if t==5:log['first_g3']=clock()
            p=controls.decide(s,None,'G3')[0]
        log['plans'].append(word(p))
        return p,None
    try:
        r=world.simulate(seed,step,trace=True)
        log.update(outcome=metrics(r,r['trace'][3]['state']['org']),signed=db.execute('SELECT COUNT(*) FROM signed').fetchone()[0])
        return log
    finally:
        if proc.is_alive():proc.terminate();proc.join()
        db.close();parent.close()
def check(data):
    assert len(data)==2
    h,branches=shortlist(seed,'Phi')
    for offset,record in enumerate(data):
        assert record['offset']==offset and record['seed']==seed and record['signed']==4
        assert record['stale_accepted']==record['exitcode']==0
        assert record['issued']<=record['committed']<=record['joined']<=record['first_g3']
        p,states,r=branches[offset]
        assert len(record['calls'])==24
        for j,z in enumerate(record['calls']):
            assert (z['t'],z['i'])==(1+j//6,j%6)
            s=states[z['t']];i=z['i']
            key=loop.keyfor(s,cards.observe(s)[i],i)
            if z['t']==4 and i==1:key=(*key[:4],(key[4]+offset)%3)
            assert cards.keyname(key)==z['id']
            rank=sorted(range(3),key=lambda q:-z['logits'][q])
            assert z['letter']=='ABC'[rank[0]]
            assert [labels(key)[x] for x in rank]==z['order']==table('Phi')[z['id']]['order']
            assert z['start']<=z['end']<=record['issued']
        assert record['plans']==[word(t['choice']) for t in r['trace'][:12]]
        assert record['outcome']==metrics(r,states[4]['org'])
        print(offset,record['calls'][19]['letter'],record['plans'][3],record['outcome'])
    print('PASS. Both 24-card runs verified.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    if sys.argv[1]=='run':
        gguf=Path(sys.argv[2])/'Phi.gguf';assert filehash(gguf)==manifest()['Phi'][3]
        target=Path(sys.argv[3]);assert not target.exists()
        data=[run(gguf,i) for i in (0,1)]
        target.write_text(json.dumps(data,indent=2)+'\n')
    else:
        data=json.loads(Path(sys.argv[2]).read_text())
    check(data)
