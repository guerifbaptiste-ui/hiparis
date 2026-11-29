#!/usr/bin/env bash
# Source this file from the project root to add the local Node.js installation.
project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
node_bin=$(find "$project_root/.tools" -maxdepth 2 -type d -name bin -path '*/node-v22.16.0-*/bin' -print -quit 2>/dev/null)
if [[ -z "$node_bin" ]]; then
  echo 'Run bash scripts/setup-node.sh first.' >&2
  return 1
fi
export PATH="$node_bin:$PATH"
node --version
npm --version
