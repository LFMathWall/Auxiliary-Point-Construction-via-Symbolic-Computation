"""Compare anchor-free p4 recovery with the fixed-template reference."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'data'))
from replay import verify


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('result', type=Path)
    args = parser.parse_args()
    result = json.loads(args.result.read_text())
    assert result['id'] == 'p4'
    rows = json.loads((ROOT / 'data/tasks.json').read_text())
    row = next(row for row in rows if row['id'] == 'p4')
    previous = next(
        json.loads(line) for line in (ROOT / 'symbolic/results.jsonl').read_text().splitlines()
        if json.loads(line)['id'] == 'p4'
    )
    expected = set()
    for record in previous['records']:
        i, j, rotation = record['line']
        if rotation:
            continue
        for proof in record['proofs']:
            if proof['t'] == 'all' or not isinstance(proof['t'], str):
                continue
            value = Fraction(proof['t'])
            expected.add((i, j, value.numerator, 0, value.denominator))
    actual = {tuple(proof['d']) for proof in result['proofs']}
    edges = 0
    for proof in result['proofs']:
        certificate = dict(path=proof['path'], weights=list(map(len, proof['defs'])),
                           required=proof['defs'], d=proof['d'])
        verify(row, certificate)
        edges += len(proof['defs'])
    assert actual == expected, (expected, actual)
    print(dict(reference= len(expected), recovered=len(actual), replayed_edges=edges))


if __name__ == '__main__':
    main()
