"""No optional dependencies are needed for replay from archived scores."""
import sys,tempfile
from pathlib import Path
from gate import ROOT, INPUT, require
from exercise import exercise

def verify(source,scores):
    for name in ['inspect.json','samples.csv']:
        require((ROOT/'recorded'/name).read_bytes()==(scores/name).read_bytes(),name)
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        exercise(source,scores,out)
        for name in ['changes.csv','decisions.csv','controls.csv']:
            require((ROOT/'recorded'/name).read_bytes()==(out/name).read_bytes(),name)
    print('O5 replay matches the archived samples, decisions, identity changes and controls.')


if __name__ == '__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else INPUT,
           Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'recorded')
