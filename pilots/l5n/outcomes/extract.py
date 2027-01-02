"""Freeze a numeric history-only diagnostic from public workflow timestamps and conclusions."""
import argparse
import bisect
from collections import Counter,defaultdict
import csv
import hashlib
import json
from pathlib import Path

REVISION = '26d873c4774c19038b3bfe53acf5931bf5d5798f'
SHA = '187168b590003db8c3766cbae56131a6317c6a798491056960391299fb5cc59d'
LOCK = 'cb3103710a3d0300cd8066ffd388b265ac3b090bac98044364a9e1483ecd842e'
FIELDS = ['repo','created_s','prior_success','recent_fail','failure']

def export(path,out):
    import pyarrow.parquet as pq
    if hashlib.sha256(Path(__file__).with_name('PROTOCOL.md').read_bytes()).hexdigest()!=LOCK:
        raise ValueError('Protocol mismatch')
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SHA:
            raise ValueError('Source mismatch')
    src=pq.ParquetFile(path)
    for col in ['created_at','updated_at']:
        if str(src.schema_arrow.field(col).type)!='timestamp[ms]':
            raise ValueError('Unexpected time units')
    groups=defaultdict(list)
    all_status=Counter()
    all_conclusion=Counter()
    flow=Counter({k:0 for k in ('not_completed','missing_conclusion_if_completed',
                   'other_conclusion_if_completed','missing_repo_or_time',
                   'negative_elapsed','history_under_100','success_out_of_range',
                   'retained')})
    n=0
    for block in src.iter_batches(columns=['repository.full_name','created_at','updated_at',
                              'status','conclusion'],batch_size=8192):
        columns=(block.column('repository').field('full_name').to_pylist(),
              block.column('created_at').cast('int64').to_pylist(),
              block.column('updated_at').cast('int64').to_pylist(),
              block.column('status').to_pylist(),block.column('conclusion').to_pylist())
        for repo,t,u,s,y in zip(*columns,strict=True):
            idx=n
            n+=1
            all_status[s or '(missing)']+=1
            all_conclusion[y or '(missing)']+=1
            if s!='completed':
                flow['not_completed']+=1
            elif not y:
                flow['missing_conclusion_if_completed']+=1
            elif y not in ('success','failure'):
                flow['other_conclusion_if_completed']+=1
            elif not repo or t is None or u is None:
                flow['missing_repo_or_time']+=1
            elif u<t:
                flow['negative_elapsed']+=1
            else:
                groups[repo.casefold()].append((u,idx,t,int(y=='failure')))
    # Group numbers here are internal. The final codes are assigned in query order.
    rows=[]
    for g,records in enumerate(groups.values()):
        if len(records)<=100:
            flow['history_under_100']+=len(records)
            continue
        records.sort()
        cumulative=[0]
        for u,idx,t,y in records: cumulative.append(cumulative[-1]+y)
        for u,idx,t,y in sorted(records,key=lambda z:(z[2],z[1])):
            # Left insertion at (t,) excludes every update at the exact query time.
            pos=bisect.bisect_left(records,(t,))
            if pos<100:
                flow['history_under_100']+=1
                continue
            success=100-(cumulative[pos]-cumulative[pos-100])
            if not 90<=success<=99:
                flow['success_out_of_range']+=1
                continue
            recent=cumulative[pos]-cumulative[pos-9]
            rows.append((t,idx,g,success,recent,y))
            flow['retained']+=1
    if n!=src.metadata.num_rows or flow.total()!=n:
        raise ValueError('Unaccounted rows')
    rows.sort()
    codes={}
    out.mkdir(exist_ok=True,parents=True)
    with (out/'workflows.csv').open('x',newline='',encoding='ascii') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(FIELDS)
        for t,idx,g,success,recent,y in rows:
            w.writerow([codes.setdefault(g,len(codes)),t//1000,success,recent,y])
    doc=dict(source_rows=n,status=all_status,conclusion=all_conclusion,
         mutually_exclusive_counts=flow,retained_repositories=len(codes),
         retained_failures=sum(row[-1] for row in rows),
         retained_feature_pairs=len(set(row[3:5] for row in rows)))
    with (out/'selection.json').open('x',encoding='ascii') as f:
        print(json.dumps(doc,sort_keys=True,indent=2),file=f)
    print(json.dumps(doc,sort_keys=True,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('parquet',type=Path)
    p.add_argument('out',type=Path)
    arg=p.parse_args()
    export(arg.parquet,arg.out)
