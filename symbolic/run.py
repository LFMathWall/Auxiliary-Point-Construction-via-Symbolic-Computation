"""Generate results using tasks.json only. Reference answers are read by audit.py."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
from labels import ALL, rational
from geometry import Problem
from propagate import witness

ROOT = Path(__file__).resolve().parent.parent


def run_task(args):
    row, single = args
    start = perf_counter()
    p = Problem(row)
    records = []
    for line in ([single] if single else p.templates()):
        result, exclude, graph = p.solve(line)
        paths = []
        for key in ([None] if result is ALL else sorted(result)):
            path = witness(graph, p.q, p.r, lambda g: g is ALL or (key is not None and key in g))
            t = ('all' if key is None else
                 (str(rational(key)) if not key[0] else list(key)))
            paths.append(dict(t=t, path=path))
        records.append(dict(line=line, collisions=sorted(str(rational(f)) for f in exclude),
                            proofs=paths))
    return dict(id=row['id'], already=p.already, records=records,
                seconds=round(perf_counter()-start, 4))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT/'data'/'tasks.json')
    parser.add_argument('--id', nargs='+')
    parser.add_argument('--line', type=int, nargs=3)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    rows = json.loads(args.tasks.read_text())
    if args.id:
        rows = [row for row in rows if row['id'] in args.id]
        if len(rows) != len(set(args.id)):
            parser.error('missing or duplicate task')
    start = perf_counter()
    stream = args.output.open('w') if args.output else None
    jobs = [(row, args.line) for row in rows]
    pool = ProcessPoolExecutor(args.jobs) if args.jobs>1 else None
    try:
        for n, r in enumerate((pool.map(run_task, jobs) if pool else map(run_task, jobs)), 1):
            if stream:
                print(json.dumps(r, separators=(',', ':')), file=stream, flush=True)
                if n % 10 == 0 or n == len(rows):
                    print(n, round(perf_counter()-start, 2), flush=True)
            else:
                if not args.line:
                    r['records'] = [v for v in r['records'] if v['proofs']]
                print(json.dumps(r))
    finally:
        if stream:
            stream.close()
        if pool:
            pool.shutdown()


if __name__ == '__main__':
    main()
