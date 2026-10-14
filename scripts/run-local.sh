#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ -n "${MEDLENS_PYTHON:-}" ]; then
    medlens_python="$MEDLENS_PYTHON"
elif [ -x .runtime312/bin/python ]; then
    medlens_python=.runtime312/bin/python
else
    medlens_python=.venv/bin/python
fi
exec "$medlens_python" -m uvicorn backend.main:app --host 127.0.0.1 --port "${PORT:-8000}"
