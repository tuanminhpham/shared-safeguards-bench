"""Convert pinned public ReIFE tables to a text-free numerical extract."""
from pathlib import Path
import subprocess,sys,json,hashlib,gzip,io
ROOT=Path(__file__).resolve().parent
DATASETS=('llmbar_natural','llmbar_adversarial','mtbench','instrusum')
PANEL=('llama-3.1-405b','mixtral-8x7b','yi-1.5-34b')
TARGET='qwen-2.5-72b'
REV='8ea5629618d2e2d1203ee6b0fb5050092f435137'
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def obtain(src):
    src.mkdir(exist_ok=True,parents=True)
    for line in (ROOT/'source.sha256').read_text().splitlines():
        expected,name=line.split()
        p=src/name
        if not p.exists():
            url='https://huggingface.co/datasets/yale-nlp/ReIFE/resolve/'+REV+'/'+name
            subprocess.run(['curl','-fL','--retry','3','-o',str(p),url],check=True)
        if digest(p)!=expected:raise ValueError(name)
def pack(src,out):
    obtain(src)
    payload={}
    seen=set()
    for name,n,groups in zip(DATASETS,[100,319,200,411],[100,318,75,84]):
        rows=json.loads((src/('src_'+name+'.json')).read_text())
        assert len(rows)==n
        mapping={}
        ids=[mapping.setdefault(x['instruction'],len(mapping)) for x in rows]
        assert len(mapping)==groups and not seen.intersection(mapping)
        seen.update(mapping)
        labels=''.join(str(x['winner']) for x in rows)
        predictions={}
        for item in map(json.loads,(src/(name+'.jsonl')).read_text().splitlines()):
            model=item['base_LLM']; protocol=item['evaluation_protocol']
            orders=[''.join(map(str,item[k])) for k in ['predictions','swap_predictions']]
            assert all(len(v)==n and set(v)<=set('12') for v in orders)
            block=predictions.setdefault(model,{})
            assert protocol not in block
            block[protocol]=orders
        assert len(predictions)==25 and all(len(row)==18 for row in predictions.values())
        payload[name]=dict(groups=ids,winner=labels,predictions=predictions)
    encoded=json.dumps(payload,sort_keys=True,separators=(',',':')).encode()
    with gzip.GzipFile(filename='',mode='wb',fileobj=out.open('xb'),mtime=0) as f:f.write(encoded)
    print('Packed',len(seen),'unique instructions and',sum(len(r['winner']) for r in payload.values()),'pairs')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    pack(Path(sys.argv[1]),Path(sys.argv[2]))
