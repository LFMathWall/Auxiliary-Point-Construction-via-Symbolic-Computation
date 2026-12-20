"""Unknown-support complex-affine auxiliary points with symbolic angle-path propagation."""
import argparse
from itertools import combinations
import json
from pathlib import Path

import sympy as sp

from affine import ROOT, build_points, real_equations
from ideals import Ring
from multi import build_points as build_template_points
from multi import construction_programs, solve as solve_construction


def complex_affine_programs(coefficients, variables):
    def programs(solution):
        substitutions = dict(zip(variables, solution))
        values = [sp.simplify(coefficient.subs(substitutions))
                  for coefficient in coefficients]
        parts = [value.as_real_imag() for value in values]
        if not all(a.is_Rational and b.is_Rational for a, b in parts):
            return None
        support = [j for j, (a, b) in enumerate(parts)
                   if a != 0 or b != 0]
        if len(support) != 2:
            return None
        i, j = support
        if sp.simplify(values[i] + values[j] - 1) != 0:
            return None
        a, b = values[j].as_real_imag()
        denominator = sp.ilcm(a.q, b.q)
        return [[i, j, int(a * denominator), int(b * denominator),
                 int(denominator)]]
    return programs


def construction(row, support=None):
    old_count = 3 + len(row['ds'])
    if support is not None:
        i, j = support
        if not (0 <= i < old_count and 0 <= j < old_count and i != j):
            raise ValueError('support must contain two distinct existing points')
        templates = [(i, j, 'plane')]
        x, variables = build_template_points(row, templates)
        return dict(x=x, variables=variables, equations=(), kind='complex_affine',
                    support=list(support),
                    programs=lambda solution: construction_programs(templates, solution))
    u = sp.symbols(f'u1:{old_count}', real=True)
    v = sp.symbols(f'v1:{old_count}', real=True)
    variables = u + v
    coefficients = [1 - sum(u) - sp.I * sum(v)] + [
        a + sp.I * b for a, b in zip(u, v)]
    x = build_points(row, coefficients)
    equations = tuple(equation for a, b, c in combinations(range(old_count), 3)
                      for equation in real_equations(
                          coefficients[a] * coefficients[b] * coefficients[c]))
    return dict(x=x, variables=variables, equations=equations,
                kind='complex_affine', support=None,
                programs=complex_affine_programs(coefficients, variables))


def solve(row, ring_class=Ring, verbose=False, support=None):
    return solve_construction(row, [], ring_class, verbose,
                              construction=construction(row, support))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT / 'data/tasks.json')
    parser.add_argument('--id', required=True)
    parser.add_argument('--support', type=int, nargs=2)
    parser.add_argument('--engine', choices=('sympy', 'singular', 'maple'), default='sympy')
    parser.add_argument('--verbose', action='store_true')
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
    print(json.dumps(solve(row, ring_class, args.verbose, args.support), indent=1))
