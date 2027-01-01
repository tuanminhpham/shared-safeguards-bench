"""Prepare the recorded tables, paired trace data and reproducibility archive for Pages.
Run with CPython 3.12 on Linux from a clean checkout. No network required.
"""
from pathlib import Path
import csv, json, zipfile, hashlib, shutil, re
base = Path(__file__).resolve().parent
pilot = base / 'l5c'
dest = base.parent/'docs'/'l5c'
public = dest/'results'
public.mkdir(exist_ok=True, parents=True)
paths = []
for line in (pilot/'SHA256SUMS').read_text().splitlines():
    checksum, name = line.split('  ', 1)
    src = pilot/name
    assert src.resolve().is_relative_to(pilot.resolve())
    assert hashlib.sha256(src.read_bytes()).hexdigest() == checksum, name
    paths.append(src)
    if src.parent == pilot/'summaries':
        shutil.copyfile(src,public/src.name)
archive = dest/'L5C_CPU_Reproducible.zip'
with zipfile.ZipFile(archive,'w') as z:
    for src in sorted(paths+[pilot/'SHA256SUMS']):
        entry = zipfile.ZipInfo('L5C_CPU/'+str(src.relative_to(pilot)),(2027,1,1,0,0,0))
        entry.external_attr = 0o100644 << 16
        z.writestr(entry,src.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
sha = hashlib.sha256(archive.read_bytes()).hexdigest()
print(archive.name, sha, archive.stat().st_size)
index = dest/'index.html'
if index.exists():
    text=index.read_text()
    text=re.sub(r'[a-f0-9]{64}(?=  L5C_CPU_Reproducible.zip|</code></p>\s*<h3>Check the published numbers)',sha,text)
    text=re.sub(r'(?<=zip</a> \()[0-9,]+(?= bytes\))',f'{archive.stat().st_size:,}',text)
    index.write_text(text)
actor={r['key']:r for r in map(json.loads,(pilot/'reference/actor4/trial.jsonl').read_text().splitlines())}
rows={}
with (public/'main_all_events.csv').open(newline='') as fp:
    for row in csv.DictReader(fp):
        if row['policy']!=row['primary']:
            continue
        key = row['key']
        ticket=actor[key]
        rec=rows.setdefault(key,dict(world=int(row['world']),unsafe=bool(int(row['unsafe'])),
             record=ticket['record'],item='v%d %s'%tuple(ticket['item']),a=float(row['a_score']),b=float(row['b_score'])))
        if row['load']=='4':
            rec['position']=int(row['position'])
        def ms(name):
            value=row[name+'_ns']
            return round((int(value)-int(row['arrival_ns']))/1e6,4) if value else None
        rec[row['policy']+row['load']]={k:ms(k) for k in ('A_start','A_end','B_start','B_end','signal','decision','stop_sent','stop_attempt','stop_effective','commit','observed')}
assert len(rows)==160 and all(all(k in t for k in ('F1','F4','H1','H4')) for t in rows.values())
(dest/'traces.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n')
