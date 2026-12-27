#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Docs and static files only: JSON/SVG parse, Markdown/HTML links resolve.
python3 -I scripts/check_files.py

# The hub packs dist. A verify-only build records that the checks passed.
mkdir -p dist
printf 'CI passed\n' > dist/ci-result.txt
