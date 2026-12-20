import itertools
import json
import random
import os
import shutil
import unittest
from pathlib import Path
from labels import ALL, EMPTY, at_most_k_fail, zeros
from propagate import horn, link, reachable, warshall
from geometry import Problem
try:
    import sympy as sp
except ImportError:
    sp = None


class Propagation(unittest.TestCase):
    def test_minimal_factors(self):
        self.assertEqual(zeros(4,0,-8), zeros(-1,0,2))
        self.assertEqual(zeros(4,0,-8), frozenset([(1,0,-2)]))
        self.assertEqual(zeros(1,0,1), EMPTY)
        self.assertEqual(zeros(2,-5,2), zeros(0,2,-1)|zeros(0,1,-2))
        self.assertIs(zeros(0,0,0), ALL)
        self.assertIs(ALL|EMPTY, ALL)
        self.assertEqual(ALL&EMPTY, EMPTY)

    def test_budget(self):
        a,b = zeros(0,1,0),zeros(0,1,1)
        conds = [a,b,a|b,EMPTY,ALL]
        for k in range(len(conds)+1):
            expected = EMPTY
            for selected in itertools.combinations(conds, len(conds)-k):
                r = ALL
                for x in selected:
                    r &= x
                expected |= r
            self.assertEqual(at_most_k_fail(conds,k), expected)

    def test_horn_no_mixing(self):
        a,b = zeros(0,1,0),zeros(0,1,-1)
        labels = horn({},[((),1,a),((),2,b),((1,2),3,ALL),((4,),4,ALL)],EMPTY)
        self.assertEqual(labels[3],EMPTY)
        self.assertEqual(labels[4],EMPTY)

    def test_graph_vs_pointwise(self):
        rng = random.Random(120)
        for trial in range(50):
            vertices = range(8)
            graph = {a:{} for a in vertices}
            for i,j in itertools.combinations(vertices,2):
                g = rng.choice([ALL,EMPTY,zeros(1,1,0),zeros(0,1,0),zeros(0,1,1)])
                link(graph,i,j,g,EMPTY)
            reach = warshall(graph,ALL,EMPTY)
            self.assertEqual(reachable(graph,0,ALL,EMPTY),
                             {i:reach[0].get(i,EMPTY) for i in vertices})
            for x in (0,1,-1):
                def valid(g):
                    return g is ALL or any((a*x+b)*x+c==0 for a,b,c in g)
                seen = {0}
                for _ in vertices:
                    seen |= {j for i in seen for j,g in graph[i].items() if valid(g)}
                self.assertEqual(seen, {i for i,g in reach[0].items() if valid(g)})

    def test_geometric_root(self):
        root = Path(__file__).resolve().parent.parent
        rows = json.loads((root/'data/tasks.json').read_text())
        problem = Problem(next(r for r in rows if r['id']=='p4'))
        result, forbidden, _ = problem.solve((1,6,0))
        self.assertEqual(result, zeros(0,1,2))
        self.assertEqual(forbidden, zeros(1,-1,0)|zeros(0,1,-2))


