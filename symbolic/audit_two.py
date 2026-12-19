"""Use only template anchors and rotation flags from the old programs.
Reference parameters and paths are compared after solving each template.
"""
from collections import defaultdict
from fractions import Fraction
import json
from two import ROOT, solve


def evaluate():
    rows = {r['id']:r for file in ('data/tasks.json', 'data/two/fresh.json')
            for r in json.loads((ROOT/file).read_text())}
    cases = defaultdict(list)
    for file in ('data/two/proofs.json', 'data/two/test_proofs.json'):
        for item in json.loads((ROOT/file).read_text()):
            name = item['id']
            if rows[name]['mode'] == 'perp':
                templates = tuple((i,j,int(b!=0)) for i,j,a,b in item['program'])
                cases[name,templates].append(item)
    results = []
    count = hits = restricted = 0
    for (name,templates), items in cases.items():
        r = solve(rows[name],templates)
        answers = [p['parameters'] for p in r['proofs']]
        r['reference'] = []
        for item in items:
            params = [str(Fraction(a or b,2)) for i,j,a,b in item['program']]
            same_den = all(s is None or s[1]==item['path'][0][1] for s in item['path'])
            count += 1
            restricted += same_den
            hits += params in answers
            assert not same_den or params in answers, (name,templates)
            r['reference'].append(dict(parameters=params,same_denominator=same_den,
                                       recovered=params in answers))
        results.append(r)
    print('distinct templates',len(cases),'nonempty',sum(bool(r['solution']) for r in results),
          'programs',count,'same denominator',restricted,'recovered',hits)
    (ROOT/'symbolic/two_results.json').write_text(json.dumps(results,indent=1)+'\n')


if __name__ == '__main__':
    evaluate()
