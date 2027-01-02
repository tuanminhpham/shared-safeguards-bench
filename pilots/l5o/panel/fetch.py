"""Fetch exactly six GGUF files from pinned revisions and verify every digest."""
from cases import ROOT,digest
import csv,subprocess,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
for model,repo,rev,filename,expected in csv.reader((ROOT/'MODELS.tsv').read_text().splitlines(),delimiter='\t'):
 dest=out/(model+'.gguf')
 if not dest.exists():
  tmp=out/(model+'.part')
  subprocess.run(['curl','-fL','--retry','3','-o',str(tmp),f'https://huggingface.co/{repo}/resolve/{rev}/{filename}'],check=True)
  if digest(tmp)!=expected:raise RuntimeError(model)
  tmp.rename(dest)
 if digest(dest)!=expected:raise RuntimeError(model)
 print('Verified',model)
