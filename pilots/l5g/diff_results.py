"""Compare deterministic results. Ignore only gzip headers/compression."""
import sys,gzip
from pathlib import Path
def check(a,b):
    assert {f.name for f in a.iterdir()}=={f.name for f in b.iterdir()},'different output lists'
    count=0
    for f in sorted(a.iterdir()):
        g=b/f.name
        if f.suffix=='.gz':
            with gzip.open(f,'rb') as x,gzip.open(g,'rb') as y:
                while True:
                    v=x.read(1024*1024);w=y.read(1024*1024)
                    assert v==w,f
                    if not v:break
        else:assert f.read_bytes()==g.read_bytes(),f
        count+=1
    print('MATCH:',count,'files. All CSVs byte-identical. All gzip payloads identical.')
if __name__=='__main__':check(*map(Path,sys.argv[1:]))