@unittest.skipUnless(sp, 'install SymPy for multivariate tests')
class Multivariate(unittest.TestCase):
    def setUp(self):
        from ideals import Ring
        self.u,self.v = sp.symbols('u v')
        self.r = Ring(self.u,self.v)

    def test_two_routes(self):
        r,u,v = self.r,self.u,self.v
        graph = {i:{} for i in range(4)}
        for a,b,p in [(0,1,u),(1,3,v-1),(0,2,u-1),(2,3,v)]:
            link(graph,a,b,r.label([p]),r.empty)
        out = warshall(graph,r.all,r.empty)[0][3]
        self.assertEqual(reachable(graph,0,r.all,r.empty)[3],out)
        domain = r.label([u+v-1])
        restricted = {a:{b:domain & guard for b,guard in edges.items()}
                      for a,edges in graph.items()}
        self.assertEqual(reachable(restricted,0,domain,r.empty)[3],out & domain)
        self.assertEqual(out, r.label([u+v-1, v*(v-1)]))
        self.assertFalse(out.contains({u:0,v:0}))

    def test_boundary(self):
        r,u,v = self.r,self.u,self.v
        a = r.label([u*v],[u])
        self.assertTrue(a.contains({u:3,v:0}))
        self.assertFalse(a.contains({u:0,v:0}))
        self.assertEqual(a & r.label([u]),r.empty)
        self.assertEqual(r.label([u**2],[u]),r.empty)
        self.assertFalse((a|r.label([u-1])).contains({u:0,v:0}))
        with self.assertRaises(ValueError):
            r.label([u-0.2])

    def test_multivariate_horn(self):
        r,u,v = self.r,self.u,self.v
        a,b = r.label([u-v]),r.label([u+v-2])
        out = horn({0:a,1:b}, [((0,1),2,r.label([], [u])), ((2,),0,r.all)],r.empty)
        self.assertEqual(out[2],r.label([u-1,v-1]))

    def test_sparse_affine_domain(self):
        from affine import affine_program, construction_equations
        from ideals import Ring
        variables = sp.symbols('l0:4', real=True)
        ring = Ring(*variables)
        domain = ring.label(construction_equations(variables))
        for values in ((1,0,0,0), (0,sp.Rational(1,3),sp.Rational(2,3),0)):
            self.assertTrue(domain.contains(dict(zip(variables, values))))
        self.assertFalse(domain.contains(dict(zip(
            variables, (sp.Rational(1,3),sp.Rational(1,3),sp.Rational(1,3),0)))))
        program = affine_program(
            (0,sp.Rational(1,3),sp.Rational(2,3),0))
        self.assertEqual(program['anchors'], [1,2])
        self.assertEqual(program['d'], [1,2,2,0,3])
        self.assertIsNone(affine_program((1,0,0,0)))

    def test_complex_affine_support_and_program(self):
        from planar_affine import construction
        built = construction(dict(ds=[]))
        self.assertEqual(len(built['variables']), 4)
        solution = (0, sp.Rational(1, 2), 0, sp.Rational(1, 3))
        substitutions = dict(zip(built['variables'], solution))
        self.assertTrue(all(sp.expand(p.subs(substitutions)) == 0
                            for p in built['equations']))
        self.assertEqual(built['programs'](solution), [[0, 2, 3, 2, 6]])
        dense = dict(zip(built['variables'],
                         (sp.Rational(1, 3), sp.Rational(1, 3), 0, 0)))
        self.assertFalse(all(sp.expand(p.subs(dense)) == 0
                             for p in built['equations']))
        self.assertIsNone(built['programs']((0, 0, 0, 0)))

    def test_mixed_dimensional_factor_splitting(self):
        from multi import zero_dimensional_bases
        u, v = self.u, self.v
        basis = [u**2*v**3-u**2*v-u*v**3+u*v,
                 2*u**3*v**2-2*u**3*v-3*u**2*v**2+3*u**2*v+u*v**2-u*v]
        bases, unresolved = zero_dimensional_bases(self.r, basis)
        solutions = {solution for zero_basis in bases
                     for solution in sp.solve_poly_system(zero_basis, u, v) or []}
        self.assertIn((sp.Rational(1, 2), -1), solutions)
        self.assertTrue(all(self.r.gb(frozenset(zero_basis)).is_zero_dimensional
                            for zero_basis in bases))
        self.assertTrue(unresolved)

    def test_sequential_multi_point_encoding(self):
        from multi import build_points, construction_programs
        templates = [(0, 1, 'plane'), (3, 2, 'plane')]
        x, variables = build_points(dict(ds=[]), templates)
        self.assertEqual(len(x), 5)
        self.assertEqual(x[3][3:5], [1, sp.I])
        self.assertEqual(x[4][5:7], [1, sp.I])
        self.assertTrue(x[4][0].has(variables[2]))
        programs = construction_programs(
            [(0, 1, 'plane'), (3, 0, 'line')],
            (sp.Rational(1, 3), sp.Rational(-2, 5), sp.Rational(1, 2)))
        self.assertEqual(programs, [[0, 1, 5, -6, 15], [3, 0, 1, 0, 2]])

    def test_circle_nondegeneracy(self):
        from multi import circle_nondegenerate
        row = dict(goal=[[[0, 1], [0, 2]], [[1, 3], [2, 3]]])
        for last, expected in (([1+sp.I, 0], True), ([2, 0], False)):
            points = [[0, 0], [1, 0], [sp.I, 0], last]
            lines = {(i, j): [a-b for a, b in zip(points[i], points[j])]
                     for i, j in itertools.combinations(range(4), 2)}
            self.assertEqual(circle_nondegenerate(row, lines, {}), expected)

    def test_planar_construction_program(self):
        from audit_plane import reverse_construction, reversal_class
        from plane import build_points, construction_program, u, v
        program = construction_program(
            (sp.Rational(1, 3), sp.Rational(-2, 5)), (1, 6))
        self.assertEqual(program, [1, 6, 5, -6, 15])
        self.assertEqual(reverse_construction(program), (6, 1, 10, 6, 15))
        self.assertEqual(reversal_class(program), tuple(program))
        self.assertEqual(reverse_construction((1, 6, -2, 0, 1)), (6, 1, 3, 0, 1))
        row = dict(ds=[])
        x = build_points(row, (0, 1))
        expected = [sp.expand(p + (u + sp.I*v)*(q-p))
                    for p, q in zip(x[0], x[1])]
        expected[-2:] = [1, sp.I]
        self.assertEqual(x[-1], expected)

    def test_planar_anchor_enumeration(self):
        from unittest.mock import patch
        from plane import search
        def fake_solve(row, anchors, ring_class, verbose):
            return dict(anchors=list(anchors), proofs=[], seconds=0)
        with patch('plane.solve', side_effect=fake_solve):
            result = search(dict(id='test', ds=[]))
        self.assertEqual([record['anchors'] for record in result['records']],
                         [[i, j] for i in range(3) for j in range(3) if i != j])

    def test_multi_anchor_enumeration(self):
        from unittest.mock import patch
        from multi import search
        def fake_solve(row, templates, ring_class, verbose, through_new=False):
            return dict(templates=[list(template) for template in templates],
                        through_new=through_new, proofs=[], seconds=0)
        row = dict(id='test', mode='perp', ds=[])
        with patch('multi.solve', side_effect=fake_solve):
            result = search(row, [(None, None, 'plane')])
            sequential = search(row, [(None, None, 'line'), (None, None, 'rot')])
        self.assertEqual([record['templates'] for record in result['records']],
                         [[[i, j, 'plane']] for i in range(3) for j in range(3) if i != j])
        self.assertEqual(sequential['templates'], 72)
        self.assertEqual(sequential['records'][0]['templates'],
                         [[0, 1, 'line'], [0, 1, 'rot']])
        self.assertEqual(sequential['records'][-1]['templates'],
                         [[2, 1, 'line'], [3, 2, 'rot']])
        with patch('multi.solve', side_effect=fake_solve):
            flagged = search(row, [(None, None, 'line')], through_new=True)
        self.assertTrue(all(record['through_new'] for record in flagged['records']))
        with self.assertRaises(ValueError):
            search(row, [(0, 0, 'plane')])

    def test_multi_anchor_empty_angle_class(self):
        from unittest.mock import patch
        from multi import search
        row = dict(id='test', mode='perp', ds=[])
        message = 'source and target must belong to one formal angle class'
        with patch('multi.solve', side_effect=ValueError(message)):
            result = search(row, [(None, None, 'line')])
        self.assertEqual(result['proofs'], 0)
        self.assertEqual(result['skipped'], 6)
        self.assertTrue(all(record['skipped'] == message
                            for record in result['records']))


