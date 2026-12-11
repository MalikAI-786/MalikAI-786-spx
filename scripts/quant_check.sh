#!/usr/bin/env bash
# Single pass/fail gate for the quant engine. Run from the repo root:
#   bash scripts/quant_check.sh
# Exit 0 means every check passed. Used by Codex (see docs/quant-engine/CODEX.md).
set -u
cd "$(dirname "$0")/.."
fail=0
step() { printf '\n== %s\n' "$1"; }

step "1/5 acceptance tests"
if command -v pytest >/dev/null 2>&1; then pytest tests/quant -q || fail=1; else python3 -m pytest tests/quant -q || fail=1; fi

step "2/5 stdlib only (no third-party imports in quant/)"
if grep -RInE '^\s*(import|from)\s+(numpy|scipy|pandas|requests|sklearn|statsmodels)\b' quant 2>/dev/null; then
  echo "FAIL: third-party import found"; fail=1
else echo ok; fi

step "3/5 no network code outside quant/data/"
if grep -RInE '\b(urllib|http\.client|socket|requests)\b' quant --include='*.py' 2>/dev/null | grep -v '^quant/data/'; then
  echo "FAIL: network code in core modules"; fail=1
else echo ok; fi

step "4/5 banned phrases and order-entry language"
if grep -RIniE 'option alpha|tastytrade|trade at|signal to enter|place (the|an) order|buy to open|sell to open' quant docs/quant-engine/BACKTEST.md 2>/dev/null; then
  echo "FAIL: banned phrase found"; fail=1
else echo ok; fi

step "5/5 ledger and publication files untouched"
base=$(git merge-base HEAD "${QUANT_BASE:-origin/claude/stock-prediction-email-tab-n2l5gh}" 2>/dev/null || echo HEAD)
changed=$( { git diff --name-only "$base" -- ledger dashboard scripts/render_paper.py scripts/accountability_track.py scripts/SKILL.md; git status --porcelain -- ledger dashboard | awk '{print $2}'; } | sort -u)
if [ -n "$changed" ]; then echo "FAIL: protected files changed:"; echo "$changed"; fail=1; else echo ok; fi

echo
if [ "$fail" -eq 0 ]; then echo "QUANT CHECK: PASS"; else echo "QUANT CHECK: FAIL"; fi
exit "$fail"
