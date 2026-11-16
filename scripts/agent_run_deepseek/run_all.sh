#!/usr/bin/env bash
# Reproduce results/agent_run_deepseek/ from data/raw/data.csv (read-only).
# Usage: bash scripts/agent_run_deepseek/run_all.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=.venv/bin/python
OUT=results/agent_run_deepseek
rm -f "$OUT/run_log.txt"
{
  echo "run: $(date '+%Y-%m-%d %H:%M:%S') local"
  echo "interpreter: $($PY -V 2>&1)"
  echo "random seed: 20261116 (no stochastic step in this run)"
  echo "model calls: none. This analysis makes no LLM/API calls, so there is no prompt/output to log."
  echo "agent model: DeepSeek V4.1 Flash Free (plan.md names GLM-5.3-Flash Free; see choices.md)"
} > "$OUT/run_log.txt"
$PY scripts/agent_run_deepseek/00_descriptives.py  > "$OUT/log_00_descriptives.txt"
$PY scripts/agent_run_deepseek/01_m0.py            > "$OUT/log_01_m0.txt"
$PY scripts/agent_run_deepseek/02_m1.py            > "$OUT/log_02_m1.txt"
$PY scripts/agent_run_deepseek/03_m2.py            > "$OUT/log_03_m2.txt"
$PY scripts/agent_run_deepseek/04_m3.py            > "$OUT/log_04_m3.txt"
$PY scripts/agent_run_deepseek/05_tables.py        > "$OUT/log_05_tables.txt"
echo "done: outputs in $OUT"
