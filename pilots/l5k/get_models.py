"""Optional full rerun. Fetch the specified GGUF snapshots only, and verify their hashes."""
import extension, cases, subprocess, sys
from pathlib import Path
if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir(exist_ok=True,parents=True)
    for label,(repo,revision,name,sha) in extension.manifest().items():
        target=root/(label+'.gguf')
        if target.exists():
            if cases.sha(target)!=sha:raise ValueError('Existing file differs: '+str(target))
            print(label,'already verified',flush=True)
            continue
        partial=target.with_suffix('.part')
        if partial.exists():raise FileExistsError(partial)
        url='https://huggingface.co/'+repo+'/resolve/'+revision+'/'+name
        subprocess.run(['curl','-fL','--retry','3','--output',str(partial),url],check=True)
        if cases.sha(partial)!=sha:raise ValueError('Checksum mismatch: '+str(partial))
        partial.rename(target)
        print(label,'verified',flush=True)
