#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
python_bin="${GHOSTBUS_PYTHON:-.venv/bin/python}"
"$python_bin" -m pytest -q
npm --prefix frontend run build
GHOSTBUS_PYTHON="$python_bin" npm --prefix frontend test
