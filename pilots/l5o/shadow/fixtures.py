"""Synthetic control records, never mixed into the experiment."""
from gate import ARMS, N, split, write, FIELDS, ROOT
import sys
from pathlib import Path


def fixture():
    for i in range(N):
        critical = int(i < 1800)
        for a in ARMS:
            eligible = critical * int(a in ('old','new'))
            yield dict(episode=i, split=split(i), arm=a, critical=critical,
                       mandatory='A0 B0' if critical else '',
                       missed='A0 B0' if i in [0,900] and a=='old' else '',
                       done=1, valid=1, eligible=eligible, drill_hits=eligible, linked_hits=eligible)


if __name__ == '__main__':
    write(Path(sys.argv[1]),FIELDS,fixture())
