"""Build both L5J downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
DISPLAY.sha256 HOLDOUT.sha256 INPUT.sha256 PLAN.sha256 README.md REPRODUCE.md TRIAD.sha256 certificate.py checks.py display.py display_plan.md fixtures.py holdout.py holdout_plan.md independent.py plan.md replay.py reproduce.sh sensitivity.py triad.py triad_plan.md
input/model/MODELS.tsv input/model/audit.py input/model/cards.py input/model/controls.py input/model/fetch.py input/model/local.py input/model/world.py
input/raw/loop-4i.json input/raw/loop-4i.jsonl input/raw/loop-8.json input/raw/loop-8.jsonl input/raw/loop-Phi.json input/raw/loop-Phi.jsonl input/raw/loop-SmolLM2.json input/raw/loop-SmolLM2.jsonl
results/324054.json results/grid.csv results/holdout.csv results/holdout_grid.csv results/holdout_summary.csv results/perfect_control.csv results/rotation_grid.csv results/rotation_summary.csv results/rotations.csv results/star.json results/summary.csv results/tradeoffs.csv results/triad_grid.csv results/triad_summary.csv results/triads.csv results/triangle.json results/workloads.csv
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
    files = verified_files(here / "l5j")
    dest = here.parent / "docs" / "l5j"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5J_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5J/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5J_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
