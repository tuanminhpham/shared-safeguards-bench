"""Real local next-token inference on the GGUF files named by the run."""
from pathlib import Path
import time,hashlib,json,os,sys,math
from importlib.metadata import version

def dump(p,d):
    Path(p).write_text(json.dumps(d,indent=2,sort_keys=True,allow_nan=False)+'\n')
def stream(p):
    return [json.loads(s) for s in Path(p).read_text().splitlines()]
def append(f,d):
    f.write(json.dumps(d,separators=(',',':'),allow_nan=False)+'\n')
    f.flush()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def filehash(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
