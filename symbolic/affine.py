"""Recover sparse affine auxiliary points without prescribing their anchors."""
import argparse
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
import sys
from time import perf_counter

import sympy as sp

from geometry import MATCH
from ideals import Ring
from propagate import horn, link, reachable, witness
from two import constraints

ROOT = Path(__file__).resolve().parent.parent
from replay import verify


def construction_equations(variables):
    return [sum(variables) - 1] + [
        a * b * c for a, b, c in combinations(variables, 3)
    ]


def build_points(row, variables):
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
    z = [sp.expand(sum(variables[j] * x[j][col] for j in range(old_count)))
         for col in range(dim)]
    h = 2 * old_count - 3
    z[h:h + 2] = [sp.S.One, sp.I]
    x.append(z)
    return x


def affine_program(solution):
    support = [i for i, value in enumerate(solution) if value]
    if len(support) != 2:
        return None
    i, j = support
    t = solution[j]
    if not t.is_Rational:
        return None
    return dict(anchors=[i, j], coefficients=[str(solution[i]), str(t)],
                d=[i, j, int(t.p), 0, int(t.q)])


def real_equations(polynomial):
    real, imaginary = sp.expand(polynomial).as_real_imag()
    return tuple(z for z in map(sp.expand, (real, imaginary)) if z)


def at_most_k_fail(ring, conditions, k):
    dp = [ring.all] * (k + 1)
    for condition in conditions:
        if condition == ring.all:
            continue
        for j in range(k, 0, -1):
            dp[j] = dp[j - 1] | (dp[j] & condition)
        dp[0] &= condition
        if dp[k] == ring.empty:
            break
    return dp[k]


def compiler(forms, k, ring):
    @lru_cache(None)
    def pair(a, b, flip):
        x, y = forms[a], forms[b]
        if flip:
            y = list(map(sp.conjugate, y))

        def minor(i, j):
            return sp.expand(x[i] * y[j] - x[j] * y[i])

        base = ring.all
        for i, j in ((0, 1), (0, 2), (1, 2)):
            base &= ring.label(real_equations(minor(i, j)))
        blocks = []
        for j in range(3, len(x), 2):
            ok = base
            for i in range(3):
                ok &= ring.label(real_equations(minor(i, j)))
                ok &= ring.label(real_equations(minor(i, j + 1)))
            blocks.append(ok)
        return base, blocks

    def compile_edge(q, r, guard):
        factors = []
        for vertex, reverse in ((q, False), (r, True)):
            factors.extend([(vertex[0], reverse), (vertex[1], not reverse)])
        out = ring.empty
        for matching in MATCH[len(factors)]:
            label = guard
            masks = []
            for i, j in matching:
                a, flip_a = factors[i]
                b, flip_b = factors[j]
                base, blocks = pair(min(a, b), max(a, b), flip_a == flip_b)
                label &= base
                if label == ring.empty:
                    break
                masks.append(blocks)
            if label == ring.empty:
                continue

            def conditions():
                for column in zip(*masks):
                    ok = ring.all
                    for block in column:
                        ok &= block
                    yield ok

            out |= label & at_most_k_fail(ring, conditions(), k)
            if out == guard:
                break
        return out

    return compile_edge


