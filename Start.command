#!/bin/bash
set -eu
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3,13))'; then
  echo "Install Python 3.13 from python.org first. 请先安装 Python 3.13。"
  exit 1
fi
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
if ! cmp -s requirements-lock.txt .venv/installed.txt; then
  .venv/bin/python -m pip install -r requirements-lock.txt
  cp requirements-lock.txt .venv/installed.txt
fi
.venv/bin/python -m pip check
if [ "${1:-}" = "--check" ]; then
  .venv/bin/python -c 'from auditor.app import app; import pypdf; print(app.title, app.version)'
  exit 0
fi
echo 'Open http://127.0.0.1:8769/ · 按 Control+C 停止服务'
exec .venv/bin/python -m uvicorn auditor.app:app --host 127.0.0.1 --port 8769 --no-access-log
