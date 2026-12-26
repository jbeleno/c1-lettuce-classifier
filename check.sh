#!/bin/sh
# Everything that must pass before publishing: ./check.sh
set -eu
cd "$(dirname "$0")"

for python in 3.12 3.14; do
    echo "== Python $python"
    uv run --locked --isolated --extra training --python "$python" sh -c '
        ruff check . && ruff format --check . && mypy &&
        pytest -q --cov --cov-fail-under=90
    '
done

echo "== Page"
cd frontend
npm ci --no-audit --no-fund
npm run lint
npm test
npm run build
echo "All good"
