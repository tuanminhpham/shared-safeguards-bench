"""Fetch public GGUF files. Verify content before use, including existing weights."""
import csv, argparse, subprocess
from local import filehash, Path
def manifest():
    with Path(__file__).with_name('MODELS.tsv').open() as f:
        return {n:(org,rev,file,sha) for n,org,rev,file,sha in csv.reader(f,delimiter='\t')}
def get(d,n,verify_only=False):
    org,rev,file,sha=manifest()[n];dest=d/(n+'.gguf')
    if not dest.exists() and not verify_only:
        d.mkdir(exist_ok=True,parents=True)
        part=dest.with_suffix('.gguf.part')
        for version in (rev,'main'):
            r=subprocess.run(['curl','-fsSL','--retry','2','--max-time','3600','-o',str(part),f'https://huggingface.co/{org}/resolve/{version}/{file}'])
            if r.returncode==0 and filehash(part)==sha:
                part.rename(dest);break
    if not dest.exists() or filehash(dest)!=sha:raise ValueError('Missing file or SHA-256 mismatch: '+str(dest))
    print('OK',dest,sha,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('name',nargs='*')
    p.add_argument('--verify-only',action='store_true')
    a=p.parse_args()
    for n in a.name or manifest():get(a.root,n,a.verify_only)
