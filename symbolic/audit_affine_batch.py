"""Audit a batch of sparse-affine results against fixed-template references."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

from affine import ROOT

sys.path.insert(0, str(ROOT / 'data'))
from replay import verify


def reference_constructions(record):
    expected = set()
    for template in record['records']:
        i, j, rotation = template['line']
        if rotation:
            continue
        for proof in template['proofs']:
            if proof['t'] == 'all' or not isinstance(proof['t'], str):
                continue
            value = Fraction(proof['t'])
            expected.add((i, j, value.numerator, 0, value.denominator))
    return expected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--tasks', type=Path, default=ROOT / 'data/tasks.json')
    args = parser.parse_args()
    summary = json.loads((args.output / 'summary.json').read_text())
    rows = {row['id']: row for row in json.loads(args.tasks.read_text())}
    previous = {}
    for line in (ROOT / 'symbolic/results.jsonl').read_text().splitlines():
        record = json.loads(line)
        previous[record['id']] = record
    reports = []
    for record in summary['records']:
        task_id = record['id']
        report = dict(record)
        if record['status'] not in ('completed', 'existing'):
            reports.append(report)
            continue
        result = json.loads((args.output / f'{task_id}.json').read_text())
        row = rows[task_id]
        actual = {tuple(proof['d']) for proof in result['proofs']}
        expected = reference_constructions(previous[task_id])
        replayed_edges = 0
        for proof in result['proofs']:
            certificate = dict(path=proof['path'], weights=list(map(len, proof['defs'])),
                               required=proof['defs'], d=proof['d'])
            verify(row, certificate)
            replayed_edges += len(proof['defs'])
        report.update(reference=len(expected), recovered=len(actual),
                      missing=sorted(expected-actual), extra=sorted(actual-expected),
                      replayed_edges=replayed_edges)
        reports.append(report)
    counts = {}
    for report in reports:
        counts[report['status']] = counts.get(report['status'], 0) + 1
    audited = [report for report in reports if 'reference' in report]
    output = dict(tasks=summary['tasks'], audited=len(audited), status=counts,
                  matched=sum(report['missing'] == [] and report['extra'] == []
                              for report in audited),
                  missing_constructions=sum(len(report['missing']) for report in audited),
                  new_constructions=sum(len(report['extra']) for report in audited),
                  verified_proofs=sum(report.get('proofs', 0) for report in audited),
                  replayed_edges=sum(report['replayed_edges'] for report in audited),
                  records=reports)
    (args.output / 'audit.json').write_text(json.dumps(output, indent=1) + '\n')
    print(json.dumps({key: value for key, value in output.items() if key != 'records'}))
    return any(report.get('missing') for report in audited)


if __name__ == '__main__':
    raise SystemExit(main())
