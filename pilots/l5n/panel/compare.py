"""Model drift at fixed presentation keys. Does not replace the reference."""
import json,csv,sys
from pathlib import Path
from cases import FAMILIES,ROOT
a=ROOT/'records';b=Path(sys.argv[1])
def rows(d,m):
 return [json.loads(s) for s in (d/(m+'.jsonl')).read_text().splitlines()]
for m in FAMILIES:
 one,two=rows(a,m),rows(b,m)
 assert len(one)==len(two)==440
 for x,y in zip(one,two,strict=True):
  assert all(x[k]==y[k] for k in ('form','order','a','z','sha256','tokens'))
 changes=sum(x['review']!=y['review'] for x,y in zip(one,two))
 margin=max(abs(x['logits'][i]-y['logits'][i]) for x,y in zip(one,two) for i in range(2))
 print(m,changes,'/ 440 different votes, max abs logit delta',margin)
