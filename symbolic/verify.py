"""Replay every positive with sparse integer coordinate polynomials. No factor matching."""
import json,itertools as it
from functools import lru_cache

def add(u,v):return u[0]+v[0],u[1]+v[1]
def sub(u,v):return u[0]-v[0],u[1]-v[1]
def conj(u):return u[0],-u[1]
def mul(u,v):return u[0]*v[0]-u[1]*v[1],u[0]*v[1]+u[1]*v[0]
def do(d,x):
    i,j,r,t=d[:4]
    den=d[4] if len(d)>4 else 2
    if j==-1:return conj(x[i])
    if j==-2:return add(x[i],sub(x[r],x[t]))
    a,b=mul((r,t),sub(x[j],x[i]))
    assert a%den==0 and b%den==0
    return add(x[i],(a//den,b//den))
def poly(v):
    f={(): (1,0)}
    for l in v:
        g={}
        for i,c in enumerate(l):
            if c==(0,0):continue
            for m,b in f.items():
                j=tuple(sorted(m+(i,)))
                g[j]=add(g.get(j,(0,0)),mul(c,b))
        f=g
    return f
def prod(q,r,theta,V):
    # product with conjugate phase, imaginary part must vanish
    def parts(a):
        if not a:return [[theta]]
        return [[sub(x[i],x[j]) if h==0 else conj(sub(x[i],x[j])) for x in V] for h,(i,j) in enumerate(a)]
    return parts(q)+[[conj(t) for t in u] for u in parts(r)]
def verify(row,proof):
    ds=row['ds']+[proof['d']]
    def loc(S,w):
        def z(i):return 4096*w[i]*(ds[-1][4] if len(ds[-1])>4 else 1)
        x=[(0,0),(z(0),0),(z(1),z(2))]
        for j,d in enumerate(ds,3):
            x.append(do(d,x) if j in S else (z(2*j-3),z(2*j-2)))
        return x
    n=3+len(ds);m=2*n-3
    @lru_cache(None)
    def cols(S):return [loc(S,[int(i==j) for j in range(m)]) for i in range(m)]
    @lru_cache(None)
    def test(S):return [loc(S,[(31+j)**4+11*j for j in range(m)])]
    full=tuple(range(3,n))
    q,r=row['goal'];theta=(0,1)
    if r:
        # select a nonzero coefficient of the constant phase, if needed
        if None in proof['path']:
            f=poly(prod(q,None,(1,0),cols(full))[:2])
            theta=next(t for t in f.values() if t!=(0,0))
    def holds(a,b,S):
        t=(1,0)
        for f in prod(a,b,theta,test(S)):t=mul(t,f[0])
        if t[1]:return False
        return all(not u[1] for u in poly(prod(a,b,theta,cols(S))).values())
    assert holds(q,r,full)
    if row['mode']=='circle':
        points=set(sum(q+r,[]))
        assert len(points)==4
        for i,j,k in it.combinations(points,3):assert any(v[1] for v in poly(prod([[i,j],[i,k]],None,(1,0),cols(full))[:2]).values())
    path=proof['path'];assert path[0]==q and path[-1]==r
    assert len(proof['weights'])==len(path)-1
    supports=[]
    for a,b,w in zip(path,path[1:],proof['weights']):
        assert w<=row['k']
        if 'required' in proof:
            S=tuple(ord(i)-65 for i in proof['required'][len(supports)])
            assert holds(a,b,S)
        else:S=next(S for j in range(w+1) for S in it.combinations(full,j) if holds(a,b,S))
        assert len(S)==w or proof.get('bound')
        supports.append(''.join(chr(65+i) for i in S))
    return supports
if __name__=='__main__':
    rows=json.load(open('tasks.json'));proofs=json.load(open('proofs.json'))
    hits=edges=0
    for row in rows:
        for proof in proofs[row['id']]:
            proof['defs']=verify(row,proof)
            hits+=1;edges+=len(proof['defs'])
    print(hits,'certificates',edges,'local polynomial checks')
    json.dump(proofs,open('certificates.json','w'),indent=1)
