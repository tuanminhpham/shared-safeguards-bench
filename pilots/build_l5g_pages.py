"""Rebuild L5G archive, downloadable guide, CSV previews and paired timelines.

Run from the repository root using CPython 3.12. The report is static.
Check its numerical summaries and the archived digest when data change.
"""
import gzip, json, shutil, hashlib
from build_l5g_archive import build
from pathlib import Path
build()
root = Path(__file__).resolve().parent
source = root / "l5g"
dest = root.parent / "docs" / "l5g"
(dest / "results").mkdir(exist_ok=True)
shutil.copyfile(source / "REPRODUCE.md", dest / "L5G_Reproduction_Guide.txt")
paths = [source / line.split("  ",1)[1] for line in (source / "SHA256SUMS").read_text().splitlines()]
csvs = [p for p in paths if p.suffix == ".csv" and p.parent.name in {"results", "base"}]
skipped = {"wide_worlds.csv", "synchrony.csv", "rules.csv"}
assert len(csvs) == 59 and len({p.name for p in csvs}) == 59
assert {p.name for p in csvs if p.stat().st_size > 1500000} == skipped
for p in csvs:
    if p.name not in skipped:
        shutil.copyfile(p, dest / "results" / p.name)
models=['4i','8','Phi','SmolLM2','MIX']
def digits(rows):
 return ''.join('0123456789abcdefghijklmnopqrstuvwxyz'[i] for r in rows for i in r)
worlds={}
for s in gzip.open(source / 'results/trajectories.jsonl.gz'):
 x=json.loads(s)
 a=x['arm']
 if (a[:-3] not in models or a[-3:] not in ('-G1','-G2')) and a!='NONE-G3': continue
 rounds=x['trace'][:12]
 p=dict(high=digits(x['high']),sector=digits([[k%5 for k in r['state']['org']] for r in rounds]),shock=x['shock'],until=x['until'],age=x['age'],lease=x['horizon'])
 w=worlds.setdefault(x['seed'],p)
 assert all(w[k]==v for k,v in p.items())
 assert x['total']==sum(map(sum,x['high'])) and x['miss']==sum(map(sum,x['missed']))
 votes=''.join('ABL'[r[0]] for t in rounds for r in t['meta']['ranks']) if a!='NONE-G3' else ''
 plans=''.join('ABL'[v] for t in rounds for v in t['choice'])
 w[a]=[digits(x['missed']),votes,plans,x['Z'],x['miss']]
assert len(worlds)==48 and all(len(w)==17 for w in worlds.values())
(dest / 'trace-data.js').write_text('// Pilot traces from results/trajectories.jsonl.gz. Rows are keyed by seed and policy.\n// Each base-36 digit records one count. The sequence follows arrival round, region, sector.\n// Policy fields contain late counts, top choices, signed choices, Z and total urgent misses.\nwindow.l5gWorlds='+json.dumps(worlds,separators=(',',':'))+';\n')

digest = hashlib.sha256((dest / "L5G_Reproducible.zip").read_bytes()).hexdigest()
page = dest / "index.html"
if page.exists() and digest not in page.read_text():
    raise ValueError("Check the archive digest in the report")
print(len(worlds), "paired worlds,", len(csvs)-len(skipped), "browser tables,", len(csvs), "CSV files")
