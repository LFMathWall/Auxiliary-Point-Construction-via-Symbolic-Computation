"""Audit planar all-anchor batches against one-parameter references."""
import argparse
import json
from pathlib import Path

from affine import ROOT
from audit_plane import audit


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
        details = audit(result, rows[task_id], previous[task_id])
        details['solver_seconds'] = details.pop('seconds')
        details['search_wall_seconds'] = details.pop('wall_seconds')
        report.update(details)
        reports.append(report)
    counts = {}
    for report in reports:
        counts[report['status']] = counts.get(report['status'], 0) + 1
    audited = [report for report in reports if 'reference' in report]
    output = dict(tasks=summary['tasks'], audited=len(audited), status=counts,
                  matched=sum(not report['missing'] and not report['new_classes']
                              for report in audited),
                  missing_constructions=sum(len(report['missing']) for report in audited),
                  new_classes=sum(len(report['new_classes']) for report in audited),
                  verified_proofs=sum(report['verified_proofs'] for report in audited),
                  replayed_edges=sum(report['replayed_edges'] for report in audited),
                  records=reports)
    (args.output / 'audit.json').write_text(json.dumps(output, indent=1) + '\n')
    print(json.dumps({key: value for key, value in output.items() if key != 'records'}))
    return any(report.get('missing') for report in audited)


if __name__ == '__main__':
    raise SystemExit(main())
