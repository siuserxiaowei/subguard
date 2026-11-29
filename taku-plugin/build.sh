#!/bin/bash
set -euo pipefail
out_dir=${1:?usage: build.sh OUTPUT_DIRECTORY}
plugin_dir=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out_dir"
out_dir=$(cd "$out_dir" && pwd)
zip_path="$out_dir/io.github.siuserxiaowei.subguard-1.0.0.zip"
rm -f "$zip_path" "$zip_path.sha256"
(cd "$plugin_dir" && zip -q -r "$zip_path" manifest.json mcp_server.py skills)
(cd "$out_dir" && shasum -a 256 "$(basename "$zip_path")" > "$(basename "$zip_path").sha256")
echo "Built $zip_path"
cat "$zip_path.sha256"
