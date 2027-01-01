"""Build the L5E downloads and explorer data from a verified study folder.

Run with CPython 3.12 from the repository root. No model or third-party library
is required. Only listed files and the manifest are packaged.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

here = Path(__file__).resolve().parent
src = here / "l5e"
dest = here.parent / "docs" / "l5e"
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
assert len(tables) == 20
for f in tables:
    shutil.copyfile(f, results / f.name)
archive = dest / "L5E_Reproducible.zip"
with zipfile.ZipFile(archive, "w") as z:
    for file in sorted(paths):
        name = "L5E/" + file.relative_to(src).as_posix()
        entry = zipfile.ZipInfo(name, (2027, 1, 1, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = (0o100755 if file.suffix == ".sh" else 0o100644) << 16
        z.writestr(entry, file.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
print(archive.name, checksum, archive.stat().st_size)
page = dest / "index.html"
if page.exists() and checksum not in page.read_text():
    raise ValueError("Review the report and the published archive checksum")

sys.dont_write_bytecode = True
sys.path.insert(0, str(src))
from viewer import build, HTML

data = build(results)
encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
(dest / "L5E_Evidence.html").write_text(HTML.replace("__DATA__", encoded), encoding="utf-8")
# The article and the standalone viewer share the same records.
(dest / "batches.json").write_text(encoded + "\n", encoding="utf-8")
print(len(data["orders"]), "orders,", len(tables), "result tables")
