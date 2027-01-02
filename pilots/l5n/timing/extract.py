"""Extract only binned task-creation times from a pinned public dataset."""
import argparse
import collections
import csv
import datetime
import hashlib
from pathlib import Path

REVISION = '26d873c4774c19038b3bfe53acf5931bf5d5798f'
SHA = 'd6754ac41823f9321bbff73ffa06fdd1c395e3c7b082715d2f5ba6792dec85e5'
SOURCES = ('arrivals','development','holdout1','holdout2')
T1 = 1767225600   # 2026-01-01T00:00:00Z
T2 = 1777593600   # 2026-05-01T00:00:00Z

def group(key):
    # The project owner is used only to partition against source overlap.
    # No owner name, repository name or individual hash leaves this function.
    owner, sep, _ = key.partition('/')
    if not (owner and sep):
        raise ValueError('Unexpected repository schema')
    return int.from_bytes(hashlib.sha256(owner.casefold().encode()).digest(), 'big') % 3

def extract(path, out):
    import pyarrow.parquet as pq
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=SHA:
            raise ValueError('The parquet file is not the pinned source')
    bins={k: collections.Counter() for k in SOURCES}
    dataset=pq.ParquetFile(path)
    if str(dataset.schema_arrow.field('created_at').type)!='timestamp[ms]':
        raise ValueError('Unexpected time units')
    for z in dataset.iter_batches(columns=['created_at','repository.full_name'],batch_size=8192):
        times=z.column('created_at').cast('int64').to_pylist()
        projects=z.column('repository').field('full_name').to_pylist()
        for ms,key in zip(times,projects,strict=True):
            t=ms//1000
            bins['arrivals'][t]+=1
            phase=0 if t<T1 else 1 if t<T2 else 2
            if group(key)==phase:
                bins[SOURCES[1+phase]][t]+=1
    if bins['arrivals'].total()!=363624:
        raise ValueError('Unexpected task count')
    out.mkdir(parents=True,exist_ok=True)
    for name,c in bins.items():
        path=out/(name+'.csv')
        if path.exists():
            raise FileExistsError('Use a fresh output directory')
        with path.open('x',encoding='ascii',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(('created_s','count'))
            w.writerows(sorted(c.items()))
        print(name, c.total(),len(c),len({t//86400 for t in c}), max(c.values()),
            datetime.datetime.fromtimestamp(min(c),datetime.timezone.utc).isoformat(),
            datetime.datetime.fromtimestamp(max(c),datetime.timezone.utc).isoformat())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('parquet',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    extract(args.parquet,args.out)
