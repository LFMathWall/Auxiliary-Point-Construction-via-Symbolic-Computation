"""Regenerate the 180 synthetic tasks stored in tasks.json."""
import argparse
import itertools as it
import json
import math
import random
from collections import defaultdict
from pathlib import Path

pairs = lambda n: list(it.combinations(range(n), 2))


def letter(i):
    return chr(65 + i)


def plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(x, a):
    return tuple(x * y for y in a)


def bar(a):
    return tuple(x.conjugate() for x in a)


def primitive(a):
    d = math.gcd(*(int(x) for z in a for x in (z.real, z.imag)))
    return tuple(complex(int(z.real) // d, int(z.imag) // d) for z in a)


def direction(x):
    a, b = int(x.real), int(x.imag)
    assert a or b
    d = math.gcd(a, b) * (1 if a > 0 or a == 0 and b > 0 else -1)
    return a // d, b // d


def atom(s):
    c = next(z for z in s[:3] if z)
    return c, primitive(mul(c.conjugate(), s))


def ray(a):
    if not any(z.imag for z in a):
        return ()
    return (a,)


def sig(A, B):
    x, a = A
    y, b = B
    a = primitive(a)
    b = primitive(b)
    return (direction(x * y.conjugate()),
            () if a == b else tuple(sorted(
                ray(a) + ray(bar(b)),
                key=lambda v: tuple((x.real, x.imag) for x in v))))


# A=0, B=b real, C=x+iy, h_i arbitrary complex residuals.
def operation(X, d):
    i, j, r, t = d
    if j == -1:
        return bar(X[i])
    if j == -2:
        return plus(X[i], sub(X[r], X[t]))
    return plus(X[i], mul(complex(r, t) / 2, sub(X[j], X[i])))


def init(n):
    def base(row):
        return tuple(map(complex, row + [0] * (2 * (n - 3))))
    return [base([0, 0, 0]), base([1, 0, 0]), base([0, 1, 1j])]


def new(X, d):
    v = list(operation(X, d))
    k = 3 + 2 * (len(X) - 3)
    v[k] = 1
    v[k + 1] = 1j
    return tuple(v)


def world(ds):
    X = init(4 + len(ds))
    for d in ds:
        X.append(new(X, d))
    return [mul(1024, x) for x in X]


def mask(a, b):
    x = int(next(z for z in a[:3] if z).real)
    y = int(next(z for z in b[:3] if z).real)
    if x != y:
        a = tuple((int(z.real) * y, int(z.imag) * y) for z in a)
        b = tuple((int(z.real) * x, int(z.imag) * x) for z in b)
    if a[:3] != b[:3]:
        return 1 << 20
    return sum(1 << j for j, i in enumerate(range(3, len(a), 2))
               if a[i:i + 2] != b[i:i + 2])


def weight(x):
    return 99 if x >= 1 << 20 else bin(x).count('1')


def need(q, r, F):
    # Factors of s * conjugate(t) * conjugate(u) * v.
    z = []
    for p, reverse in ((q, False), (r, True)):
        if p:
            a, b = p
            z.extend([F[b], F[a].conj] if reverse else [F[a], F[b].conj])
    if len(z) == 2:
        a, b = z
        return min(weight(a.selfm | b.selfm), weight(a.match(b)))
    a, b, c, d = z
    return min(weight(a.selfm | b.selfm | c.selfm | d.selfm),
               weight(a.match(b) | c.selfm | d.selfm),
               weight(c.match(d) | a.selfm | b.selfm),
               weight(a.match(c) | b.selfm | d.selfm),
               weight(b.match(d) | a.selfm | c.selfm),
               weight(a.match(d) | b.selfm | c.selfm),
               weight(b.match(c) | a.selfm | d.selfm),
               weight(a.match(b) | c.match(d)),
               weight(a.match(c) | b.match(d)),
               weight(a.match(d) | b.match(c)))


class Form:
    def __init__(self, a, rev=None):
        self.a = a
        self.b = bar(a)
        self.selfm = mask(a, self.b)
        self.cache = {}
        self.conj = rev or Form(self.b, self)

    def match(self, x):
        if x not in self.cache:
            self.cache[x] = mask(self.a, x.b)
        return self.cache[x]


def graph(V, F, k):
    p = {v: v for v in V}

    def root(a):
        while p[a] != a:
            a = p[a]
        return a

    for a, b in it.combinations(V, 2):
        if need(a, b, F) <= k:
            p[root(a)] = root(b)
    return {v: root(v) for v in V}


def groups(X):
    D = {s: atom(sub(X[s[0]], X[s[1]])) for s in pairs(len(X))}
    G = defaultdict(list)
    for a, b in it.permutations(D, 2):
        G[sig((D[a][0], D[a][1][:3]),
               (D[b][0], D[b][1][:3]))].append((a, b))
    for c in G:
        if not c[1]:
            G[c].append(None)
    return G, {s: Form(v[1]) for s, v in D.items()}


def orient(X, i, j, k):
    u = sub(X[i], X[j])
    v = sub(X[k], X[j])
    return any((u[a] * v[b].conjugate()
                + u[b] * v[a].conjugate()).imag
               for a, b in it.combinations_with_replacement(range(3), 2))


def randworld(R, mode):
    n = R.choice([8, 9])
    X = init(n + 1)
    ds = []

    def add(d):
        v = new(X, d)
        if v[:3] in [x[:3] for x in X]:
            return False
        ds.append(d)
        X.append(v)
        return True

    if mode == 'circle' and R.randrange(2):
        add((2, -1, 0, 0))
    while len(X) < n:
        i, j, r = R.sample(range(len(X)), 3)
        t = R.randrange(10)
        if t < 2 or (mode == 'circle' and t < 5):
            d = (i, -1, 0, 0)
        elif t < 4:
            d = (i, -2, j, r)
        elif t < 7:
            d = (i, j, R.choice([1, -2, 4]), 0)
        else:
            d = (i, j, 0, R.choice([-2, 2, -1, 1]))
        add(d)
    return ds, world(ds)


def pick(X, mode, k, R):
    G, F = groups(X)
    keys = [c for c in G if len(G[c]) >= 2 and
            (c == ((0, 1), ()) if mode == 'perp' else
             (bool(c[1]) if mode == 'angle' else True))]
    R.shuffle(keys)
    for c in keys:
        V = G[c]
        if len(V) > 42:
            continue
        if mode == 'perp':
            opts = [(q, None) for q in V if q and q[0] < q[1]]
        elif mode == 'angle':
            opts = [(q, r) for q, r in it.combinations(V, 2)
                    if len(set(q + r)) == 4
                    and len(set(sum(q + r, ()))) >= 5]
        else:
            opts = []
            for q, r in it.combinations([x for x in V if x], 2):
                a, b, e, f = map(set, q + r)
                if (len(a | b | e | f) == 4 and a & e and b & f
                        and a & b and e & f and not a & f and not b & e):
                    if all(orient(X, *p)
                           for p in it.combinations(a | b | e | f, 3)):
                        opts.append((q, r))
        if not opts:
            continue
        C = graph(V, F, k)
        opts = [(q, r) for q, r in opts
                if C[q] != C[r] and need(q, r, F) <= 2 * k + 1]
        if opts:
            return R.choice(opts)


def generate(size, seed):
    R = random.Random(seed)
    rows = []
    for mode in ['perp', 'angle', 'circle']:
        count = 0
        for trial in range(1, 2000):
            ds, X = randworld(R, mode)
            k = R.choice([2, 3])
            goal = pick(X, mode, k, R)
            if goal:
                count += 1
                rows.append(dict(id=mode[0] + str(count), mode=mode, k=k,
                                 ds=ds, goal=goal, trial=trial))
            if count == size:
                break
        print(mode, count, trial, flush=True)
    return rows


def generate_all():
    rows = generate(36, 930218)
    R = random.Random(551412)
    rows = rows[:108]
    for mode in ['circle', 'perp']:
        count = 0
        for trial in range(1, 6000):
            ds, X = randworld(R, mode)
            k = 3
            goal = pick(X, mode, k, R)
            if not goal:
                continue
            _, F = groups(X)
            if need(*goal, F) != 4:
                continue
            count += 1
            rows.append(dict(id=mode[0] + str(36 + count), mode=mode, k=k,
                             ds=ds, goal=goal, trial=trial))
            if count == 36:
                break
        print(mode, count, trial, flush=True)
    assert len(set(str(r['ds']) for r in json.loads(json.dumps(rows)))) == len(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with args.output.open('w') as output:
        json.dump(generate_all(), output, indent=1)


if __name__ == '__main__':
    main()
