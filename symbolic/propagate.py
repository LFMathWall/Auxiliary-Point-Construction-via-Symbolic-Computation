"""Finite symbolic reachability. Labels implement | (union), & (intersection).
An undirected graph is a mapping {vertex: {neighbor: label}}.
"""
from collections import deque


def link(graph, a, b, guard, empty):
    if guard == empty or a == b:
        return
    value = graph[a].get(b, empty) | guard
    graph[a][b] = graph[b][a] = value


def warshall(graph, top, empty):
    """Boolean-semiring Warshall with symbolic sets, not individual parameters."""
    reach = {a: dict(adj) for a, adj in graph.items()}
    for a in reach:
        reach[a][a] = top
    for k in reach:
        via = [(a, w) for a, w in reach[k].items() if a != k]
        for i, (a, left) in enumerate(via):
            for b, right in via[:i]:
                if reach[a].get(b) != top:
                    link(reach, a, b, left & right, empty)
    return reach


def reachable(graph, source, top, empty):
    labels = {a: empty for a in graph}
    labels[source] = top
    queue = deque([source])
    while queue:
        a = queue.popleft()
        for b, guard in graph[a].items():
            value = labels[b] | (labels[a] & guard)
            if value != labels[b]:
                labels[b] = value
                queue.append(b)
    return labels


def horn(facts, rules, empty):
    """Directed positive Horn closure. Rules are (premises, conclusion, guard).
    The round bound holds pointwise even without canonical label representations.
    """
    rules = [(tuple(ps), q, g) for ps, q, g in rules]
    known = dict(facts)
    for ps, q, _ in rules:
        for p in ps + (q,):
            known.setdefault(p, empty)
    for _ in range(len(known)):
        prev = known.copy()
        for ps, q, g in rules:
            for p in ps:
                g = g & prev[p]
                if g == empty:
                    break
            known[q] = known[q] | g
        if known == prev:
            break
    return known


def witness(graph, start, target, accepts):
    """Read one path after propagation, without choosing any new parameters."""
    parent = {start: start}
    queue = deque([start])
    while queue:
        a = queue.popleft()
        if a == target:
            path = [a]
            while path[-1] != start:
                path.append(parent[path[-1]])
            return path[::-1]
        for b, g in graph[a].items():
            if b not in parent and accepts(g):
                parent[b] = a
                queue.append(b)
    raise ValueError("No path for this label")
