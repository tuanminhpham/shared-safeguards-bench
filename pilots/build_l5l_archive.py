"""Build both L5L downloads using only the files listed here and their checksums.

Run from the repository root with CPython 3.12. The build requires no weights,
simulator run, network access or third-party Python packages.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = frozenset("""
EXTRA.sha256 FAITH.md GATE.md L5L_Explorer.html PLAN.sha256 PRIORITY.sha256 README.md REPRODUCE.md explorer.py extension.md faith.py faith.sha256 gate.py main.py operations.py plan.md prepare.py priority.md priority.py replay.sh requirements.txt robust.py source.sha256 stats.py test_gate.py verify.py
data/dedup.csv data/faith.csv data/frozen.json.gz
integration/README.md integration/expected.csv integration/replay_inspect.py integration/requirements.txt integration/swaps.csv integration/swaps.py
licenses/Apache-2.0.txt licenses/FaithBench-CC-BY-NC-SA.txt
local/MODEL.tsv local/build-requirements.txt local/build.sh local/recorded/decisions.jsonl local/recorded/meta.json local/requirements.txt local/score.py
results/cases.csv results/decisions75.csv results/faith_results.csv results/first_mask.csv results/gate_means.csv results/gates.csv results/joint_witnesses.csv results/local.csv results/macro.csv results/macro_exact.csv results/primary.csv results/priority.csv results/recovery.csv results/robustness.csv results/sensitivity.csv results/simulation.csv results/tie_gates.csv results/tie_limits.csv results/transfer.csv results/triage.csv results/trios.csv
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
    files = verified_files(here / "l5l")
    dest = here.parent / "docs" / "l5l"
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5L_Reproducible.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = ZipInfo("L5L/" + name, (2027, 1, 2, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    (dest / "L5L_Reproduction_Guide.txt").write_bytes(files["REPRODUCE.md"])
    digest = sha256(archive.read_bytes()).hexdigest()
    print(archive.name, digest, archive.stat().st_size)
    return digest


if __name__ == "__main__":
    build()
