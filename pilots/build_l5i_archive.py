"""Build both L5I downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
DISPLAY.sha256 PLAN.sha256 README.md REPRODUCE.md plan.md replay.sh
cap_check.py checks.py controls_check.py core.py display_check.py
instrument.py live.py study.py summarize.py
gate/README.md gate/gate.py gate/measurements.txt gate/trials.csv
model/MODELS.tsv model/audit.py model/build-avx2.sh model/build-requirements.txt
model/build.sh model/cards.py model/controls.py model/environment.sh
model/fetch.py model/infer.py model/local.py model/loop.py model/requirements.txt
model/setup.sh model/world.py
out/cap.csv out/cap_summary.json out/case-109628.json out/case-109660.json
out/case-110112.json out/checks.json out/controls.csv out/display.csv
out/display_summary.json out/extra.csv out/primary.csv out/summary.json
raw/live.json raw/loop-4i.json raw/loop-4i.jsonl raw/loop-8.json raw/loop-8.jsonl
raw/loop-Phi.json raw/loop-Phi.jsonl raw/loop-SmolLM2.json raw/loop-SmolLM2.jsonl
""".split())


def verified_files(src):
    def read(name):
        path = src / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("Expected a regular file at " + name)
        return path.read_bytes()

    files = {"SHA256SUMS": read("SHA256SUMS")}
    for line in files["SHA256SUMS"].decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name not in FILES or name in files:
            raise ValueError("Unexpected or repeated entry " + name)
        data = read(name)
        if sha256(data).hexdigest() != digest:
            raise ValueError("Checksum mismatch for " + name)
        files[name] = data
    missing = FILES.difference(files)
    if missing:
        raise ValueError("Incomplete manifest. Missing " + ", ".join(sorted(missing)))
    return files


def build():
    here = Path(__file__).resolve().parent
    files = verified_files(here / "l5i")
    dest = here.parent / "docs" / "l5i"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5I_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5I/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5I_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
