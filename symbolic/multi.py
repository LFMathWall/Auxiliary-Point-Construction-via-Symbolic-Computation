"""Sequential multi-point templates with joint symbolic angle-path propagation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, product
import json
from pathlib import Path
import sys
from time import perf_counter

import sympy as sp

from affine import ROOT, compiler
from ideals import Ring
from propagate import horn, link, reachable, witness
from two import constraints

from replay import verify


def template_variables(templates):
    variables = []
    for n, (_, _, kind) in enumerate(templates):
        if kind == 'plane':
            variables.extend(sp.symbols(f'u{n} v{n}', real=True))
        elif kind in ('line', 'rot'):
            variables.append(sp.Symbol(f't{n}', real=True))
        else:
            raise ValueError('unknown template kind')
    return tuple(variables)


def point_expression(x, template, variables):
    i, j, kind = template
    if kind == 'line':
        coefficient = variables[0]
    elif kind == 'rot':
        coefficient = sp.I * variables[0]
    else:
        coefficient = variables[0] + sp.I * variables[1]
    return [sp.expand(p + coefficient * (q - p))
            for p, q in zip(x[i], x[j])]


def build_points(row, templates):
    old_count = 3 + len(row['ds'])
    variables = template_variables(templates)
    dim = 2 * (old_count + len(templates)) - 3
    x = [[sp.S.Zero] * dim for _ in range(3)]
    x[1][0] = x[2][1] = sp.S.One
    x[2][2] = sp.I
    for i, j, a, b in row['ds']:
        if j == -1:
            z = list(map(sp.conjugate, x[i]))
        elif j == -2:
            z = [p + q - r for p, q, r in zip(x[i], x[a], x[b])]
        else:
            z = [sp.expand(p + (a + sp.I * b) * (q - p) / 2)
                 for p, q in zip(x[i], x[j])]
        h = 2 * len(x) - 3
        z[h:h + 2] = [sp.S.One, sp.I]
        x.append(z)
    offset = 0
    for template in templates:
        count = 2 if template[2] == 'plane' else 1
        z = point_expression(x, template, variables[offset:offset+count])
        h = 2 * len(x) - 3
        z[h:h + 2] = [sp.S.One, sp.I]
        x.append(z)
        offset += count
    return x, variables


def angle_equations(lines, angle, source, mode):
    a, b = map(tuple, angle)
    if mode == 'perp':
        return tuple(constraints(lines[a][:3], lines[b][:3], True))
    s, t = source
    forms = [lines[a][:3], list(map(sp.conjugate, lines[b][:3])),
             list(map(sp.conjugate, lines[s][:3])), lines[t][:3]]
    coefficients = {(): sp.S.One}
    for form in forms:
        following = {}
        for monomial, value in coefficients.items():
            for index, coefficient in enumerate(form):
                if not coefficient:
                    continue
                key = tuple(sorted(monomial + (index,)))
                following[key] = sp.expand(following.get(key, sp.S.Zero)
                                           + value * coefficient)
        coefficients = following
    return tuple(filter(None, (sp.expand(value).as_real_imag()[1].expand()
                               for value in coefficients.values())))


def circle_nondegenerate(row, lines, point):
    goal = row['goal']
    points = set(sum(goal[0] + goal[1], []))
    if len(points) != 4:
        raise ValueError('circle goal must name four points')
    for i, j, k in combinations(sorted(points), 3):
        eq = constraints(lines[i, j][:3], lines[i, k][:3], False)
        if not any(sp.simplify(p.subs(point)).is_zero is False for p in eq):
            return False
    return True


def construction_programs(templates, solution):
    if not all(value.is_Rational for value in solution):
        return None
    programs = []
    offset = 0
    for i, j, kind in templates:
        if kind == 'plane':
            a, b = solution[offset:offset+2]
            offset += 2
        elif kind == 'line':
            a, b = solution[offset], sp.S.Zero
            offset += 1
        else:
            a, b = sp.S.Zero, solution[offset]
            offset += 1
        denominator = sp.ilcm(a.q, b.q)
        programs.append([i, j, int(a * denominator), int(b * denominator),
                         int(denominator)])
    return programs


def replay_programs(row, programs, path, k):
    augmented = row
    for program in programs[:-1]:
        augmented = dict(augmented, ds=augmented['ds'] + [program])
    certificate = dict(
        path=[[list(line) for line in vertex] if vertex is not None else None
              for vertex in path],
        weights=[k] * (len(path) - 1), bound=True, d=programs[-1])
    return verify(augmented, certificate)


def zero_dimensional_bases(ring, basis):
    pending = [tuple(basis)]
    seen = set()
    solved = []
    unresolved = []
    while pending:
        groebner = ring.gb(frozenset(pending.pop()))
        key = frozenset(groebner)
        if key in seen:
            continue
        seen.add(key)
        if groebner.is_zero_dimensional:
            solved.append(tuple(groebner))
            continue
        split = False
        for polynomial in groebner:
            factors = sp.factor_list(polynomial, *ring.vars)[1]
            if len(factors) < 2 and all(exponent == 1 for _, exponent in factors):
                continue
            for factor, _ in factors:
                if groebner.reduce(factor)[1]:
                    pending.append(tuple(groebner) + (factor,))
            split = True
            break
        if not split:
            unresolved.append(tuple(groebner))
    return solved, unresolved


def solve(row, templates, ring_class=Ring, verbose=False, relations=(), through_new=False,
          construction=None):
    started = perf_counter()

    def stage(message):
        if verbose:
            print(f'{perf_counter()-started:.3f}s {message}', file=sys.stderr, flush=True)

    if row['mode'] not in ('perp', 'angle', 'circle'):
        raise ValueError('unknown goal mode')
    if (row['mode'] == 'perp') != (row['goal'][1] is None):
        raise ValueError('inconsistent goal mode')
    old_count = 3 + len(row['ds'])
    if construction is None:
        for n, (i, j, _) in enumerate(templates):
            if not (0 <= i < old_count+n and 0 <= j < old_count+n and i != j):
                raise ValueError('anchors must be distinct and precede the new point')
        x, variables = build_points(row, templates)
        equations = ()
        program_builder = lambda solution: construction_programs(templates, solution)
        kind = 'multi'
    else:
        x = construction['x']
        variables = construction['variables']
        equations = tuple(construction.get('equations', ()))
        program_builder = construction['programs']
        kind = construction.get('kind', 'multi')
    ring = ring_class(*variables)
    domain = ring.label(tuple(relations) + equations)
    lines = {s: [a - b for a, b in zip(x[s[0]], x[s[1]])]
             for s in combinations(range(len(x)), 2)}
    norm = {s: sp.expand(sum(z * sp.conjugate(z) for z in vec[:3]))
            for s, vec in lines.items()}
    source = tuple(map(tuple, row['goal'][0]))
    target = None if row['goal'][1] is None else tuple(map(tuple, row['goal'][1]))
    viable = {}
    angles = {(a, b) for a in lines for b in lines if a != b}
    angles.add(source)
    if target is not None:
        angles.add(target)
    for angle in sorted(angles, key=str):
        eq = angle_equations(lines, angle, source, row['mode'])
        label = domain & ring.label(eq)
        if label != ring.empty:
            viable[angle] = label
    if source not in viable or (target is not None and target not in viable):
        raise ValueError('source and target must belong to one formal angle class')
    viable[None] = domain
    stage(f'viable vertices {len(viable)}')
    graph = {a: {} for a in viable}
    edge = compiler(lines, row['k'], ring)
    supports = list(combinations(range(3, len(x)), min(row['k'], len(x)-3)))

    def terminal(angle, guard):
        eq = constraints(lines[angle[0]], lines[angle[1]], True)
        out = ring.empty
        emitted = set()
        for support in supports:
            selected = frozenset(support)
            key = frozenset(p for p, blocks in eq.items()
                            if any(not (blocks_for_term & selected)
                                   for blocks_for_term in blocks))
            if key in emitted:
                continue
            emitted.add(key)
            if any(not p.free_symbols for p in key):
                continue
            out |= guard & ring.label(key)
            if out == guard:
                break
        return out

    for a, b in combinations(viable, 2):
        common = viable[a] & viable[b]
        if common == ring.empty:
            continue
        if a is None or b is None:
            label = terminal(b if a is None else a, common)
        else:
            label = edge(a, b, common)
        if label != ring.empty:
            link(graph, a, b, label, ring.empty)
    stage(f'direct edges {sum(map(len, graph.values()))//2}')

    def uses_new(angle):
        return (angle is not None and
                any(index >= old_count for line in angle for index in line))

    if through_new:
        state_graph = {(angle, used): {} for angle in graph for used in (False, True)}
        for angle, edges in graph.items():
            for following, guard in edges.items():
                for used in (False, True):
                    state = (angle, used)
                    next_state = (following, used or uses_new(following))
                    state_graph[state][next_state] = (
                        state_graph[state].get(next_state, ring.empty) | guard)
        witness_graph = state_graph
        witness_source = (source, uses_new(source))
        witness_target = (target, True)
    else:
        witness_graph = graph
        witness_source = source
        witness_target = target
    ans = reachable(witness_graph, witness_source, domain, ring.empty).get(
        witness_target, ring.empty)
    other = horn({witness_source: domain},
                 [([a], b, guard) for a in witness_graph
                  for b, guard in witness_graph[a].items()],
                 ring.empty).get(witness_target, ring.empty)
    if ans != other:
        for a, b in ((ans, other), (other, ans)):
            for basis, _ in b.branches or [(sp.S.One, 1)]:
                for polynomial in basis:
                    assert (a & ring.label(nonzero=[polynomial])) == ring.empty
    stage('propagation complete')
    report = dict(id=row['id'], mode=row['mode'], kind=kind,
                  templates=[list(template) for template in templates],
                  backend=ring_class.__name__, parameters=list(map(str, variables)),
                  relations=list(map(str, relations)),
                  construction_equations=list(map(str, equations)),
                  construction_support=(None if construction is None
                                        else construction.get('support')), through_new=through_new,
                  vertices=len(graph), edges=sum(map(len, graph.values())) // 2,
                  proof_completeness=('zero-dimensional ideals found by exact factor splitting; '
                                      'unresolved positive-dimensional branches may hide further isolated points'),
                  closed=[], proofs=[], unresolved_branches=0)
    for basis, guard in sorted(ans.branches, key=str):
        report['closed'].append(dict(zero=list(map(str, basis)), nonzero=str(guard)))
    seen = set()
    unresolved = []
    for basis, _ in sorted(ans.branches, key=str):
        bases, skipped = zero_dimensional_bases(ring, basis)
        unresolved.extend(skipped)
        for zero_basis in bases:
            for solution in sp.solve_poly_system(zero_basis, *variables) or []:
                programs = program_builder(solution)
                if programs is None:
                    continue
                point = dict(zip(variables, solution))
                if not ans.contains(point):
                    continue
                if any(sp.simplify(p.subs(point)).is_zero is not False for p in norm.values()):
                    continue
                if row['mode'] == 'circle' and not circle_nondegenerate(row, lines, point):
                    continue
                state_path = witness(witness_graph, witness_source, witness_target,
                                     lambda label: label.contains(point))
                path = [angle for angle, _ in state_path] if through_new else state_path
                definitions = replay_programs(row, programs, path, row['k'])
                key = (tuple(map(tuple, programs)), tuple(definitions), str(path))
                if key in seen:
                    continue
                seen.add(key)
                report['proofs'].append(dict(parameters=list(map(str, solution)),
                                             programs=programs, path=certificate_path(path),
                                             defs=definitions))
    report['unresolved_branches'] = len(unresolved)
    report['seconds'] = round(perf_counter()-started, 3)
    stage(f'proofs {len(report["proofs"])}')
    if hasattr(ring, 'close'):
        ring.close()
    return report


def _solve_templates(job):
    row, templates, ring_class, verbose, through_new = job
    try:
        return solve(row, templates, ring_class, verbose, through_new=through_new)
    except ValueError as error:
        if str(error) != 'source and target must belong to one formal angle class':
            raise
        return dict(id=row['id'], mode=row['mode'], kind='multi',
                    templates=[list(template) for template in templates],
                    backend=ring_class.__name__, through_new=through_new,
                    proofs=[], seconds=0, skipped=str(error))


def search(row, templates, ring_class=Ring, verbose=False, jobs=1, through_new=False):
    started = perf_counter()
    old_count = 3 + len(row['ds'])
    choices = []
    for n, (i, j, kind) in enumerate(templates):
        if kind not in ('line', 'rot', 'plane'):
            raise ValueError('unknown template kind')
        first = range(old_count+n) if i is None else [i]
        second = range(old_count+n) if j is None else [j]
        anchors = [(a, b) for a in first for b in second
                   if 0 <= a < old_count+n and 0 <= b < old_count+n and a != b]
        if not anchors:
            raise ValueError('anchors must be distinct and precede the new point')
        choices.append(anchors)
    work = [(row, [(a, b, templates[n][2])
                   for n, (a, b) in enumerate(anchors)], ring_class, verbose, through_new)
            for anchors in product(*choices)]
    if jobs > 1:
        options = {'max_tasks_per_child': 1} if sys.version_info >= (3, 11) else {}
        with ProcessPoolExecutor(jobs, **options) as pool:
            records = list(pool.map(_solve_templates, work))
    else:
        records = list(map(_solve_templates, work))
    return dict(id=row['id'], mode=row['mode'], kind='multi',
                backend=ring_class.__name__, through_new=through_new,
                template_kinds=[template[2] for template in templates],
                records=records, templates=len(records),
                proofs=sum(len(record['proofs']) for record in records),
                skipped=sum('skipped' in record for record in records),
                seconds=round(sum(record['seconds'] for record in records), 3),
                wall_seconds=round(perf_counter()-started, 3))


def certificate_path(path):
    return [[list(line) for line in vertex] if vertex is not None else None
            for vertex in path]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT / 'data/tasks.json')
    parser.add_argument('--id', required=True)
    parser.add_argument('--point', nargs=3, action='append', required=True,
                        metavar=('I', 'J', 'KIND'))
    parser.add_argument('--engine', choices=('sympy', 'singular', 'maple'), default='sympy')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--verbose', action='store_true')
    parser.add_argument('--through-new', action='store_true',
                        help='require a proof path to name a newly constructed point')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('jobs must be positive')
    row = next((r for r in json.loads(args.tasks.read_text()) if r['id'] == args.id), None)
    if not row:
        parser.error('unknown task id')
    templates = [(None if i == 'auto' else int(i),
                  None if j == 'auto' else int(j), kind)
                 for i, j, kind in args.point]
    ring_class = Ring
    if args.engine == 'singular':
        from singular_backend import SingularRing
        ring_class = SingularRing
    elif args.engine == 'maple':
        from maple_backend import MapleRing
        ring_class = MapleRing
    automatic = any(i is None or j is None for i, j, _ in templates)
    result = (search(row, templates, ring_class, args.verbose, args.jobs, args.through_new)
              if automatic else solve(row, templates, ring_class, args.verbose,
                                      through_new=args.through_new))
    print(json.dumps(result, indent=1))
