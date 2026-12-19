"""Replay planar-template proofs and compare with one-parameter references."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import sys

from affine import ROOT

sys.path.insert(0, str(ROOT / 'data'))
from replay import verify


def reference_constructions(record):
    expected = set()
    for template in record['records']:
        i, j, rotation = template['line']
        for proof in template['proofs']:
            if proof['t'] == 'all' or not isinstance(proof['t'], str):
                continue
            value = Fraction(proof['t'])
            coefficients = (0, value.numerator) if rotation else (value.numerator, 0)
            expected.add((i, j, *coefficients, value.denominator))
    return expected


def reverse_construction(program):
    i, j, a, b, denominator = program
    u = Fraction(denominator-a, denominator)
    v = Fraction(-b, denominator)
    common = math.lcm(u.denominator, v.denominator)
    return j, i, int(u*common), int(v*common), common


def reversal_class(program):
    program = tuple(program)
    return min(program, reverse_construction(program))


def audit(result, row, reference):
    expected = reference_constructions(reference)
    if result['kind'] == 'plane':
        proofs = [dict(proof, anchors=record['anchors'])
                  for record in result['records'] for proof in record['proofs']]
    else:
        assert result['kind'] == 'multi'
        assert all(len(record['templates']) == 1 for record in result['records'])
        proofs = [dict(proof, anchors=record['templates'][0][:2])
                  for record in result['records'] for proof in record['proofs']]
    actual = {tuple(proof['d'] if result['kind'] == 'plane' else proof['programs'][0])
              for proof in proofs}
    replayed_edges = 0
    for proof in proofs:
        program = proof['d'] if result['kind'] == 'plane' else proof['programs'][0]
        assert program[:2] == proof['anchors']
        if result['kind'] == 'plane':
            certificate = dict(path=proof['path'], weights=list(map(len, proof['defs'])),
                               required=proof['defs'], d=program)
            verify(row, certificate)
        else:
            from multi import replay_programs
            assert replay_programs(row, proof['programs'], proof['path'], row['k']) == proof['defs']
        replayed_edges += len(proof['defs'])
    expected_classes = {reversal_class(program) for program in expected}
    actual_classes = {reversal_class(program) for program in actual}
    extra = actual-expected
    return dict(id=result['id'], templates=len(result['records']),
                successful_templates=sum(bool(record['proofs']) for record in result['records']),
                reference=len(expected), recovered=len(actual),
                missing=sorted(expected-actual), extra=sorted(extra),
                equivalent_extra=sorted(program for program in extra
                                        if reversal_class(program) in expected_classes),
                reversal_classes=len(actual_classes),
                new_classes=sorted(actual_classes-expected_classes),
                verified_proofs=len(proofs), replayed_edges=replayed_edges,
                seconds=result.get('seconds'), wall_seconds=result.get('wall_seconds'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('result', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = json.loads(args.result.read_text())
    rows = json.loads((ROOT / 'data/tasks.json').read_text())
    row = next(row for row in rows if row['id'] == result['id'])
    reference = next(json.loads(line) for line in
                     (ROOT / 'symbolic/results.jsonl').read_text().splitlines()
                     if json.loads(line)['id'] == result['id'])
    report = audit(result, row, reference)
    text = json.dumps(report, indent=1) + '\n'
    if args.output:
        args.output.write_text(text)
    print(text, end='')
    raise SystemExit(bool(report['missing']))
