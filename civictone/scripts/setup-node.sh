#!/usr/bin/env bash
set -euo pipefail

project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
node_version=22.16.0
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) platform=linux-x64 ;;
  Linux-aarch64) platform=linux-arm64 ;;
  Darwin-x86_64) platform=darwin-x64 ;;
  Darwin-arm64) platform=darwin-arm64 ;;
  *) echo "Unsupported Node.js platform: $(uname -s)-$(uname -m)" >&2; exit 1 ;;
esac
archive="node-v${node_version}-${platform}.tar.xz"
install_dir="$project_root/.tools/node-v${node_version}-${platform}"
if [[ ! -x "$install_dir/bin/npm" ]]; then
  temporary_dir=$(mktemp -d)
  trap 'rm -rf "$temporary_dir"' EXIT
  base_url="https://nodejs.org/dist/v${node_version}"
  curl --fail --location --silent --show-error "$base_url/$archive" -o "$temporary_dir/$archive"
  curl --fail --location --silent --show-error "$base_url/SHASUMS256.txt" -o "$temporary_dir/SHASUMS256.txt"
  awk -v archive="$archive" '$2 == archive { print }' "$temporary_dir/SHASUMS256.txt" > "$temporary_dir/checksum.txt"
  if [[ ! -s "$temporary_dir/checksum.txt" ]]; then
    echo "Official checksum for $archive was not found" >&2
    exit 1
  fi
  (cd "$temporary_dir" && sha256sum --check checksum.txt)
  mkdir -p "$project_root/.tools"
  tar -xJf "$temporary_dir/$archive" -C "$project_root/.tools"
fi
printf 'Node.js and npm are ready. Run:\n  source scripts/use-node.sh\n'
