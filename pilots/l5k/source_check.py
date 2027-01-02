"""Optional verification against the L5J repository snapshot."""
import cases, sys, csv
from pathlib import Path
src=Path(sys.argv[1])/'pilots/l5j/results/triads.csv'
assert cases.sha(src)=='a4699a0c1174a5d0e9f9a398bb632d58ddc7e364f71d201e55bd0b8f891a47cf'
with src.open() as f:
    panel=[r for r in csv.DictReader(f) if (r['last'],r['rule'])==('SmolLM2','match')]
with (cases.ROOT/'data/l5j28.csv').open() as f:
    anchors=list(csv.DictReader(f))
assert len(panel)==2592 and len(anchors)==28
assert [r for r in panel if r['diagnostic']=='pairs_only']==anchors
print('All 28 selected records match L5J.')
