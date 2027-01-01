"""Build the L5F downloads and explorer data from a verified study folder.

Run with CPython 3.12 from the repository root. No model or third-party library
is required. Only listed files and the manifest are packaged.
"""
import hashlib
import json
from pathlib import Path
import shutil
import csv
import zipfile

here = Path(__file__).resolve().parent
src = here / "l5f"
dest = here.parent / "docs" / "l5f"
manifest = src / "SHA256SUMS"
paths = [manifest]
for line in manifest.read_text().splitlines():
    digest, name = line.split("  ", 1)
    file = src / name
    if not file.resolve().is_relative_to(src.resolve()) or ".." in file.parts or file in paths:
        raise ValueError(name)
    if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
        raise ValueError("Measurement checksum failed for " + name)
    paths.append(file)

results = dest / "results"
results.mkdir(parents=True, exist_ok=True)
tables = [f for f in paths if f.parent == src / "outputs" and f.suffix == ".csv"]
assert len(tables) == 32
for f in tables:
    shutil.copyfile(f, results / f.name)
archive = dest / "L5F_Reproducible.zip"
with zipfile.ZipFile(archive, "w") as z:
    for file in sorted(paths):
        name = "L5F/" + file.relative_to(src).as_posix()
        entry = zipfile.ZipInfo(name, (2027, 1, 1, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = (0o100755 if file.suffix == ".sh" else 0o100644) << 16
        z.writestr(entry, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
print(archive.name, checksum, archive.stat().st_size)

shutil.copyfile(src / "reproducibility.txt", dest / "L5F_Reproduction_Guide.txt")

def load(stem):
    with (results / (stem+".csv")).open(encoding="utf8") as f:
        return list(csv.DictReader(f))

records = load("boards")
assert [int(b["id"]) for b in records] == list(range(48))
for row in records:
    row["resolved"] = json.loads(row["resolved"])
    row["key"] = "".join(row.pop(k) for k in ("warning","evacuation","medical"))
    row["cases"] = {}
for name in ("primary", "focus_boards", "upgrade_boards"):
    for r in load(name):
        b = records[int(r["id"])]
        key = name.split("_")[0] + r.get("shift","")
        b["cases"][key] = [r[k] for k in ("omissions","gated","whole")]
        assert sum(sum(n) for n in b["resolved"]) == int(b["people"])
        assert r["whole"] in ("AB","BC","AC")
for b in records:
    assert len(b["cases"]) == 5
charts = {}
for r in load("timed_summary"):
    if r["policy"] in ("majority_fifo","whole_plan","strong_rule","timing_oracle"):
        charts.setdefault(r["mode"],{}).setdefault(r["slack_s"],{})[r["policy"]] = int(r["missed"])
js = json.dumps(dict(boards=records,charts=charts),separators=(",",":"),ensure_ascii=True)
(dest / "records.js").write_text("window.L5F = "+js+";\n",encoding="utf8")
page = dest / "index.html"
if page.exists() and checksum not in page.read_text():
    raise ValueError("Review release checksum in report")
print(len(records), "boards,", len(tables), "tables")
