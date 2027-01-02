"""Build both L5M downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
L5M_Explorer.html PLAN.md PROOF.md README.md REPRODUCE.md control/README.md control/calibration.py
control/pinned.txt control/plan.md control/plan.sha256 control/requirements.txt
control/results/examples.csv control/results/native.csv control/results/panels.csv
control/results/proxy_records.csv control/results/ranking.csv control/results/summary.csv
control/verify_ca.py control/wheel.txt explorer.py metr/PROTOCOL.sha256 metr/README.md
metr/TRANSFER.sha256 metr/data/runs_0.csv.gz metr/data/runs_1.csv.gz metr/extract.py
metr/protocol.md metr/replay.py metr/results/alias.csv metr/results/dispersion_alias.csv
metr/results/dispersion_summary.csv metr/results/ledgers.csv metr/results/source.csv
metr/results/summary.csv metr/results/thresholds.csv metr/sources.sha256 metr/transfer-plan.md
metr/transfer.py metr/verify.py panel/DESIGN.sha256 panel/MODELS.tsv panel/analyze.py
panel/build-requirements.txt panel/build.sh panel/cards.csv panel/cases.py panel/cold.py
panel/cold/Gemma.csv panel/cold/Granite.csv panel/cold/Llama.csv panel/cold/Phi.csv
panel/cold/Qwen.csv panel/cold/SmolLM2.csv panel/diagnostic.csv panel/fetch.py panel/fresh.sh
panel/independent.py panel/infer.py panel/inputs/Apache-2.0.txt panel/inputs/frozen.json.gz
panel/inputs/prepare.py panel/inputs/source.sha256 panel/recheck.py panel/records/Gemma.json
panel/records/Gemma.jsonl panel/records/Granite.json panel/records/Granite.jsonl
panel/records/Llama.json panel/records/Llama.jsonl panel/records/Phi.json panel/records/Phi.jsonl
panel/records/Qwen.json panel/records/Qwen.jsonl panel/records/SmolLM2.json
panel/records/SmolLM2.jsonl panel/requirements.txt panel/robustness.py panel/structural.py
panel/verify.py replay.sh requirements.txt results/bounds.csv results/by_source.csv
results/cold_check.csv results/compute.csv results/configs.csv results/cost.csv results/coverage.csv
results/flips.csv results/heldout.csv results/histogram.csv results/independent.json
results/ledger.csv results/order.csv results/paired.csv results/pairwise.csv results/panel_size.csv
results/primary.csv results/proof_check.csv results/sensitivity.csv results/spot.csv
results/stopping.csv results/subsets.csv results/swaps.csv results/votes.csv shadow/PROTOCOL.md
shadow/PROTOCOL.sha256 shadow/README.md shadow/cases.csv shadow/compare.py shadow/deploy.py
shadow/pinned.txt shadow/recorded/events.jsonl.gz shadow/recorded/shadow.csv
shadow/recorded/timing.json shadow/replicas/inspect_only/events.jsonl.gz
shadow/replicas/inspect_only/shadow.csv shadow/replicas/inspect_only/timing.json
shadow/replicas/metrics_environment/events.jsonl.gz shadow/replicas/metrics_environment/shadow.csv
shadow/replicas/metrics_environment/timing.json shadow/requirements.txt shadow/watch.py
validation/checks.py validation/notes.md validation/plan.md validation/plan.sha256
validation/sensitivity.py versions/VERSIONS.md versions/cells.csv versions/summary.json
versions/versions.py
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
    files = verified_files(here / "l5m")
    dest = here.parent / "docs" / "l5m"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5M_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5M/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5M_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
