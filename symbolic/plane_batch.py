"""Run planar all-anchor batches for perpendicular, angle, and circle tasks."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from affine import ROOT


def valid_result(path, task_id, kind='plane'):
    try:
        result = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    if (result.get('id') != task_id or result.get('kind') != kind
            or not isinstance(result.get('records'), list)
            or not isinstance(result.get('proofs'), int)):
        return None
    return result


def run_task(row, args):
    task_id = row['id']
    result_path = args.output / f'{task_id}.json'
    log_path = args.output / f'{task_id}.log'
    status_path = args.output / f'{task_id}.status.json'
    existing = None if args.force else valid_result(result_path, task_id, args.solver)
    if existing is not None:
        return dict(id=task_id, status='existing', proofs=existing['proofs'],
                    templates=len(existing['records']),
                    successful_templates=sum(bool(r['proofs']) for r in existing['records']))
    command = [sys.executable, str(Path(__file__).with_name(f'{args.solver}.py')),
               '--tasks', str(args.tasks), '--id', task_id,
               '--engine', args.engine, '--jobs', str(args.anchor_jobs)]
    if args.solver == 'multi':
        command += ['--point', 'auto', 'auto', 'plane']
    started = time.perf_counter()
    timed_out = False
    with result_path.open('w') as stdout, log_path.open('w') as stderr:
        process = subprocess.Popen(command, stdout=stdout, stderr=stderr,
                                   start_new_session=True)
        try:
            returncode = process.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            if os.name == 'nt':
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(process.pid)],
                               capture_output=True)
            else:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            returncode = process.returncode
    seconds = time.perf_counter() - started
    result = valid_result(result_path, task_id, args.solver) if returncode == 0 else None
    status = 'timeout' if timed_out else 'completed' if result is not None else 'failed'
    record = dict(id=task_id, status=status, seconds=round(seconds, 3),
                  returncode=returncode)
    if result is not None:
        record.update(proofs=result['proofs'], templates=len(result['records']),
                      successful_templates=sum(bool(r['proofs']) for r in result['records']),
                      solver_seconds=result['seconds'])
    status_path.write_text(json.dumps(record, indent=1) + '\n')
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tasks', type=Path, default=ROOT / 'data/tasks.json')
    parser.add_argument('--ids', nargs='+')
    parser.add_argument('--solver', choices=('plane', 'multi'), default='plane')
    parser.add_argument('--modes', nargs='+', choices=('perp', 'angle', 'circle'),
                        default=['perp'])
    parser.add_argument('--engine', choices=('sympy', 'singular', 'maple'), default='singular')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--anchor-jobs', type=int, default=1)
    parser.add_argument('--timeout', type=float, default=2400)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()
    if min(args.jobs, args.anchor_jobs) < 1 or args.timeout <= 0:
        parser.error('jobs and anchor-jobs must be positive and timeout must be positive')
    if args.solver == 'plane' and args.modes != ['perp']:
        parser.error('plane solver only accepts --modes perp')
    rows = json.loads(args.tasks.read_text())
    rows = [row for row in rows if row['mode'] in args.modes]
    if args.ids is not None:
        selected = set(args.ids)
        rows = [row for row in rows if row['id'] in selected]
        if len(rows) != len(selected):
            parser.error('unknown or ineligible task id')
    args.output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    records_by_id = {}
    summary_path = args.output / 'summary.json'
    if summary_path.exists():
        previous = json.loads(summary_path.read_text())
        records_by_id = {record['id']: record for record in previous['records']}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(run_task, row, args): row['id'] for row in rows}
        for future in as_completed(futures):
            task_id = futures[future]
            try:
                record = future.result()
            except Exception as error:
                record = dict(id=task_id, status='runner-error', error=str(error))
            records_by_id[task_id] = record
            ordered = sorted(records_by_id.values(), key=lambda item: int(item['id'][1:]))
            summary = dict(tasks=len(ordered), selected=len(rows), solver=args.solver,
                           modes=args.modes,
                           selected_seconds=round(time.perf_counter()-started, 3),
                           records=ordered)
            summary_path.write_text(json.dumps(summary, indent=1) + '\n')
            print(json.dumps(record), flush=True)
    return any(records_by_id[row['id']]['status'] not in ('completed', 'existing') for row in rows)


if __name__ == '__main__':
    raise SystemExit(main())
