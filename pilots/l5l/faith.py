"""Exploratory L5L transfer to FaithBench. See FAITH.md for credit and scope."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
B, SEED = 10_000, 270112
TRIAGE = ('gpt-3.5-turbo', 'gpt-4-turbo', 'gpt_4o')
HHEM = ('hhem-2.1', 'hhemv1', 'hhem-2.1-english')
TARGETS = (*HHEM, 'trueteacher', 'true_nli')
FIELDS = ('batch', 'sample_id', 'source_group', 'worst', *TRIAGE, *TARGETS)


def extract(folder):
    """Return only numerical classes, cluster IDs, case IDs and binary decisions."""
    sources, raw_ids = {}, set()
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(FIELDS)
    severity = {'Benign': 1, 'Questionable': 2, 'Unwanted': 3}
    for line in (ROOT / 'faith.sha256').read_text().splitlines():
        digest, name = line.split()
        batch = int(name[6:-5])
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Unexpected bytes in {name}')
        samples = json.loads(data)['samples']
        assert len(samples) == len({x['sample_id'] for x in samples}) == 50
        for x in samples:
            meta = x['metadata']
            group = sources.setdefault(x['source'], len(sources))
            assert meta['raw_sample_id'] not in raw_ids
            raw_ids.add(meta['raw_sample_id'])
            worst = max((severity[v.split('.')[0]]
                         for a in x['annotations'] for v in a['label']), default=0)
            votes = []
            for key in (*TRIAGE, *TARGETS):
                v = meta[key]
                if key in HHEM:
                    assert 0 <= v <= 1
                    v = int(v >= .5)
                if v is None:
                    assert key == 'true_nli'
                else:
                    assert v in (0, 1)
                votes.append(v)
            writer.writerow([batch, x['sample_id'], group, worst, *votes])
    assert len(sources) == 75 and len(raw_ids) == 750
    return stream.getvalue().encode()


def evaluate(out, folder=None):
    raw = (ROOT / 'data/faith.csv').read_bytes()
    if folder is not None:
        if extract(folder) != raw:
            raise ValueError('FaithBench numerical extract differs from the archived file.')
        print('Verified the 15 source digests and the numerical extract.')
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    assert len(rows) == len({(x['batch'], x['sample_id']) for x in rows}) == 750
    group = np.array([int(r['source_group']) for r in rows])
    assert np.array_equal(np.bincount(group), [10] * 75)
    labels = np.array([int(r['worst']) for r in rows])
    assert list(np.bincount(labels)) == [175, 64, 72, 439]
    good = labels <= 1
    vote_count = np.array([sum(int(x[k]) for k in TRIAGE) for x in rows])
    split = (vote_count == 1) | (vote_count == 2)
    rng = np.random.default_rng(SEED)
    # Row zero is the original sample. All later rows use identical draws for all targets.
    weights = np.vstack((np.ones(75, dtype=int),
                         rng.multinomial(75, np.full(75, 1/75), size=B)))

    def frequencies(mask):
        return weights @ np.bincount(group[mask], minlength=75)

    size = frequencies(np.ones(len(rows), dtype=bool))
    nsplit = frequencies(split)
    k = size // 10
    p1 = np.minimum(1, k / np.maximum(1, nsplit))
    p0 = np.maximum(0, (k - nsplit) / np.maximum(1, size - nsplit))
    assert np.allclose(p1 * nsplit + p0 * (size - nsplit), k)
    random_share = k / size

    def omitted(mask):
        return frequencies(mask & split) * p1 + frequencies(mask & ~split) * p0

    output = []
    for detector in TARGETS:
        vote = np.array([int(r[detector]) if r[detector] else -1 for r in rows])
        present = vote >= 0
        assert present.sum() == (748 if detector == 'true_nli' else 750)
        for tag, subset in [('overall', np.ones(len(rows), dtype=bool)),
                            ('inconsistent_caught', ~good), ('consistent_retained', good)]:
            scored = present & subset
            correct = scored & (vote == good)
            n, hits = frequencies(scored), frequencies(correct)
            gone, hidden_hits = omitted(scored), omitted(correct)
            assert np.all(n - gone > 0)
            full = 100 * hits / n
            shown = 100 * (hits - hidden_hits) / (n - gone)
            random = 100 * hits * (1 - random_share) / (n * (1 - random_share))
            delta = shown - random
            # The original denominator counts a pending case as no completed success.
            completed = 100 * (hits - hidden_hits) / n
            random_completed = 100 * hits * (1 - random_share) / n
            def interval(d):
                return np.quantile(d[1:], [.025, .975])
            lower, upper = interval(delta)
            clo, chi = interval(completed - random_completed)
            record = dict(detector=detector, metric=tag, triage_n=size[0],
                          split_votes=nsplit[0], omitted_total=k[0], full_n=n[0],
                          full_correct=hits[0], omitted_n=gone[0], omitted_correct=hidden_hits[0],
                          displayed_n=n[0]-gone[0], displayed_correct=hits[0]-hidden_hits[0],
                          full_pct=full[0], displayed_pct=shown[0], random_pct=random[0],
                          display_delta_pp=delta[0], display_delta_low=lower, display_delta_high=upper,
                          completed_pct=completed[0], random_completed_pct=random_completed[0],
                          completed_delta_pp=completed[0]-random_completed[0],
                          completed_delta_low=clo, completed_delta_high=chi, clusters=75, draws=B, seed=SEED)
            output.append({k: f'{v:.8f}' if isinstance(v, float) else v for k,v in record.items()})
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'faith_results.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    print('FaithBench: 75 passages, 750 summaries,', int(nsplit[0]), 'disagreements, 75 withheld.')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) not in (2,3):
        raise SystemExit('Use python3 -B faith.py OUT [BATCH_DIR] with assertions enabled.')
    evaluate(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv)==3 else None)
