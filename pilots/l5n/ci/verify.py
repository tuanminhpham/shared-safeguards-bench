"""Verify an archived native score receipt using only Python and GNU Make."""
import sys
import tempfile
from pathlib import Path
from exercise import exercise
from gate import ROOT, require


def verify(source, scores):
    archived=ROOT/'recorded'
    require(scores.read_bytes()==(archived/'inspect.json').read_bytes(),'native_artifact')
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        exercise(source,scores,out)
        for n in ('controls.json','decisions.json'):
            require((out/n).read_bytes()==(archived/n).read_bytes(),'archive_'+n)
    print('L5N CI exact replay passed for four comparisons and 15 controls.')


if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'output'/'ci.csv'
    scores=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'recorded'/'inspect.json'
    verify(source,scores)
