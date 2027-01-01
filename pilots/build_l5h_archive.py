"""Build the L5H reproducibility archive from the verified release manifest.

Run with CPython 3.12 from the repository root. Only the listed files and the
manifest itself enter the archive. No model files or additional packages are needed.
"""
import hashlib
from pathlib import Path
import zipfile


def build():
    here = Path(__file__).resolve().parent
    src = here / "l5h"
    dest = here.parent / "docs" / "l5h"
    manifest = src / "SHA256SUMS"
    files = {"SHA256SUMS": manifest.read_bytes()}
    for line in files["SHA256SUMS"].decode().splitlines():
        digest, name = line.split("  ", 1)
        path = src / name
        if (name in files or path.resolve() != path or
                not path.is_relative_to(src) or path.relative_to(src).as_posix() != name):
            raise ValueError("Invalid archive path " + name)
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Checksum mismatch for " + name)
        files[name] = data

    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / "L5H_Reproducible.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo("L5H/" + name, (2027, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(archive.name, hashlib.sha256(archive.read_bytes()).hexdigest(), archive.stat().st_size)


if __name__ == "__main__":
    build()
