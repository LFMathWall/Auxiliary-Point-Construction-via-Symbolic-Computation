"""Post-solve differential checks and independent sparse coordinate replay."""
import json
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT/'data'
RESULTS = ROOT/'results'
from verify import verify


def read(name):
    return json.loads((DATA/name).read_text())


def replay(row, record, answer):
    i, j, rot = record['line']
    def check(t, required=None):
        assert str(t) not in record['collisions']
        d = [i, j, 0 if rot else t.numerator, t.numerator if rot else 0, t.denominator]
        path = answer['path']
        pf = dict(d=d, path=path, weights=[row['k']]*(len(path)-1), bound=True)
        if required is not None:
            pf['required'] = required
        return verify(row, pf)
    if answer['t'] != 'all':
        return check(Q(answer['t']))
    # The identity has degree <=4. For a generic label choose one common
    # support per edge and check it at five distinct legal specializations.
    samples = [Q(k) for k in range(1, 20) if str(k) not in record['collisions']][:5]
    assert len(samples) == 5
    for t in samples:
        supports = check(t)
        try:
            for s in samples:
                check(s, supports)
        except AssertionError:
            continue
        return supports
    raise AssertionError('no common support')


def main():
    rows = {r['id']: r for r in read('tasks.json')}
    prior = read('lines.json') + list(map(json.loads, (DATA/'extra_lines.jsonl').read_text().splitlines()))
    reference = {(v['id'], tuple(v['line'])): v for v in prior}
    assert len(reference) == len(prior)
    grid = read('proofs.json')
    seen = set()
    seen_ids = set()
    positive = set()
    counts = Counter()
    witnesses = []
    for res in map(json.loads, (RESULTS/'results.jsonl').read_text().splitlines()):
        name = res['id']
        assert name not in seen_ids and not res['already']
        seen_ids.add(name)
        actual = set()
        for r in res['records']:
            key = (name, tuple(r['line']))
            assert key not in seen
            seen.add(key)
            v = reference[key]
            assert set(v['collisions']) == set(r['collisions']), key
            got = {p['t'] for p in r['proofs'] if isinstance(p['t'], str)}
            expected = {'all'} if v['all'] else set(v['solutions'])
            assert got == expected, (key, expected, got)
            i, j, rot = r['line']
            for k in ((-4,-2,-1,1,2,4) if rot else (1,-2,4,-1,3)):
                t = str(Q(k, 2))
                if t in r['collisions']:
                    continue
                counts['legal_grid'] += 1
                if 'all' in got or t in got:
                    actual.add((i, j, 0 if rot else k, k if rot else 0))
            for proof in r['proofs']:
                assert isinstance(proof['t'], str), ('quadratic requires field replay', key)
                supports = replay(rows[name], r, proof)
                counts['families' if proof['t']=='all' else 'finite'] += 1
                counts['replayed_edges'] += len(supports)
                witnesses.append(dict(id=name, line=r['line'], **proof, defs=supports,
                                      collisions=r['collisions']))
                positive.add(name)
        assert actual == {tuple(p['d']) for p in grid[name]}, name
        counts['grid_hits'] += len(actual)
    assert seen == set(reference) and seen_ids == set(rows)
    counts.update(tasks=len(rows), templates=len(seen), solved=len(positive))
    print(dict(counts))
    (RESULTS/'certificates.json').write_text(json.dumps(witnesses, indent=1)+'\n')


if __name__ == '__main__':
    main()
