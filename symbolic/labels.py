"""Real zero sets of rational quadratics, stored by minimal factors.
A finite label is a frozenset of primitive (a,b,c) for a*t^2+b*t+c.
An irreducible real quadratic represents BOTH conjugate roots.
"""
from fractions import Fraction
from math import gcd, isqrt
from functools import lru_cache


class Universe:
    def __and__(self, other):
        return other

    __rand__ = __and__

    def __or__(self, other):
        return self

    __ror__ = __or__


ALL = Universe()
EMPTY = frozenset()


def linear(n, d):
    g = gcd(n, d) * (1 if d > 0 else -1)
    return 0, d//g, -n//g


@lru_cache(maxsize=65536)
def zeros(a, b, c):
    if not a:
        if b:
            return frozenset((linear(-c, b),))
        return EMPTY if c else ALL
    d = b*b-4*a*c
    if d < 0:
        return EMPTY
    s = isqrt(d)
    if s*s == d:
        return frozenset((linear(-b+s, 2*a), linear(-b-s, 2*a)))
    g = gcd(a, b, c) * (1 if a > 0 else -1)
    return frozenset(((a//g, b//g, c//g),))


def rational(factor):
    a, b, c = factor
    if a:
        raise ValueError("quadratic conjugate pair")
    return Fraction(-c, b)


def at_most_k_fail(conditions, k):
    """A support of size <= k may suppress at most k residual blocks."""
    if k < 0:
        return EMPTY
    dp = [ALL]*(k+1)
    for cond in conditions:
        if cond is ALL:
            continue
        for j in range(k, 0, -1):
            dp[j] = dp[j-1] | (dp[j] & cond)
        dp[0] &= cond
        if not dp[k]:
            break
    return dp[k]
