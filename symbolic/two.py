"""Two continuous constructions, common-denominator angle graph.
Compute all symbolic edges from the task, using no witness or skeleton as input.
"""
from itertools import combinations, combinations_with_replacement
import argparse
from pathlib import Path
import json
import sys
import sympy as sp
from ideals import Ring
from propagate import link, warshall, witness, horn

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'data'))
from replay import verify

u, v = sp.symbols('u v', real=True)


def build_points(row, templates):
    # Formal Gaussian linear forms with independent residuals.
    n = 5+len(row['ds'])
    dim = 2*n-3
    x = [[sp.S.Zero]*dim for _ in range(3)]
    x[1][0] = x[2][1] = sp.S.One
    x[2][2] = sp.I
    for i, j, a, b in row['ds'] + [[i,j,0 if rot else 2*t,2*t if rot else 0]
                                     for (i,j,rot), t in zip(templates,(u,v))]:
        if j == -1:
            z = list(map(sp.conjugate, x[i]))
        elif j == -2:
            z = [p+q-r for p,q,r in zip(x[i], x[a], x[b])]
        else:
            z = [sp.expand(p+(a+sp.I*b)*(q-p)/2) for p,q in zip(x[i], x[j])]
        h = 2*len(x)-3
        z[h:h+2] = [sp.S.One, sp.I]
        x.append(z)
    return x


def constraints(a, b, dot):
    # Extract coefficients of dot or determinant as a quadratic form in
    # free coordinates and residuals. Each monomial remembers its blocks.
    out = {}
    for i, j in combinations_with_replacement(range(len(a)), 2):
        z = a[i]*sp.conjugate(b[j])
        if i != j:
            z += a[j]*sp.conjugate(b[i])
        p = sp.expand(z).as_real_imag()[0 if dot else 1].expand()
        if p:
            blocks = frozenset((k+3)//2 for k in (i, j) if k >= 3)
            out.setdefault(p, []).append(blocks)
    return out


def solve(row, templates, relations=()):
    assert row['mode'] == 'perp' and row['goal'][1] is None
    if len(templates) != 2 or any(
        not (0 <= i < n and 0 <= j < n and i != j and rot in (0,1))
        for n,(i,j,rot) in enumerate(templates, len(row['ds'])+3)
    ):
        raise ValueError('expected two valid ordered line templates')
    ring = Ring(u,v)
    domain = ring.label(relations)
    x = build_points(row, templates)
    start, den = map(tuple, row['goal'][0])
    lines = {s:[a-b for a,b in zip(x[s[0]],x[s[1]])]
             for s in combinations(range(len(x)),2)}
    # Real parameters: sum of squared coefficients is zero iff the segment
    # vanishes identically. These exclusions apply to every proof equally.
    norm = {s:sp.expand(sum(z*sp.conjugate(z) for z in vec[:3])) for s,vec in lines.items()}
    viable = {}
    for s, vec in lines.items():
        if s == den:
            continue
        eq = constraints(vec[:3], lines[den][:3], True)
        if ring.label(eq, [norm[s]]) != ring.empty:
            label = domain & ring.label(eq)
            if label != ring.empty:
                viable[s] = label
    viable[None] = domain
    graph = {a:{} for a in viable}
    details = {}
    supports = [frozenset(S) for S in combinations(range(3,len(x)),row['k'])]
    for a,b in combinations(viable,2):
        common = viable[a] & viable[b]
        if common == ring.empty:
            continue
        eqs = constraints(lines[a], lines[b if b is not None else den], b is None)
        emitted = set()
        for S in supports:
            key = frozenset(p for p, blocks in eqs.items() if any(not (w & S) for w in blocks))
            if key in emitted:
                continue
            emitted.add(key)
            if any(not p.free_symbols for p in key):
                continue
            label = common & ring.label(key)
            if label != ring.empty:
                details.setdefault(frozenset((a,b)), []).append((S,label))
                link(graph,a,b,label,ring.empty)
                if label == common:
                    break
    # Global legality can be intersected once, after all paths have been merged.
    ans = warshall(graph, ring.all, ring.empty)[start].get(None,ring.empty)
    rules = [([a],b,g) for a in graph for b,g in graph[a].items()]
    other = horn({start:domain}, rules, ring.empty).get(None,ring.empty)
    # Before applying exclusions both labels are closed. Compare zero sets
    # by the radical membership test if the two bases differ syntactically.
    if ans != other:
        for a,b in [(ans,other),(other,ans)]:
            polynomials = next(iter(b.branches))[0] if b.branches else (sp.S.One,)
            for p in polynomials:
                assert (a & ring.label(nonzero=[p])) == ring.empty
    result = ring.empty
    for basis, guard in ans.branches:
        result |= ring.branch(basis, (guard,)+tuple(norm.values()))
    report = dict(id=row['id'], templates=templates,
                  relations=list(map(str, relations)), vertices=len(graph),
                  edges=len(details), solution=[], proofs=[])
    for basis, guard in sorted(result.branches,key=str):
        report['solution'].append(dict(zero=list(map(str,basis)), nonzero=str(guard)))
        if not ring.gb(frozenset(basis)).is_zero_dimensional:
            continue
        for sol in sp.solve_poly_system(basis,u,v):
            if not all(z.is_Rational for z in sol):
                continue
            point = dict(zip((u,v),sol))
            if not result.contains(point):
                continue
            path = witness(graph,start,None,lambda g:g.contains(point))
            defs = []
            for a,b in zip(path,path[1:]):
                S = next(S for S,g in details[frozenset((a,b))] if g.contains(point))
                defs.append(''.join(chr(65+j) for j in sorted(S)))
            program = [[i,j,0 if rot else int(t.p),int(t.p) if rot else 0,int(t.q)]
                       for (i,j,rot),t in zip(templates,sol)]
            certificate = dict(path=[[list(s),list(den)] if s else None for s in path],
                               weights=list(map(len,defs)),required=defs,d=program[1])
            verify(dict(row,ds=row['ds']+[program[0]]),certificate)
            report['proofs'].append(dict(parameters=list(map(str,sol)),program=program,
                                          path=certificate['path'],defs=defs))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT/'data/tasks.json')
    parser.add_argument('--id', default='p15')
    parser.add_argument('--first', type=int, nargs=3, default=(0,1,0))
    parser.add_argument('--second', type=int, nargs=3, default=(3,5,1))
    args = parser.parse_args()
    row = next((r for r in json.loads(args.tasks.read_text()) if r['id']==args.id),None)
    if not row or row['mode'] != 'perp':
        parser.error('expected the id of a perpendicularity task')
    print(json.dumps(solve(row,[args.first,args.second]),indent=1))
