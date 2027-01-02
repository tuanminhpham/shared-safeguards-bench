"""Build both L5K downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
EXTENSION.sha256 EXTRA.tsv L5K_Explorer.html MODELS.tsv PLAN.sha256 README.md REPRODUCE.md analyze.py build-requirements.txt build.sh cases.py certificate.py defenses.py demo.py extension.md extension.py get_models.py infer.py plan.md queues.py replay.sh requirements.txt source_check.py viewer.html.in
data/l5j28.csv
examples/05.json examples/05.jsonl examples/15.json examples/15.jsonl examples/4i.json examples/4i.jsonl examples/Phi.json examples/Phi.jsonl examples/SmolLM2.json examples/SmolLM2.jsonl
extra/4i.json extra/4i.jsonl
legacy/README.md legacy/extract.py legacy/input.sha256 legacy/replay.py legacy/responses.csv legacy/source.sha256 legacy/summary.csv legacy/test_legacy.py
records/05.json records/05.jsonl records/15.json records/15.jsonl records/Phi.json records/Phi.jsonl records/SmolLM2.json records/SmolLM2.jsonl
results/bounds.csv results/by_card.csv results/certificate.csv results/construction.csv results/counts.csv results/crossfit.csv results/curves.csv results/examples_slots.csv results/models.csv results/panels.csv results/plain_slots.csv results/policies.csv results/primary_trials.csv results/queues.csv results/uniform_pair.csv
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
    files = verified_files(here / "l5k")
    dest = here.parent / "docs" / "l5k"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5K_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5K/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5K_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
