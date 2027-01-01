"""Offline L5D delay lookups for the fictional L5F exercise. All API times in ms."""
from csv import DictReader
from decimal import Decimal, ROUND_CEILING
from hashlib import sha256
from io import StringIO
from pathlib import Path

_ROOT = Path(__file__).resolve().parent / "traces"
_GRID = 500
_LAST = 60_000


def _rows(relative, checksum):
    data = (_ROOT / relative).read_bytes()
    if sha256(data).hexdigest() != checksum:
        raise ValueError(f"L5D reference file differs: {relative}")
    return DictReader(StringIO(data.decode("ascii")))


def _ceil_ms(seconds):
    return int((Decimal(seconds) * 1000).to_integral_value(rounding=ROUND_CEILING))


def _load():
    """Validate reference files once. Nothing runs on a live link or vehicle."""
    roads = {}
    for row in _rows("traffic/delay.csv",
                     "7075a5f55377ccec8f3ffb6fbc2b448b17ec90a818b65df403128670debea641"):
        roads.setdefault(row["scenario"], {})[_ceil_ms(row["hold_s"])] = _ceil_ms(row["arrival_s"])
    up = {}
    down = set()
    for row in _rows("link/uplink.csv",
                     "45f5b8ef13dd949e24cf8ebe7eb0a0922f9e3dce05faa7d2b656248e2c827645"):
        up[int(row["position"])] = _ceil_ms(row["up_s"])
        down.add(_ceil_ms(row["down_s"]))
    if len(down) != 1 or set(up) != set(range(16)):
        raise ValueError("Unexpected reference link shape")
    if len(roads) != 6 or any(set(v) != set(range(0, _LAST+1, _GRID)) for v in roads.values()):
        raise ValueError("Unexpected reference road shape")
    return roads, up, down.pop()


_ROADS, _UP, _ACK = _load()


def geometries() -> list[str]:
    """The six gap/queue labels in lexical order."""
    return sorted(_ROADS)


def uplink_ms(position: int) -> int:
    """Time from the ns-3 burst start until the complete request reaches the desk."""
    if type(position) is not int or position not in _UP:
        raise ValueError("position must be an integer from 0 through 15")
    return _UP[position]


def ack_ms() -> int:
    """Time for one isolated 512-byte reply including propagation."""
    return _ACK


def road_ms(geometry: str, hold_ms: int) -> int:
    """Return arrival from lane time zero, including baseline and the hold effect.

    Ceil the in-range part of the extra hold to the 500 ms grid. Past the last
    measured point, add the exact unmeasured excess linearly as a model assumption.
    """
    if not isinstance(geometry, str) or geometry not in _ROADS:
        raise ValueError("unknown SUMO geometry")
    if type(hold_ms) is not int or hold_ms < 0:
        raise ValueError("hold_ms must be a nonnegative integer")
    grid_ms = min(_LAST, ((hold_ms + _GRID - 1) // _GRID) * _GRID)
    return _ROADS[geometry][grid_ms] + max(0, hold_ms - _LAST)
