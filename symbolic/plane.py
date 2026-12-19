"""Two-real-parameter planar auxiliary point with symbolic proof-path propagation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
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

u, v = sp.symbols('u v', real=True)


def build_points(row, anchors):
    old_count = 3 + len(row['ds'])
    dim = 2 * old_count - 1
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
    i, j = anchors
    z = [sp.expand(p + (u + sp.I * v) * (q - p))
         for p, q in zip(x[i], x[j])]
    z[-2:] = [sp.S.One, sp.I]
    x.append(z)
    return x


def construction_program(solution, anchors):
    if not all(value.is_Rational for value in solution):
        return None
    a, b = solution
    denominator = sp.ilcm(a.q, b.q)
    return [*anchors, int(a * denominator), int(b * denominator), int(denominator)]


def solve(row, anchors, ring_class=Ring, verbose=False):
    started = perf_counter()

    def stage(message):
        if verbose:
            print(f'{perf_counter()-started:.3f}s {message}', file=sys.stderr, flush=True)

    if row['mode'] != 'perp' or row['goal'][1] is not None:
        raise ValueError('expected a perpendicularity task')
    old_count = 3 + len(row['ds'])
    i, j = anchors
    if not (0 <= i < old_count and 0 <= j < old_count and i != j):
        raise ValueError('expected distinct old-point anchors')
    ring = ring_class(u, v)
    x = build_points(row, anchors)
    start, den = map(tuple, row['goal'][0])
    lines = {s: [a - b for a, b in zip(x[s[0]], x[s[1]])]
             for s in combinations(range(len(x)), 2)}
    norm = {s: sp.expand(sum(z * sp.conjugate(z) for z in vec[:3]))
            for s, vec in lines.items()}
    viable = {}
    angles = {(a, b) for a in lines for b in lines if a != b}
    angles.add((start, den))
    for angle in sorted(angles, key=str):
        eq = constraints(lines[angle[0]][:3], lines[angle[1]][:3], True)
        label = ring.label(eq)
        if label != ring.empty:
            viable[angle] = label
    viable[None] = ring.all
    stage(f'viable vertices {len(viable)}')
    graph = {a: {} for a in viable}
    edge = compiler(lines, row['k'], ring)
    supports = list(combinations(range(3, len(x)), row['k']))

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
        label = terminal(b if a is None else a, common) if a is None or b is None else edge(a, b, common)
        if label != ring.empty:
            link(graph, a, b, label, ring.empty)
    stage(f'direct edges {sum(map(len, graph.values()))//2}')
    ans = reachable(graph, (start, den), ring.all, ring.empty)[None]
    other = horn({(start, den): ring.all},
                 [([a], b, guard) for a in graph for b, guard in graph[a].items()],
                 ring.empty).get(None, ring.empty)
    if ans != other:
        for a, b in ((ans, other), (other, ans)):
            for basis, _ in b.branches or [(sp.S.One, 1)]:
                for polynomial in basis:
                    assert (a & ring.label(nonzero=[polynomial])) == ring.empty
    stage('propagation complete')
    report = dict(id=row['id'], kind='plane', anchors=list(anchors),
                  backend=ring_class.__name__, parameters=['u', 'v'],
                  construction='P = Xi + (u + i*v)*(Xj-Xi)',
                  vertices=len(graph), edges=sum(map(len, graph.values())) // 2,
                  closed=[], proofs=[])
    for basis, guard in sorted(ans.branches, key=str):
        report['closed'].append(dict(zero=list(map(str, basis)), nonzero=str(guard)))
    seen = set()
    for basis, _ in sorted(ans.branches, key=str):
        if not ring.gb(frozenset(basis)).is_zero_dimensional:
            continue
        for solution in sp.solve_poly_system(basis, u, v) or []:
            program = construction_program(solution, anchors)
            if program is None:
                continue
            point = dict(zip((u, v), solution))
            if any(sp.simplify(p.subs(point)).is_zero is not False for p in norm.values()):
                continue
            path = witness(graph, (start, den), None,
                           lambda label: label.contains(point))
            certificate = dict(
                path=[[list(line) for line in vertex] if vertex is not None else None
                      for vertex in path],
                weights=[row['k']] * (len(path) - 1), bound=True, d=program)
            definitions = verify(row, certificate)
            key = (tuple(program), tuple(definitions), str(certificate['path']))
            if key in seen:
                continue
            seen.add(key)
            report['proofs'].append(dict(parameters=list(map(str, solution)), d=program,
                                         path=certificate['path'], defs=definitions))
    report['seconds'] = round(perf_counter()-started, 3)
    stage(f'proofs {len(report["proofs"])}')
    return report


def _solve_anchor(job):
    row, anchors, ring_class, verbose = job
    return solve(row, anchors, ring_class, verbose)


def search(row, ring_class=Ring, verbose=False, anchors=None, jobs=1):
    started = perf_counter()
    old_count = 3 + len(row['ds'])
    if anchors is None:
        anchors = [(i, j) for i in range(old_count) for j in range(old_count) if i != j]
    work = [(row, anchor, ring_class, verbose) for anchor in anchors]
    if jobs > 1:
        with ProcessPoolExecutor(jobs) as pool:
            records = list(pool.map(_solve_anchor, work))
    else:
        records = list(map(_solve_anchor, work))
    return dict(id=row['id'], kind='plane', parameters=['u', 'v'],
                construction='P = Xi + (u + i*v)*(Xj-Xi)',
                records=records, proofs=sum(len(r['proofs']) for r in records),
                seconds=round(sum(r['seconds'] for r in records), 3),
                wall_seconds=round(perf_counter()-started, 3))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT / 'data/tasks.json')
    parser.add_argument('--id', default='p4')
    parser.add_argument('--anchors', type=int, nargs=2)
    parser.add_argument('--engine', choices=('sympy', 'singular', 'maple'), default='sympy')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--verbose', action='store_true')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('jobs must be positive')
    row = next((r for r in json.loads(args.tasks.read_text()) if r['id'] == args.id), None)
    if not row:
        parser.error('unknown task id')
    ring_class = Ring
    if args.engine == 'singular':
        from singular_backend import SingularRing
        ring_class = SingularRing
    elif args.engine == 'maple':
        from maple_backend import MapleRing
        ring_class = MapleRing
    print(json.dumps(search(row, ring_class, args.verbose,
                            [tuple(args.anchors)] if args.anchors else None,
                            args.jobs), indent=1))
