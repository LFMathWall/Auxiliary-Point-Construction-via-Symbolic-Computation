#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p ../results ../readable_proofs
py=${PYTHON:-python3}
"$py" -c 'import sympy'
"$py" -m unittest -v
"$py" run.py --jobs "${JOBS:-1}" --output ../results/results.jsonl > ../results/run.log
"$py" audit.py
"$py" audit_two.py
