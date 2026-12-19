"""Exact QQ polynomial ideals backed by a persistent Singular process."""
from functools import lru_cache
import os
import re
import shutil
import subprocess
import time

import sympy as sp

from ideals import Label


class SingularBasis:
    def __init__(self, backend, polynomials):
        self.backend = backend
        self.polynomials = polynomials
        self._dimension = None

    def __iter__(self):
        return iter(self.polynomials)

    @property
    def is_zero_dimensional(self):
        if self._dimension is None:
            self._dimension = self.backend.dimension(self.polynomials)
        return self._dimension == 0

    def reduce(self, polynomial):
        return None, self.backend.reduce(self.polynomials, polynomial)


class SingularRing:
    def __init__(self, *symbols):
        if not symbols or len(set(symbols)) != len(symbols):
            raise ValueError('need distinct variables')
        self.vars = symbols
        self.names = tuple(map(str, symbols))
        self.locals = dict(zip(self.names, symbols))
        self.empty = Label(self, frozenset())
        self.all = Label(self, frozenset([((), sp.Integer(1))]))
        executable = os.environ.get('SINGULAR') or shutil.which('Singular')
        if not executable:
            raise RuntimeError('Singular executable not found')
        self.process = subprocess.Popen(
            [executable, '-q', '--no-rc'], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.counter = 0
        self.calls = dict(gb=0, intersection=0, eliminate=0, reduce=0)
        self.seconds = 0.0
        self._execute([f"ring R=0,({','.join(self.names)}),lp;", 'option(redSB);', 'short=0;'])

    def _execute(self, commands):
        started = time.perf_counter()
        marker = f'__SINGULAR_DONE_{self.counter}__'
        self.counter += 1
        prefix = [] if self.counter == 1 else ['setring R;']
        payload = '\n'.join(prefix + commands + [f'print("{marker}");', ''])
        self.process.stdin.write(payload)
        self.process.stdin.flush()
        lines = []
        while True:
            line = self.process.stdout.readline()
            if not line:
                error = self.process.stderr.read()
                raise RuntimeError(f'Singular terminated: {error}')
            line = line.strip()
            if line == marker:
                break
            if line:
                lines.append(line)
        self.seconds += time.perf_counter()-started
        if any(line.startswith('?') for line in lines):
            raise RuntimeError('Singular error: '+'\n'.join(lines))
        return lines

    def _poly(self, polynomial):
        text = sp.sstr(sp.expand(polynomial)).replace('**', '^')
        return re.sub(r'\^(\d+)', r'^(\1)', text)

    def _parse(self, lines):
        out = []
        for line in lines:
            polynomial = sp.sympify(line.replace('^', '**'), locals=self.locals)
            if polynomial.free_symbols.difference(self.vars):
                raise ValueError(f'unexpected Singular polynomial: {line}')
            if polynomial:
                out.append(sp.expand(polynomial))
        return tuple(out)

    def _ideal(self, name, polynomials):
        values = ','.join(self._poly(p) for p in polynomials) or '0'
        return f'ideal {name}={values};'

    @lru_cache(maxsize=16384)
    def gb(self, generators):
        self.calls['gb'] += 1
        n = self.counter
        ordered = sorted(generators, key=sp.default_sort_key)
        lines = self._execute([
            self._ideal(f'I{n}', ordered),
            f'ideal G{n}=std(I{n});',
            f'for(int j{n}=1;j{n}<=size(G{n});j{n}=j{n}+1){{print(G{n}[j{n}]);}};',
            f'kill I{n}; kill G{n};',
        ])
        return SingularBasis(self, self._parse(lines))

    def basis(self, generators):
        return tuple(self.gb(frozenset(generators)))

    def eliminate(self, t, generators):
        self.calls['eliminate'] += 1
        n = self.counter
        t_name = f'selector{n}'
        temporary = sp.Symbol(t_name)
        lifted = [sp.expand(p.subs(t, temporary)) for p in generators]
        variables = ','.join((t_name,)+self.names)
        lines = self._execute([
            f'ring S{n}=0,({variables}),lp;',
            self._ideal(f'I{n}', lifted),
            f'ideal E{n}=eliminate(I{n},{t_name});',
            f'for(int j{n}=1;j{n}<=size(E{n});j{n}=j{n}+1){{print(E{n}[j{n}]);}};',
            'setring R;',
            f'kill S{n};',
        ])
        return self._parse(lines)

    @lru_cache(maxsize=8192)
    def intersection(self, a, b):
        if a == b or not a or b == (1,):
            return a
        if not b or a == (1,):
            return b
        self.calls['intersection'] += 1
        n = self.counter
        lines = self._execute([
            self._ideal(f'A{n}', a),
            self._ideal(f'B{n}', b),
            f'ideal J{n}=std(intersect(A{n},B{n}));',
            f'for(int j{n}=1;j{n}<=size(J{n});j{n}=j{n}+1){{print(J{n}[j{n}]);}};',
            f'kill A{n}; kill B{n}; kill J{n};',
        ])
        return self._parse(lines)

    def dimension(self, polynomials):
        n = self.counter
        lines = self._execute([
            self._ideal(f'I{n}', polynomials),
            f'ideal G{n}=std(I{n});',
            f'print(dim(G{n}));',
            f'kill I{n}; kill G{n};',
        ])
        return int(lines[-1])

    def reduce(self, polynomials, polynomial):
        self.calls['reduce'] += 1
        n = self.counter
        lines = self._execute([
            self._ideal(f'G{n}', polynomials),
            f'attrib(G{n},"isSB",1);',
            f'print(reduce({self._poly(polynomial)},G{n}));',
            f'kill G{n};',
        ])
        parsed = self._parse(lines)
        return parsed[0] if parsed else sp.S.Zero

    def close(self):
        process = getattr(self, 'process', None)
        if process is None or process.poll() is not None:
            return
        try:
            process.stdin.write('quit;\n')
            process.stdin.flush()
            process.wait(timeout=5)
        except (BrokenPipeError, subprocess.TimeoutExpired):
            process.kill()
            process.wait()
        finally:
            for stream in (process.stdin, process.stdout, process.stderr):
                stream.close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def label(self, equal=(), nonzero=()):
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
            t = sp.Dummy('selector')
            basis = self.eliminate(t, list(basis)+[1-t*h])
            if basis == (1,):
                return self.empty
            h = self.gb(frozenset(basis)).reduce(h)[1]
            if not h.free_symbols:
                h = sp.Integer(1)
        return Label(self, frozenset([(basis, h)]))
