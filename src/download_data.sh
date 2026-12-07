#!/usr/bin/env bash
# Download the raw dataset (3 files, ~3.8 MB in total) into ./data/raw
# Source: https://github.com/martj42/international_results (CC0 1.0)
# NOTE: goalscorers.csv is deliberately NOT downloaded (3.4 MB): with it the
# total would be 7.2 MB, above the 5 MB limit of the project.
set -euo pipefail
BASE="https://raw.githubusercontent.com/martj42/international_results/master"
mkdir -p data/raw
for f in results shootouts former_names; do
  curl -sSL -o "data/raw/$f.csv" "$BASE/$f.csv"
done
echo "Download date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
ls -l data/raw
echo "Total size (bytes): $(cat data/raw/*.csv | wc -c)"
