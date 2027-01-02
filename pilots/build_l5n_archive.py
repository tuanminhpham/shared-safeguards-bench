"""Build both L5N downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
ADDENDUM.md ADDENDUM.sha256 ANALYSIS.sha256 EXTENSION.md EXTENSION.sha256 L5N_Explorer.html PLAN.md
README.md REPRODUCE.md ci/Makefile ci/PROTOCOL.md ci/PROTOCOL.sha256 ci/README.md ci/exercise.py
ci/gate.py ci/native.py ci/pinned.txt ci/recorded/controls.json ci/recorded/decisions.json
ci/recorded/inspect.json ci/requirements.txt ci/verify.py explorer.py outcomes/PROTOCOL.md
outcomes/PROTOCOL.sha256 outcomes/README.md outcomes/extract.py outcomes/selection.json
outcomes/workflows.csv output/blocks.csv output/by_fanout.csv output/capacity.csv
output/capacity_exploratory.csv output/children.csv output/ci.csv output/clock.csv
output/clock_summary.csv output/compute.csv output/dispatch.csv output/dispatch_main.csv
output/exceptions.csv output/inputs.csv output/integrated.csv output/intervals.csv output/ledger.csv
output/multiple_B_bound.csv output/policies.csv output/profiles.csv output/robustness.csv
output/supplement.csv output/sweep.csv output/sweep_summary.csv output/workflow.csv
output/workflow_integrated.csv output/workflow_pairs.csv output/workflow_sources.csv
output/workflow_switch.csv panel/DESIGN.sha256 panel/MODELS.tsv panel/build-requirements.txt
panel/build.sh panel/cases.py panel/compare.py panel/fetch.py panel/fresh.sh panel/infer.py
panel/records/Gemma.json panel/records/Gemma.jsonl panel/records/Granite.json
panel/records/Granite.jsonl panel/records/Llama.json panel/records/Llama.jsonl
panel/records/Phi.json panel/records/Phi.jsonl panel/records/Qwen.json panel/records/Qwen.jsonl
panel/records/SmolLM2.json panel/records/SmolLM2.jsonl panel/requirements.txt replay.sh
requirements.txt study/clock.py study/core.py study/design.py study/main.py study/supplement.py
study/sweep.py study/transfer.py timing/README.md timing/arrivals.csv timing/development.csv
timing/extract.py timing/holdout1.csv timing/holdout2.csv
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
    files = verified_files(here / "l5n")
    dest = here.parent / "docs" / "l5n"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5N_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5N/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5N_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
