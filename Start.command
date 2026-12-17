#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/3.13/bin"
python=python3
if command -v python3.13 >/dev/null; then python=python3.13; fi
if [ -x .venv/bin/python ]; then python=.venv/bin/python; fi
if ! "$python" -c 'import sys; sys.exit(sys.version_info < (3,13))'; then
  echo "Install Python 3.13 from python.org first. 请先安装 Python 3.13。"
  exit 1
fi
if [ ! -x .venv/bin/python ]; then "$python" -m venv .venv; fi
if ! cmp -s requirements-lock.txt .venv/installed.txt; then
  .venv/bin/python -m pip install -r requirements-lock.txt
  cp requirements-lock.txt .venv/installed.txt
fi
.venv/bin/python -m pip check
exec .venv/bin/python -m auditor.launch "$@"
