"""Compare deterministic files and safety invariants, excluding wall-clock values."""
import argparse,csv,hashlib,json
from pathlib import Path
import zipfile
def reader(f):
    with f.open() as h:return list(csv.DictReader(h))
def member_hashes(root):
    """Hash the uncompressed NumPy members independently of ZIP compression metadata."""
    actual = {}
    for path in sorted((root / 'raw').glob('*.npz')):
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                key = f"{path.name}/{name}"
                if key in actual: raise ValueError(f"Duplicate member: {key}")
                actual[key] = hashlib.sha256(z.read(name)).hexdigest()
    return actual

def compare(a,b):
    exact=['matched.csv','matched_summary.csv','config.json','admission.csv','graph.csv','models.csv','actions.csv','outcomes.csv','oracle.csv','audit_edges.csv','contrasts.csv','bounds.csv',
        'profile.csv','summary.csv','strict_slot.csv','witness.json','text/splits.csv','text/summary.csv','text/predictions.csv',
        'fields/worlds.csv','fields/records.csv','fields/summary.json','fields/metrics.csv','fields/witnesses.csv','fields/enhanced.json']
    for f in exact:
        if (a/f).read_bytes()!=(b/f).read_bytes():raise AssertionError('Inspect scientific mismatch in '+f)
    manifest = a / 'array_hashes.json'
    expected = json.loads(manifest.read_text()) if manifest.exists() else member_hashes(a)
    if not expected: raise ValueError('No reference arrays or array hashes')
    if manifest.exists() and (a/'raw').is_dir() and member_hashes(a)!=expected:
        raise ValueError('Reference arrays differ from their manifest')
    trial = member_hashes(b)
    if expected != trial:
        mismatch = [k for k in sorted(set(expected)|set(trial)) if expected.get(k)!=trial.get(k)]
        raise AssertionError('Array mismatch: '+', '.join(mismatch[:5]))
    count = len(expected)
    def check(t):
        c=reader(t/'concurrency'/'summary.csv')
        return [[v[k] for k in ['policy','trials','initial_approved','installed','stale_commits','reader_hit']] for v in c]
    assert check(a)==check(b)
    print(f'PASS {len(exact)} scientific tables/files byte-for-byte, {count} arrays, 5 threaded control summaries.')
    print('Excluded wall times, system metadata, thread interleaving, winner ID, logs and compression headers.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('repeat',type=Path)
    args=p.parse_args();compare(args.reference,args.repeat)
