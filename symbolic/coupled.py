"""Search linearly coupled two-point families with exact symbolic propagation."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from two import ROOT, solve, u, v


def search(row, templates, ratios):
    results = []
    for ratio in ratios:
        result = solve(row, templates, (v-ratio*u,))
        result['ratio'] = ratio
        results.append(result)
        print('ratio', ratio, 'proofs', len(result['proofs']), flush=True)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT/'data/tasks.json')
    parser.add_argument('--id', default='p15')
    parser.add_argument('--first', type=int, nargs=3, default=(0,1,0))
    parser.add_argument('--second', type=int, nargs=3, default=(3,5,1))
    parser.add_argument('--ratio', type=int, nargs='+', default=list(range(-3,4)))
    parser.add_argument('--output', type=Path, default=ROOT/'symbolic/coupled_results.json')
    args = parser.parse_args()
    rows = json.loads(args.tasks.read_text())
    row = next((r for r in rows if r['id'] == args.id), None)
    if not row:
        parser.error('unknown task id')
    templates = (tuple(args.first), tuple(args.second))
    results = search(row, templates, args.ratio)
    args.output.write_text(json.dumps(results, indent=1)+'\n')
    hits = [(r['ratio'], tuple(p['parameters'])) for r in results for p in r['proofs']]
    if args.id == 'p15' and templates == ((0,1,0),(3,5,1)):
        previous = json.loads((ROOT/'symbolic/two_results.json').read_text())
        reference = next(r for r in previous
                         if r['id'] == 'p15' and r['templates'] == [[0,1,0],[3,5,1]])
        expected = tuple(reference['proofs'][0]['parameters'])
        expected_ratio = Fraction(expected[1])/Fraction(expected[0])
        assert set(hits) == {(expected_ratio, expected)}, (expected_ratio, expected, hits)
    print(dict(families=len(results), hits=len(hits),
               replayed_edges=sum(len(p['defs']) for r in results for p in r['proofs']),
               output=str(args.output)))


if __name__ == '__main__':
    main()
