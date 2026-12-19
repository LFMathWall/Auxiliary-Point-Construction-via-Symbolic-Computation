"""Differentially audit unified multi-point, angle, and circle regressions."""
from fractions import Fraction
import json

from affine import ROOT
from multi import replay_programs


def single_program(reference):
    i, j, rotation = reference['line']
    value = Fraction(reference['t'])
    return [i, j, 0 if rotation else value.numerator,
            value.numerator if rotation else 0, value.denominator]


def main():
    rows = {row['id']: row for row in json.loads((ROOT/'data/tasks.json').read_text())}
    certificates = json.loads((ROOT/'symbolic/certificates.json').read_text())
    two_results = json.loads((ROOT/'symbolic/two_results.json').read_text())
    references = {
        'a4': next(r for r in certificates
                   if r['id'] == 'a4' and r['line'] == [0, 1, 1] and r['t'] == '-1'),
        'c4': next(r for r in certificates
                   if r['id'] == 'c4' and r['line'] == [1, 3, 1] and r['t'] == '-1'),
        'c15': next(r for r in certificates
                    if r['id'] == 'c15' and r['line'] == [2, 8, 1] and r['t'] == '1/2'),
        'p15': next(r for r in two_results
                    if r['id'] == 'p15' and r['templates'] == [[0, 1, 0], [3, 5, 1]]),
    }
    filenames = {'a4': 'multi_a4.json', 'c4': 'multi_c4.json', 'p15': 'multi_p15.json'}
    reports = []
    for task_id, filename in filenames.items():
        result = json.loads((ROOT/'symbolic'/filename).read_text())
        reference = references[task_id]
        expected = (reference['proofs'][0] if task_id == 'p15' else reference)
        expected_programs = expected['program'] if task_id == 'p15' else [single_program(expected)]
        expected_parameters = expected['parameters'] if task_id == 'p15' else [expected['t']]
        assert len(result['proofs']) == 1
        proof = result['proofs'][0]
        assert proof['parameters'] == expected_parameters
        assert proof['programs'] == expected_programs
        assert proof['path'] == expected['path']
        assert proof['defs'] == expected['defs']
        assert replay_programs(rows[task_id], proof['programs'], proof['path'],
                               rows[task_id]['k']) == proof['defs']
        reports.append(dict(id=task_id, mode=result['mode'], variant='fixed',
                            templates=result['templates'],
                            parameters=proof['parameters'], replayed_edges=len(proof['defs']),
                            seconds=result['seconds'],
                            unresolved_branches=result['unresolved_branches']))
    planar_reports = []
    planar_parameters = {'a4': ['0', '-1'], 'c4': ['0', '-1'],
                         'p15': ['1/2', '0', '0', '-1']}
    for task_id in ('a4', 'c4', 'p15'):
        result = json.loads((ROOT/'symbolic'/f'multi_{task_id}_plane.json').read_text())
        reference = references[task_id]
        expected = reference['proofs'][0] if task_id == 'p15' else reference
        expected_programs = expected['program'] if task_id == 'p15' else [single_program(expected)]
        assert len(result['proofs']) == 1
        proof = result['proofs'][0]
        assert proof['parameters'] == planar_parameters[task_id]
        assert proof['programs'] == expected_programs
        assert proof['path'] == expected['path']
        assert proof['defs'] == expected['defs']
        assert replay_programs(rows[task_id], proof['programs'], proof['path'],
                               rows[task_id]['k']) == proof['defs']
        planar_reports.append(dict(id=task_id, mode=result['mode'], variant='plane',
                                   templates=result['templates'],
                                   parameters=proof['parameters'],
                                   replayed_edges=len(proof['defs']), seconds=result['seconds'],
                                   unresolved_branches=result['unresolved_branches']))
    reports += planar_reports
    external_specs = {
        'ba37': ('data/external/blind/fresh.json', 'data/external/blind/new_examples.json',
                 'data/external/blind/rebound.json', [[2, 7, 'rot'], [5, 9, 'line']]),
        'hc19': ('data/external/fresh.json', 'data/external/new_examples.json',
                 'data/external/rebound.json', [[1, 7, 'rot'], [3, 9, 'line']]),
    }
    external_reports = []
    for task_id, (task_file, example_file, rebound_file, templates) in external_specs.items():
        row = next(r for r in json.loads((ROOT/task_file).read_text()) if r['id'] == task_id)
        expected = json.loads((ROOT/example_file).read_text())[task_id]
        expected_programs = json.loads((ROOT/rebound_file).read_text())[task_id]['program']
        result = json.loads((ROOT/'symbolic'/f'multi_{task_id}.json').read_text())
        assert result['templates'] == templates and len(result['proofs']) == 1
        proof = result['proofs'][0]
        assert proof['parameters'] == expected['recovered']
        assert proof['programs'] == expected_programs
        assert proof['path'] == expected['path']
        assert proof['defs'] == expected['defs']
        assert replay_programs(row, proof['programs'], proof['path'], row['k']) == proof['defs']
        external_reports.append(dict(id=task_id, mode=result['mode'], variant='sequential',
                                     templates=result['templates'],
                                     parameters=proof['parameters'],
                                     replayed_edges=len(proof['defs']), seconds=result['seconds'],
                                     unresolved_branches=result['unresolved_branches']))
    reports += external_reports
    alternative_reports = []
    task_id = 'c15'
    result = json.loads((ROOT/'symbolic/multi_c15.json').read_text())
    expected = references[task_id]
    expected_programs = [single_program(expected)]
    assert len(result['proofs']) == 1
    proof = result['proofs'][0]
    assert proof['parameters'] == [expected['t']]
    assert proof['programs'] == expected_programs
    assert replay_programs(rows[task_id], proof['programs'], proof['path'],
                           rows[task_id]['k']) == proof['defs']
    path_match = proof['path'] == expected['path']
    defs_match = proof['defs'] == expected['defs']
    alternative_reports.append(dict(id=task_id, mode=result['mode'], variant='recovered',
                                    templates=result['templates'], parameters=proof['parameters'],
                                    path_match=path_match, defs_match=defs_match,
                                    exact_match=path_match and defs_match,
                                    replayed_edges=len(proof['defs']), seconds=result['seconds'],
                                    unresolved_branches=result['unresolved_branches']))
    all_reports = reports + alternative_reports
    output = dict(cases=len(all_reports), fixed_cases=3, planar_cases=len(planar_reports),
                  sequential_external_cases=len(external_reports),
                  additional_recovery_cases=len(alternative_reports),
                  exact_matches=len(reports)+sum(r['exact_match'] for r in alternative_reports),
                  replayed_edges=sum(r['replayed_edges'] for r in all_reports),
                  records=all_reports)
    singular = json.loads((ROOT/'symbolic/multi_p15.json').read_text())
    sympy = json.loads((ROOT/'symbolic/multi_p15_sympy.json').read_text())
    key = lambda result: [(p['parameters'], p['programs'], p['path'], p['defs'])
                          for p in result['proofs']]
    output['p15_backend_differential'] = dict(
        same_proofs=key(singular) == key(sympy),
        singular_seconds=singular['seconds'], sympy_seconds=sympy['seconds'],
        singular_unresolved=singular['unresolved_branches'],
        sympy_unresolved=sympy['unresolved_branches'])
    assert output['p15_backend_differential']['same_proofs']
    (ROOT/'symbolic/multi_audit.json').write_text(json.dumps(output, indent=1)+'\n')
    print(json.dumps(output, indent=1))


if __name__ == '__main__':
    main()
