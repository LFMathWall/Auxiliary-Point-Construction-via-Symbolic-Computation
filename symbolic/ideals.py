"""Multivariate labels over QQ. Each branch denotes V(I) intersect D(h).
No radicals or real-feasibility oracle required for the set operations.
"""
from dataclasses import dataclass
from functools import lru_cache
import sympy as sp


class Ring:
    def __init__(self, *symbols):
        if not symbols or len(set(symbols)) != len(symbols):
            raise ValueError('need distinct variables')
        self.vars = symbols
        self.empty = Label(self, frozenset())
        self.all = Label(self, frozenset([((), sp.Integer(1))]))

    @lru_cache(maxsize=16384)
    def gb(self, generators):
        return sp.groebner(sorted(generators, key=sp.default_sort_key), *self.vars,
                           domain=sp.QQ, order='lex')

    def basis(self, generators):
        return tuple(self.gb(frozenset(generators)))

    def eliminate(self, t, generators):
        g = sp.groebner(generators, t, *self.vars, domain=sp.QQ, order='lex')
        return tuple(p for p in g if not p.has(t))

    @lru_cache(maxsize=8192)
    def intersection(self, a, b):
        if a == b or not a or b == (1,):
            return a
        if not b or a == (1,):
            return b
        t = sp.Dummy('selector')
        return self.eliminate(t, [t*p for p in a]+[(1-t)*p for p in b])

    def label(self, equal=(), nonzero=()):
        # Reject floating input: decimal-to-rational conversion changes zero sets.
        terms = tuple(map(sp.sympify, equal))
        guards = tuple(map(sp.sympify, nonzero))
        for p in terms+guards:
            if p.has(sp.Float) or p.free_symbols.difference(self.vars):
                raise ValueError('expected rational polynomials in the parameter ring')
            sp.Poly(p, *self.vars, domain=sp.QQ)
        return self.branch(self.basis(terms), guards)

    @lru_cache(maxsize=8192)
    def branch(self, basis, guards):
        if basis == (1,):
            return self.empty
        gb = self.gb(frozenset(basis))
        h = sp.Integer(1)
        for p in guards:
            r = gb.reduce(p)[1]
            if not r:
                return self.empty
            if r.free_symbols:
                h *= r
        if h != 1:
            h = sp.Poly(h, *self.vars, domain=sp.QQ).sqf_part().monic().as_expr()
            t = sp.Dummy('inverse')
            basis = self.eliminate(t, list(basis)+[1-t*h])
            if basis == (1,):
                return self.empty
            # Saturation removes components on h=0, but not boundary points.
            # Keep the actual open condition too.
            h = self.gb(frozenset(basis)).reduce(h)[1]
            if not h.free_symbols:
                h = sp.Integer(1)
        return Label(self, frozenset([(basis, h)]))


@dataclass(frozen=True)
class Label:
    ring: Ring
    branches: frozenset

    def __or__(self, other):
        ring = self.ring
        if other.ring is not ring:
            raise ValueError('different parameter rings')
        if self == ring.all or other == ring.all:
            return ring.all
        # V(I) union V(J) = V(I intersect J) within each common open set.
        groups = {}
        for basis, h in self.branches | other.branches:
            groups[h] = ring.intersection(groups[h], basis) if h in groups else basis
        return Label(ring, frozenset((b, h) for h, b in groups.items()))

    def __and__(self, other):
        ring = self.ring
        if other.ring is not ring:
            raise ValueError('different parameter rings')
        if self == other or other == ring.all:
            return self
        if self == ring.all:
            return other
        out = ring.empty
        for a, f in self.branches:
            for b, g in other.branches:
                out |= ring.branch(ring.basis(a+b), (f, g))
        return out

    def contains(self, point):
        if set(point) != set(self.ring.vars):
            raise ValueError("supply all parameters")
        def zero(p):
            z = sp.simplify(p.subs(point)).is_zero
            if z is None:
                raise ValueError('undecidable membership')
            return z
        return any(not zero(h) and all(zero(p) for p in b) for b, h in self.branches)
