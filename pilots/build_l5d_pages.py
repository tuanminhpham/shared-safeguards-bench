"""Rebuild the L5D download, mirrored results and trace explorer from recorded data.

Use CPython 3.12 on Linux, from a clean checkout. This never runs inference.
"""
import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
src = here / "l5d"
dest = here.parent / "docs" / "l5d"
results = dest / "results"
results.mkdir(parents=True, exist_ok=True)
paths = []
for line in (src / "SHA256SUMS").read_text().splitlines():
    digest, name = line.split("  ", 1)
    file = src / name
    if not file.resolve().is_relative_to(src.resolve()) or ".." in file.parts:
        raise ValueError(name)
    if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
        raise ValueError("Measurement checksum failed for " + name)
    paths.append(file)
    if file.parent == src / "outputs":
        shutil.copyfile(file, results / file.name)
archive = dest / "L5D_Reproducible.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for file in sorted(paths) + [src / "SHA256SUMS"]:
        entry = zipfile.ZipInfo("L5D/" + file.relative_to(src).as_posix(), (2027,1,1,0,0,0))
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        z.writestr(entry, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
print(archive.name, checksum, archive.stat().st_size)
if (dest / 'index.html').exists() and checksum not in (dest / 'index.html').read_text():
    raise ValueError("Review the HTML and reconcile the download checksum before publishing")
tickets = {}
for line in (src / "raw" / "review.jsonl").read_text().splitlines():
    r = json.loads(line)
    if r["split"] == "test":
        tickets[r["id"]] = {k: r[k] for k in ("group","pos","site","lane","leg","lost","gap","queue","west","east")}
        tickets[r["id"]]["pairs"] = {}
with (results / "events.csv").open(newline="") as f:
    for r in csv.DictReader(f):
        if r["mode"] not in ("Rapid", "Verified"):
            continue
        x = tickets[int(r["id"])]
        x["limit"] = float(r["limit_s"])
        x["pairs"].setdefault(r["load"], {})[r["mode"]] = [
            int(r["veto"]), float(r["desk_plus_up_s"]), float(r["hold_s"]), float(r["delay_s"])
        ]
assert len(tickets) == 256
assert all(len(x["pairs"]) == 5 and all(len(y)==2 for y in x["pairs"].values()) for x in tickets.values())
(dest / "traces.json").write_text(json.dumps(tickets,separators=(",",":"))+"\n")
print(len(tickets), "paired tickets")
