"""Read the compressed reference panel or a plain CSV from a fresh replay."""
import gzip


def open_csv(path):
    compressed = path.with_suffix(path.suffix + ".gz")
    if compressed.is_file():
        return gzip.open(compressed, "rt", encoding="utf-8", newline="")
    return path.open("r", encoding="utf-8", newline="")