def solve(row, ring_class=Ring, verbose=False, support=None):
    started = perf_counter()

    def stage(message):
        if verbose:
            print(f'{perf_counter()-started:.3f}s {message}', file=sys.stderr, flush=True)

    if row['mode'] != 'perp' or row['goal'][1] is not None:
        raise ValueError('expected a perpendicularity task')
    old_count = 3 + len(row['ds'])
    variables = sp.symbols(f'l0:{old_count}', real=True)
    ring = ring_class(*variables)
    if support is None:
        equations = construction_equations(variables)
    else:
        equations = [value for j, value in enumerate(variables) if j not in support]
        equations.append(sum(variables[j] for j in support)-1)
    domain = ring.label(equations)
    x = build_points(row, variables)
    start, den = map(tuple, row['goal'][0])
    lines = {
        s: [a - b for a, b in zip(x[s[0]], x[s[1]])]
        for s in combinations(range(len(x)), 2)
    }
    norm = {
        s: sp.expand(sum(z * sp.conjugate(z) for z in vec[:3]))
        for s, vec in lines.items()
    }
    viable = {}
    # Residual support budgets are orientation-sensitive, even for right angles.
    angles = {(a, b) for a in lines for b in lines if a != b}
    angles.add((start, den))
    for angle in sorted(angles, key=str):
        a, b = angle
        eq = constraints(lines[a][:3], lines[b][:3], True)
        label = domain & ring.label(eq)
        if label != ring.empty:
            viable[angle] = label
    viable[None] = domain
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
        if a is None or b is None:
            label = terminal(b if a is None else a, common)
        else:
            label = edge(a, b, common)
        if label != ring.empty:
            link(graph, a, b, label, ring.empty)
    stage(f'direct edges {sum(map(len, graph.values()))//2}')
    ans = reachable(graph, (start, den), domain, ring.empty)[None]
    stage('source reachability complete')
    rules = [([a], b, guard) for a in graph for b, guard in graph[a].items()]
    other = horn({(start, den): domain}, rules, ring.empty).get(None, ring.empty)
    stage('Horn complete')
    if ans != other:
        for a, b in ((ans, other), (other, ans)):
            bases = [basis for basis, _ in b.branches] or [(sp.S.One,)]
            for basis in bases:
                for polynomial in basis:
                    assert (a & ring.label(nonzero=[polynomial])) == ring.empty
    closed = ans
    stage(f'closed branches {len(closed.branches)}')
    report = dict(id=row['id'], backend=ring_class.__name__,
                  parameters=list(map(str, variables)),
                  support=list(support) if support is not None else None,
                  construction=list(map(str, equations)),
                  nonzero=list(map(str, norm.values())),
                  proof_completeness='zero-dimensional rational solutions only',
                  vertices=len(graph),
                  edges=sum(map(len, graph.values())) // 2,
                  closed=[], proofs=[])
    for basis, guard in sorted(closed.branches, key=str):
        report['closed'].append(dict(zero=list(map(str, basis)), nonzero=str(guard)))
    seen = set()
    for basis, _ in sorted(closed.branches, key=str):
        groebner = ring.gb(frozenset(basis))
        if not groebner.is_zero_dimensional:
            continue
        for solution in sp.solve_poly_system(basis, *variables):
            if not all(value.is_Rational for value in solution):
                continue
            point = dict(zip(variables, solution))
            if any(sp.simplify(p.subs(point)).is_zero is not False for p in norm.values()):
                continue
            program = affine_program(solution)
            if program is None:
                continue
            path = witness(graph, (start, den), None, lambda label: label.contains(point))
            certificate = dict(
                path=[
                    [list(line) for line in vertex] if vertex is not None else None
                    for vertex in path
                ],
                weights=[row['k']] * (len(path) - 1), bound=True, d=program['d'],
            )
            definitions = verify(row, certificate)
            key = (tuple(program['d']), tuple(definitions), str(certificate['path']))
            if key in seen:
                continue
            seen.add(key)
            report['proofs'].append(dict(
                parameters=list(map(str, solution)), anchors=program['anchors'],
                coefficients=program['coefficients'], d=program['d'],
                path=certificate['path'], defs=definitions,
            ))
    stage(f'proofs {len(report["proofs"])}')
    if verbose and hasattr(ring, 'calls'):
        print(dict(calls=ring.calls, backend_seconds=round(ring.seconds, 3)),
              file=sys.stderr, flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT / 'data/tasks.json')
    parser.add_argument('--id', default='p4')
    parser.add_argument('--engine', choices=('sympy', 'singular', 'maple'), default='sympy')
    parser.add_argument('--verbose', action='store_true')
    parser.add_argument('--support', type=int, nargs=2)
    args = parser.parse_args()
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
    if args.support is not None and not (0 <= args.support[0] < args.support[1] < 3+len(row['ds'])):
        parser.error('invalid construction support')
    print(json.dumps(solve(row, ring_class, args.verbose, args.support), indent=1))
