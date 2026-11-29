#!/usr/bin/env bash
set -euo pipefail

project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$project_root"
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  mkdir -p .tools
  curl --fail --location --silent --show-error https://bootstrap.pypa.io/pip/pip.pyz -o .tools/pip.pyz
  .venv/bin/python .tools/pip.pyz install pip
fi
.venv/bin/python -m pip install -r requirements.txt
printf 'Python dependencies are ready. Run:\n  source scripts/use-python.sh\n'
