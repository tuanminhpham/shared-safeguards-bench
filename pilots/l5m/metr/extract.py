"""Optional reconstruction of the anonymous numerical records from original release files."""
from pathlib import Path
import csv, gzip, hashlib, io, json, math, subprocess, sys

HERE = Path(__file__).resolve().parent
REV = "52cb829c7a2efb2d659285c4b1768d191d97f8d2"
ROOT = "https://raw.githubusercontent.com/METR/eval-analysis-public/" + REV
CHECKSUMS = {name: checksum for checksum, name in
             (line.split() for line in (HERE / 'sources.sha256').read_text().splitlines())}


def codebook(values):
    return {s: i for i, s in enumerate(sorted(set(values)))}


def convert(path, version):
    name = f"runs_{version}.jsonl"
    file = path / name
    if not file.exists():
        path.mkdir(exist_ok=True, parents=True)
        url = f"{ROOT}/reports/time-horizon-1-{version}/data/raw/runs.jsonl"
        subprocess.run(["curl", "-fL", "--retry", "3", "--output", str(file), url], check=True)
    source = file.read_bytes()
    if hashlib.sha256(source).hexdigest() != CHECKSUMS[name]:
        raise ValueError(f"Unexpected input {name}")
    rows = [json.loads(s) for s in source.splitlines()]
    selected = [x for x in rows if x["alias"] != "human"]
    n = len(selected)
    assert (len(rows), n) == [(41629, 40836), (24008, 23235)][version]
    assert all(x["score_binarized"] in (0, 1) for x in selected)
    assert all(x["run_id"] and x["task_id"] and x["alias"] for x in selected)
    aliases, runs, tasks, families, lengths, tokens = [
        codebook(x[field] for x in selected if x[field] is not None)
        for field in ("alias", "run_id", "task_id", "task_family", "human_minutes", "tokens_count")]
    versions = codebook(json.dumps(x["task_version"], sort_keys=True) for x in selected
                        if x["task_version"] is not None)
    assert len(runs) == n and len(aliases) == [33, 20][version]
    assert all(math.isfinite(v) for v in [*lengths, *tokens])
    result = io.StringIO()
    w = csv.writer(result, lineterminator="\n")
    w.writerow(["alias", "run", "family", "task", "version", "duration", "tokens", "success"])
    for x in selected:
        w.writerow([aliases[x["alias"]], runs[x["run_id"]], families[x["task_family"]],
                    tasks[x["task_id"]], versions.get(json.dumps(x["task_version"], sort_keys=True), -1),
                    lengths[x["human_minutes"]], tokens.get(x["tokens_count"], -1), int(x["score_binarized"])])
    return result.getvalue().encode("ascii")


def main():
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run python3 -B extract.py RAW_DIRECTORY with assertions enabled.")
    for v in (1, 0):
        content = convert(Path(sys.argv[1]), v)
        with gzip.open(HERE / 'data' / f"runs_{v}.csv.gz", "rb") as f:
            assert content == f.read(), "Extract mismatch"
        print(f"METR 1.{v} verified. {content.count(bytes([10]))-1} anonymized model runs.")


if __name__ == "__main__":
    main()
