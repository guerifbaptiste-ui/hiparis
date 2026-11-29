#!/usr/bin/env bash
# Source this file to make CivicTone's Python and pip available in this shell.
project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
if [[ ! -x "$project_root/.venv/bin/python" || ! -x "$project_root/.venv/bin/pip" ]]; then
  echo 'Run bash scripts/setup-python.sh first.' >&2
  return 1
fi
export PATH="$project_root/.venv/bin:$PATH"
python --version
pip --version