@unittest.skipUnless(os.environ.get('SINGULAR') or shutil.which('Singular'),
                     'install Singular for native backend tests')
class SingularMultivariate(Multivariate):
    def setUp(self):
        from singular_backend import SingularRing
        self.u,self.v = sp.symbols('u v', real=True)
        self.r = SingularRing(self.u,self.v)

    def tearDown(self):
        self.r.close()

    def test_rational_coefficient_after_power(self):
        label = self.r.label([self.u**2/4 + self.v**2/9 - 1])
        self.assertTrue(label.contains({self.u:2,self.v:0}))
        self.assertTrue(label.contains({self.u:0,self.v:3}))
        self.assertFalse(label.contains({self.u:0,self.v:0}))

    def test_sympy_differential_grid(self):
        from ideals import Ring
        reference = Ring(self.u,self.v)
        u,v = self.u,self.v
        polynomials = [u,v,u-1,v+2,u+v-1,u*v-1,u**2-v]
        rng = random.Random(20261219)
        points = [dict(zip((u,v), point)) for point in
                  itertools.product((-1,0,sp.Rational(1,2),1,2), repeat=2)]
        for _ in range(20):
            equal = rng.sample(polynomials, rng.randrange(1,3))
            guard = rng.choice(polynomials)
            a = self.r.label(equal,[guard])
            b = reference.label(equal,[guard])
            for x,y in ((a,b),(a&self.r.label([u+v-2]),
                         b&reference.label([u+v-2])),
                        (a|self.r.label([u-2]),
                         b|reference.label([u-2]))):
                for point in points:
                    self.assertEqual(x.contains(point),y.contains(point))


@unittest.skipUnless(os.environ.get('MAPLE') or shutil.which('cmaple'),
                     'install Maple for native backend tests')
class MapleMultivariate(Multivariate):
    def setUp(self):
        from maple_backend import MapleRing
        self.u,self.v = sp.symbols('u v', real=True)
        self.r = MapleRing(self.u,self.v)

    def tearDown(self):
        self.r.close()

    def test_rational_coefficient_after_power(self):
        label = self.r.label([self.u**2/4 + self.v**2/9 - 1])
        self.assertTrue(label.contains({self.u:2,self.v:0}))
        self.assertTrue(label.contains({self.u:0,self.v:3}))
        self.assertFalse(label.contains({self.u:0,self.v:0}))

    def test_dimension_counts_all_variables(self):
        self.assertFalse(self.r.gb(frozenset([self.u-1])).is_zero_dimensional)
        self.assertTrue(self.r.gb(frozenset([self.u-1,self.v-2])).is_zero_dimensional)

    def test_sympy_differential_grid(self):
        from ideals import Ring
        reference = Ring(self.u,self.v)
        u,v = self.u,self.v
        polynomials = [u,v,u-1,v+2,u+v-1,u*v-1,u**2-v]
        rng = random.Random(20261219)
        points = [dict(zip((u,v), point)) for point in
                  itertools.product((-1,0,sp.Rational(1,2),1,2), repeat=2)]
        for _ in range(20):
            equal = rng.sample(polynomials, rng.randrange(1,3))
            guard = rng.choice(polynomials)
            a = self.r.label(equal,[guard])
            b = reference.label(equal,[guard])
            for x,y in ((a,b),(a&self.r.label([u+v-2]),
                         b&reference.label([u+v-2])),
                        (a|self.r.label([u-2]),
                         b|reference.label([u-2]))):
                for point in points:
                    self.assertEqual(x.contains(point),y.contains(point))


if __name__=='__main__':
    unittest.main()
