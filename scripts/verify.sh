#!/usr/bin/env bash
set -euo pipefail

echo "=== EO-0001 Readiness Test — Verification ==="

# Use the available python3 (or fall back to python)
PYTHON="${PYTHON:-python3}"

# Ensure pytest dependencies are available
echo "[0/4] Installing test dependencies..."
"$PYTHON" -m pip install -q pygments || { echo "FAIL: pip install failed" >&2; exit 1; }
echo "  Dependencies installed."

# 1. Check project files exist
echo "[1/4] Checking project structure..."
for f in PROJECT.md AGENTS.md app/__init__.py app/main.py tests/__init__.py tests/test_api.py; do
    if [ ! -f "$f" ]; then
        echo "FAIL: Missing $f" >&2
        exit 1
    fi
done
echo "  All project files present."

# 2. Run Python syntax check
echo "[2/4] Checking Python syntax..."
"$PYTHON" -m py_compile app/main.py || { echo "FAIL: Syntax error in app/main.py" >&2; exit 1; }
"$PYTHON" -m py_compile tests/test_api.py || { echo "FAIL: Syntax error in tests/test_api.py" >&2; exit 1; }
echo "  Syntax OK."

# 3. Import test
echo "[3/4] Testing app import..."
"$PYTHON" -c "from app.main import create_app; app = create_app(); print('Import OK')" || { echo "FAIL: Import error" >&2; exit 1; }
echo "  Import OK."

# 4. Run test suite
echo "[4/4] Running tests..."
"$PYTHON" -m pytest tests/ -v || { echo "FAIL: Tests failed" >&2; exit 1; }
echo "  Tests passed."

echo "=== All verification checks passed ==="
