"""Exact QQ polynomial ideals backed by a persistent Maple process."""
from functools import lru_cache
import math
import os
import re
import shutil
import subprocess
import time

import sympy as sp

from ideals import Label


class MapleBasis:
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


class MapleRing:
    def __init__(self, *symbols):
        if not symbols or len(set(symbols)) != len(symbols):
            raise ValueError('need distinct variables')
        self.vars = symbols
        self.names = tuple(map(str, symbols))
        self.locals = dict(zip(self.names, symbols))
        self.empty = Label(self, frozenset())
        self.all = Label(self, frozenset([((), sp.Integer(1))]))
        executable = os.environ.get('MAPLE') or shutil.which('cmaple')
        if not executable:
            raise RuntimeError('Maple cmaple executable not found')
        self.process = subprocess.Popen(
            [executable, '-q'], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        self.counter = 0
        self.calls = dict(gb=0, intersection=0, eliminate=0, reduce=0)
        self.seconds = 0.0
        self._execute([f'interface(prettyprint=0):',
                       f'interface(screenwidth=infinity):', 'with(Groebner):'])

    def _execute(self, commands):
        if self.process.poll() is not None:
            raise RuntimeError(f'Maple terminated: {self.process.stderr.read()}')
        started = time.perf_counter()
        marker = f'__MAPLE_DONE_{self.counter}__'
        self.counter += 1
        payload = '\n'.join(list(commands) + [f'printf("{marker}\\n");', ''])
        self.process.stdin.write(payload)
        self.process.stdin.flush()
        lines = []
        while True:
            line = self.process.stdout.readline()
            if not line:
                error = self.process.stderr.read()
                raise RuntimeError(f'Maple terminated: {error}')
            line = line.strip()
            if line == marker:
                break
            if line and not line.startswith('>'):
                lines.append(line)
        self.seconds += time.perf_counter()-started
        if any(line.startswith(('Error', 'Warning')) for line in lines):
            raise RuntimeError('Maple error: '+'\n'.join(lines))
        return lines

    def _poly(self, polynomial):
        text = sp.sstr(sp.expand(polynomial)).replace('**', '^')
        return re.sub(r'\^(\d+)', r'^(\1)', text)

    def _list(self, polynomials):
        return ','.join(self._poly(p) for p in polynomials) or '0'

    def _parse(self, lines):
        out = []
        for line in lines:
            if not line.startswith('P:'):
                raise RuntimeError(f'unexpected Maple output: {line}')
            polynomial = sp.sympify(line[2:].replace('^', '**'), locals=self.locals)
            if polynomial.free_symbols.difference(self.vars):
                raise ValueError(f'unexpected Maple polynomial: {line[2:]}')
            if polynomial:
                out.append(sp.expand(polynomial))
        return tuple(out)

    @lru_cache(maxsize=16384)
    def gb(self, generators):
        self.calls['gb'] += 1
        n = self.counter
        ordered = sorted(generators, key=sp.default_sort_key)
        lines = self._execute([
            f'G{n}:=Basis([{self._list(ordered)}], plex({",".join(self.names)})):',
            f'for j{n} from 1 to nops(G{n}) do printf("P:%a\\n", G{n}[j{n}]); end do;',
            f'unassign(\'G{n}\');',
        ])
        return MapleBasis(self, self._parse(lines))

    def basis(self, generators):
        return tuple(self.gb(frozenset(generators)))

    def eliminate(self, t, generators):
        self.calls['eliminate'] += 1
        n = self.counter
        t_name = f'selector{n}'
        temporary = sp.Symbol(t_name)
        lifted = [sp.expand(p.subs(t, temporary)) for p in generators]
        order = ','.join((t_name,)+self.names)
        lines = self._execute([
            f'E{n}:=Basis([{self._list(lifted)}], plex({order})):',
            f'for j{n} from 1 to nops(E{n}) do '
            f'if not has(E{n}[j{n}], {t_name}) then printf("P:%a\\n", E{n}[j{n}]) end if; end do;',
            f'unassign(\'E{n}\');',
        ])
        return self._parse(lines)

    @lru_cache(maxsize=8192)
    def intersection(self, a, b):
        if a == b or not a or b == (1,):
            return a
        if not b or a == (1,):
            return b
        self.calls['intersection'] += 1
        t = sp.Dummy('selector')
        return self.eliminate(t, [t*p for p in a]+[(1-t)*p for p in b])

    def dimension(self, polynomials):
        values = [p for p in polynomials if p]
        if not values:
            return len(self.vars)
        if any(not p.free_symbols for p in values):
            return -1
        n = self.counter
        lines = self._execute([
            f'I{n}:=[{self._list(values)}]:',
            f'printf("D:%a\\n", HilbertDimension(I{n}, plex({",".join(self.names)})));',
            f'unassign(\'I{n}\');',
        ])
        if len(lines) != 1 or not lines[0].startswith('D:'):
            raise RuntimeError('unexpected Maple output: '+'\n'.join(lines))
        value = lines[0][2:].strip()
        return math.inf if value == 'infinity' else int(value)

    def reduce(self, polynomials, polynomial):
        self.calls['reduce'] += 1
        values = [p for p in polynomials if p]
        if not values:
            return sp.expand(polynomial)
        n = self.counter
        lines = self._execute([
            f'G{n}:=[{self._list(values)}]:',
            f'printf("P:%a\\n", NormalForm({self._poly(polynomial)}, G{n}, plex({",".join(self.names)})));',
            f'unassign(\'G{n}\');',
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
