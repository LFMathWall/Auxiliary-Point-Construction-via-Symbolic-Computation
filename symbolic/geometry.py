"""Compile one auxiliary point on a parametrized line to symbolic angle edges.
Only integer arithmetic is used. No proof, parameter grid or path is supplied.
"""
import itertools as it
from functools import lru_cache
from labels import ALL, EMPTY, zeros, at_most_k_fail
from propagate import link, warshall

Z = (0, 0)


def add(x, y):
    return x[0]+y[0], x[1]+y[1]


def sub(x, y):
    return x[0]-y[0], x[1]-y[1]


def mul(x, y):
    a, b = x
    c, d = y
    return a*c-b*d, a*d+b*c


def bar(x):
    return x[0], -x[1]


def cross(x, y):
    return x[0]*y[1]-x[1]*y[0]


def angle(x):
    return tuple(map(tuple, x)) if x else None


def points(ds):
    # Independent complex residual for each definition. The binary scale
    # clears every denominator introduced by the old half-integer instructions.
    n = len(ds)+3
    scale = 2**len(ds)
    m = 2*n-1
    x = [[Z]*m for _ in range(3)]
    x[1][0] = x[2][1] = (scale, 0)
    x[2][2] = (0, scale)
    for h, (i, j, a, b) in enumerate(ds):
        if j == -1:
            v = list(map(bar, x[i]))
        elif j == -2:
            v = [add(p, sub(q, r)) for p, q, r in zip(x[i], x[a], x[b])]
        else:
            v = []
            for p, q in zip(x[i], x[j]):
                u, w = mul((a, b), sub(q, p))
                assert not (u % 2 or w % 2)
                v.append(add(p, (u//2, w//2)))
        v[3+2*h:5+2*h] = [(scale, 0), (0, scale)]
        x.append(v)
    if len({tuple(v[:3]) for v in x}) != len(x):
        raise ValueError("coincident old points")
    return x


def value(vec, probe):
    u = v = 0
    for (a, b), w in zip(vec, probe):
        u += a*w
        v += b*w
    return u, v


def product_coeffs(forms):
    # Homogeneous polynomial in the three free real coordinates.
    coeff = {(): (1, 0)}
    for form in forms:
        nxt = {}
        for key, v in coeff.items():
            for i, z in enumerate(form[:3]):
                if z != Z:
                    m = tuple(sorted(key+(i,)))
                    nxt[m] = add(nxt.get(m, Z), mul(v, z))
        coeff = nxt
    return coeff


def quadratic(c, plus, minus):
    return zeros(plus+minus-2*c, plus-minus, 2*c)


def full_class(a, b, q, forms, slopes):
    """All t where angle a/b equals the target identically in free coordinates."""
    fixed = [list(map(bar, forms[q[0]][:3])), forms[q[1]][:3]]
    def coeff(t):
        def vec(s):
            return [add(u, mul((t, 0), v)) for u, v in zip(forms[s][:3], slopes[s])]
        return product_coeffs([vec(a), list(map(bar, vec(b)))]+fixed)
    p, r, s = (coeff(t) for t in (0, 1, -1))
    out = ALL
    for key in p.keys() | r.keys() | s.keys():
        out &= quadratic(*(d.get(key, Z)[1] for d in (p, r, s)))
        if not out:
            break
    return out


def matchings(ids):
    if not ids:
        yield ()
        return
    i = ids[0]
    for j in ids:
        rest = [k for k in ids if k != i and k != j]
        for tail in matchings(rest):
            yield ((i, j),)+tail


MATCH = {n: list(matchings(list(range(n)))) for n in (2, 4)}


def compiler(forms, vel, k, n):
    """Pair the linear factors with conjugates. Per-block labels express
    proportionality *without* using that point's definition.
    """
    @lru_cache(None)
    def pair(a, b, flip):
        x, y = forms[a], forms[b]
        dx, dy = vel[a], vel[b]
        if flip:
            y, dy = list(map(bar, y)), list(map(bar, dy))
        def minor(i, j):
            c = sub(mul(x[i], y[j]), mul(x[j], y[i]))
            b1 = sub(add(mul(dx[i], y[j]), mul(x[i], dy[j])),
                     add(mul(dx[j], y[i]), mul(x[j], dy[i])))
            a1 = sub(mul(dx[i], dy[j]), mul(dx[j], dy[i]))
            return zeros(a1[0], b1[0], c[0]) & zeros(a1[1], b1[1], c[1])
        base = ALL
        for i, j in ((0, 1), (0, 2), (1, 2)):
            base &= minor(i, j)
            if not base:
                return EMPTY, ()
        blocks = []
        for j in range(3, 2*n-1, 2):
            ok = base
            for i in range(3):
                ok &= minor(i, j) & minor(i, j+1)
                if not ok:
                    break
            blocks.append(ok)
        return base, blocks

    def compile_edge(q, r, guard):
        # The common full-angle class supplies the phase, including None.
        factors = []
        for v, rev in ((q, False), (r, True)):
            if v:
                factors.extend([(v[0], rev), (v[1], not rev)])
        out = EMPTY
        for matching in MATCH[len(factors)]:
            g = guard
            masks = []
            for i, j in matching:
                a, h = factors[i]
                b, l = factors[j]
                base, blocks = pair(min(a, b), max(a, b), h == l)
                g &= base
                if not g:
                    break
                masks.append(blocks)
            if g:
                def conditions():
                    for column in zip(*masks):
                        ok = ALL
                        for label in column:
                            ok &= label
                        yield ok
                out |= g & at_most_k_fail(conditions(), k)
                if out == guard:
                    break
        return out
    return compile_edge


class Problem:
    def __init__(self, row):
        self.row = row
        self.q, self.r = map(angle, row['goal'])
        self.k = row['k']
        self.x = x = points(row['ds'])
        self.n = n = len(x)
        self.old = old = list(it.combinations(range(n), 2))
        self.new = new = [(i, n) for i in range(n)]
        self.pairs = list(it.product(old, new))+list(it.product(new, old))+list(it.permutations(new, 2))
        self.forms = f = {(i, j): list(map(sub, x[i], x[j])) for i, j in old}
        self.zero = [Z]*len(x[0])
        v = {a: self.zero for a in old}
        # Two necessary tests accelerate rejection. Every survivor gets a
        # complete coefficient check. No probabilistic acceptance.
        self.tests = []
        for probe in [(131, 27, 53), (31, 71, 67)]:
            vals = {a: value(f[a], probe) for a in old}
            phase = mul(vals[self.q[0]], bar(vals[self.q[1]]))
            self.tests.append((probe, vals, phase))
        vertices = []
        for a, b in it.permutations(old, 2):
            if any(cross(mul(vals[a], bar(vals[b])), h) for _, vals, h in self.tests):
                continue
            if full_class(a, b, self.q, f, v):
                vertices.append((a, b))
        angle_poly = product_coeffs([f[self.q[0]], list(map(bar, f[self.q[1]]))])
        phase = next(z for z in angle_poly.values() if z != Z)
        if all(not cross(z, phase) for z in angle_poly.values()):
            if self.r is None and phase[0]:
                raise ValueError("not perpendicular")
            vertices.append(None)
        if self.r not in vertices:
            raise ValueError("invalid target angle")
        self.graph = {a: {} for a in vertices}
        edge = compiler(f, v, self.k, n)
        for a, b in it.combinations(vertices, 2):
            link(self.graph, a, b, edge(a, b, ALL), EMPTY)
        self.already = bool(warshall(self.graph, ALL, EMPTY)[self.q].get(self.r))

    def templates(self):
        return ((i, j, rot) for i, j in self.old for rot in (0, 1))

    def solve(self, line):
        i, j, rot = line
        n, x = self.n, self.x
        if not (0 <= i < n and 0 <= j < n and i != j and rot in (0, 1)):
            raise ValueError("bad line template")
        d = [mul((0, -1) if rot else (-1, 0), sub(b, a)) for a, b in zip(x[i], x[j])]
        f = self.forms.copy()
        v = dict.fromkeys(self.old, self.zero)
        excluded = EMPTY
        for a in self.new:
            w = list(map(sub, x[a[0]], x[i]))
            w[-2:] = [(-1, 0), (0, -1)]
            f[a], v[a] = w, d
            collision = ALL
            for z in range(3):
                for h in (0, 1):
                    collision &= zeros(0, d[z][h], w[z][h])
            excluded |= collision
        probes = []
        for p, old, h in self.tests:
            vals = old.copy()
            vals.update({a: value(f[a], p) for a in self.new})
            delta = dict.fromkeys(self.old, Z)
            delta.update(dict.fromkeys(self.new, value(d, p)))
            probes.append((vals, delta, h))
        guards = {}
        for a, b in self.pairs:
            g = ALL
            for vals, delta, h in probes:
                u, w, du, dw = vals[a], bar(vals[b]), delta[a], bar(delta[b])
                g &= zeros(cross(mul(du, dw), h),
                           cross(add(mul(du, w), mul(u, dw)), h), cross(mul(u, w), h))
                if g is not ALL and not g-excluded:
                    break
            else:
                if g:
                    g &= full_class(a, b, self.q, f, v)
                    if g is not ALL:
                        g -= excluded
                    if g:
                        guards[a, b] = g
        graph = {a: adj.copy() for a, adj in self.graph.items()}
        if guards:
            edge = compiler(f, v, self.k, n)
            for b, g in guards.items():
                graph[b] = {}
                for a in graph:
                    if a == b:
                        continue
                    overlap = g & guards.get(a, ALL)
                    if overlap:
                        label = edge(a, b, overlap)
                        if label is not ALL:
                            label -= excluded
                        link(graph, a, b, label, EMPTY)
        result = warshall(graph, ALL, EMPTY)[self.q].get(self.r, EMPTY)
        return result, excluded, graph
