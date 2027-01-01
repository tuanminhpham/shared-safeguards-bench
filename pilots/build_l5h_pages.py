"""Rebuild the downloads, compact CSV previews and interactive handover data.

Run from the project root with Python 3.12 and NumPy 2.3.5.
The report text and summary tables are static. Check them after changing data.
"""
import hashlib
from pathlib import Path
from shutil import copyfile

from build_l5h_archive import build
from build_l5h_trace import main as build_trace


def main():
    root = Path(__file__).resolve().parent
    source = root / "l5h"
    target = root.parent / "docs" / "l5h"
    build()
    build_trace()
    copyfile(source / "REPRODUCE.md", target / "L5H_Reproduction_Guide.txt")
    preview = target / "results"
    preview.mkdir(exist_ok=True)
    files = [source / line.split("  ", 1)[1] for line in
             (source / "SHA256SUMS").read_text().splitlines()]
    csvs = {p.name: p for p in files if p.parent == source / "out" and p.name.endswith((".csv", ".csv.gz"))}
    large = {k for k, path in csvs.items() if path.suffix == ".gz" or path.stat().st_size > 1_500_000}
    assert large == {"new.csv.gz", "matched.csv", "wide.csv"} and len(csvs) == 9
    for name in sorted(csvs.keys() - large):
        copyfile(csvs[name], preview / name)
    digest = hashlib.sha256((target / "L5H_Reproducible.zip").read_bytes()).hexdigest()
    report = target / "index.html"
    if report.exists() and digest not in report.read_text():
        raise ValueError("Check the archive digest in the report.")
    print("Six CSV previews, nine CSV downloads and two interactive cases.")


if __name__ == "__main__":
    main()
