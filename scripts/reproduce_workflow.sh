#!/usr/bin/env bash
# Regenerate the main workflow; preserve original autonomous outputs and raw data.
set -euo pipefail
cd "$(dirname "$0")/.."
uv run --no-sync python scripts/make_data_readme_stats.py
uv run --no-sync python scripts/m0_m1_did.py
uv run --no-sync python scripts/m2_event_study.py
uv run --no-sync python scripts/m3_robustness.py
uv run --no-sync python verification/recompute_headline.py > results/headline_recheck.txt
uv run --no-sync python scripts/build_validated_analysis.py
