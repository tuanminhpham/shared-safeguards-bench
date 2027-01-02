"""Re-extract the two-letter response table from a local, verified original checkout."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import runpy

BASE = Path(__file__).resolve().parent
MODELS = ('4i', 'Phi', 'SmolLM2', '8')


def checked_sources(repo):
    for line in (BASE / 'source.sha256').read_text().splitlines():
        digest, name = line.split('  ', 1)
        path = repo / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Source does not match pinned release: ' + name)


def read_raw(root, model, small, prompts):
    stem = root / 'raw' / (f'{model}-8-core' if small else f'fixed-{model}')
    meta = json.loads(stem.with_suffix('.json').read_text())
    weights = dict((r[0],r[-1]) for r in csv.reader(
        (root / 'MODELS.tsv').read_text().splitlines(), delimiter='\t'))
    assert meta['model'] == model and meta['threads'] == 8
    assert meta['weight_sha' if small else 'weight'] == weights[model]
    raw = list(map(json.loads, stem.with_suffix('.jsonl').read_text().splitlines()))
    assert len(raw) == len(prompts)
    outputs = {}
    for r, (key, text, answer) in zip(raw, prompts, strict=True):
        assert (r['id'], r['variant']) == key if small else r['id'] == key
        assert r['model'] == model and text in r['prompt']
        assert r['sha'] == hashlib.sha256(r['prompt'].encode()).hexdigest()
        logits = r['logits']
        assert len(logits) == 2 and all(map(math.isfinite, logits))
        letter = 'AB'[logits.index(max(logits))]
        assert r['choice' if small else 'answer'] == letter
        assert key not in outputs and answer in ('A', 'B')
        outputs[key] = letter
    return outputs


def derive(repo):
    if not __debug__:
        raise ValueError('Keep Python assertions enabled.')
    checked_sources(repo)
    root = repo / 'pilots'
    # Execute only the two source generators whose hashes were checked above.
    tickets = runpy.run_path(str(root / 'l5e/tickets.py'))
    cards = runpy.run_path(str(root / 'l5g/cards.py'))
    prompts_e = [((r['id'], r['variant']), r['text'], r['key'])
                 for r in tickets['corpus'](False)]
    prompts_g = [(i, text, letters[answer])
                 for i, _, text, letters, answer in cards['items']('fixed')]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(('study', 'ticket', 'correct_order0', *MODELS))
    for name, prompts, ms in [('L5E', prompts_e, MODELS[:3]), ('L5G', prompts_g, MODELS)]:
        mapping = {key:(text, answer) for key, text, answer in prompts}
        outputs = {m:read_raw(root/name.lower(), m, name == 'L5E', prompts) for m in ms}
        if name == 'L5E':
            ids = sorted(i for i, variant in mapping if variant == 'relabel')
            assert len(ids) == 24
        else:
            ids = range(120)
        for i in ids:
            k0, k1 = ((i,'main'), (i,'relabel')) if name == 'L5E' else (f'f{i}-0', f'f{i}-1')
            t0, answer0 = mapping[k0]
            t1, answer1 = mapping[k1]
            assert answer0 != answer1
            if name == 'L5E':
                assert tickets['swap'](t0) == t1
            else:
                # Rendering swaps both initial and corrected values of the same alternatives.
                assert cards['draw'](i)[:2] == [(t0,'AB'.index(answer0)),(t1,'AB'.index(answer1))]
            writer.writerow((name, i, answer0, *(outputs[m][k0] + outputs[m][k1]
                                                if m in ms else '' for m in MODELS)))
    return out.getvalue().encode('utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('repository', type=Path)
    p.add_argument('--write-new', type=Path, help='Optional new file for the re-extracted CSV')
    args = p.parse_args()
    table = derive(args.repository)
    if args.write_new:
        with args.write_new.open('xb') as f:
            f.write(table)
    if table != (BASE / 'responses.csv').read_bytes():
        raise ValueError('Frozen responses differ from original scores')
    print('Verified 18 source files and regenerated all 144 response rows byte for byte.')
