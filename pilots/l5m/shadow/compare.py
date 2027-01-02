import csv,sys,tempfile
from pathlib import Path
from watch import replay,HERE
def read(path):
 with path.open() as f:
  return [{k:v for k,v in row.items() if not k.endswith('_ns') and k!='mean'}|{'mean':round(float(row['mean']),11)} for row in csv.DictReader(f)]
if __name__=='__main__':
 if not __debug__:raise SystemExit('Enable assertions')
 with tempfile.TemporaryDirectory() as tmp:
  replay(sys.argv[1],tmp)
  assert read(Path(tmp)/'shadow.csv')==read(HERE/'recorded/shadow.csv')
  print('All 52 jobs match, timing excluded.')
