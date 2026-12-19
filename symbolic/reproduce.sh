#!/bin/sh
set -eu
cd "$(dirname "$0")"
py=${PYTHON:-python3}
"$py" -c 'import sympy'
"$py" -m unittest -v
"$py" run.py --jobs "${JOBS:-1}" --output results.jsonl > run.log
"$py" audit.py
"$py" audit_two.py
