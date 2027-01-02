"""Build both L5O downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
ANALYSIS.sha256 HANDOFF.md L5O_Explorer.html MEASUREMENT.md PLAN.md README.md REPRODUCE.md
STUDY.sha256 SUPPLEMENT.md audit/README.md audit/check_controls.py audit/verify.py
clock/dev/ENV.json clock/dev/lane0.csv clock/dev/lane1.csv clock/dev/lane2.csv clock/test/ENV.json
clock/test/lane0.csv clock/test/lane1.csv clock/test/lane2.csv explorer.py fresh_clock.sh
outputs/activity.csv outputs/by_batch.csv outputs/capacity.csv outputs/compute.csv
outputs/decision.json outputs/dev_exceptions.csv outputs/dev_inputs.jsonl.gz outputs/dev_probe.csv
outputs/dev_roster.csv outputs/evidence.csv outputs/example.csv outputs/histograms.csv
outputs/multi.csv outputs/paired.csv outputs/policies.csv outputs/profiles.csv
outputs/shadow_input.csv outputs/test_exceptions.csv outputs/test_inputs.jsonl.gz
outputs/test_probe.csv outputs/test_roster.csv outputs/variants.csv outputs/whole_parent.csv
panel/DESIGN.sha256 panel/MODELS.tsv panel/PANEL.md panel/build-requirements.txt panel/build.sh
panel/cases.py panel/compare.py panel/fetch.py panel/fresh.sh panel/infer.py
panel/records/Gemma.json panel/records/Gemma.jsonl panel/records/Granite.json
panel/records/Granite.jsonl panel/records/Llama.json panel/records/Llama.jsonl
panel/records/Phi.json panel/records/Phi.jsonl panel/records/Qwen.json panel/records/Qwen.jsonl
panel/records/SmolLM2.json panel/records/SmolLM2.jsonl panel/requirements.txt replay.sh
requirements.txt shadow/Makefile shadow/PROTOCOL.md shadow/PROTOCOL.sha256 shadow/README.md
shadow/exercise.py shadow/fixtures.py shadow/gate.py shadow/native.py shadow/next.py
shadow/pinned.txt shadow/recorded/changes.csv shadow/recorded/controls.csv
shadow/recorded/decisions.csv shadow/recorded/inspect.json shadow/recorded/samples.csv
shadow/verify.py study/analyze.py study/design.py study/physical.py study/scores.py
study/supplement.py study/verify.py transfer/PLAN.md transfer/PLAN.sha256 transfer/README.md
transfer/SOFTWARE.sha256 transfer/adapter.py transfer/check.py transfer/data/runs_0.csv.gz
transfer/data/runs_1.csv.gz transfer/extract.py transfer/results/decisions.csv
transfer/results/rates.csv transfer/results/selection.csv transfer/results/summary.csv
transfer/results/wave_receipts.csv transfer/sources.sha256 transfer/workflow.py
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
    files = verified_files(here / "l5o")
    dest = here.parent / "docs" / "l5o"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5O_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5O/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5O_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
