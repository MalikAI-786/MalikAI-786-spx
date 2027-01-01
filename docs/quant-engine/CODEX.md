# Codex task brief — SPX quant engine

You are implementing the `quant/` package described in
[PLAN.md](PLAN.md). Read PLAN.md fully first, then the root `AGENTS.md`.
The acceptance tests in `tests/quant/` define the API; this file defines the
rules of the job.

## The one command

```
bash scripts/quant_check.sh
```

Work until it prints `QUANT CHECK: PASS`. Do not report the job done before
that. Never edit `tests/quant/` or `scripts/quant_check.sh` to get there; if a
test looks wrong, stop and say which one and why.

## What to build (in this order)

1. `quant/evt.py` — `log_return`, `select_windows`, `fit_gpd`, `tail_prob`
   (tests: `tests/quant/test_evt.py`).
2. `quant/risk.py` — `kelly_fraction`, `position_fraction`, `spread_edge`,
   `decide` (tests: `tests/quant/test_risk.py`).
3. `quant/declog.py`, `quant/engine.py`, `quant/backtest.py`, `quant/cli.py`
   (tests: `tests/quant/test_backtest.py`).
4. `quant/data/` — a loader for a daily history CSV with columns
   `date,open,close,vix,event`, plus `quant/data/PROVENANCE.md` naming the
   source, the download date and the exact URL of every committed data file.
5. `docs/quant-engine/BACKTEST.md` — the output of
   `python3 -m quant.cli backtest --csv <file> --json` on real history, with
   the caveats from PLAN.md ("Known gaps") repeated above the numbers.

Default parameters are in PLAN.md. Keep them as named module constants.

## Hard rules

- Python standard library only. No numpy, scipy, pandas, requests.
- Network code is allowed only under `quant/data/`. The core modules must run
  offline and deterministically.
- Never touch `ledger/`, `dashboard/`, `scripts/render_paper.py`,
  `scripts/accountability_track.py` or `scripts/SKILL.md`. The gate checks.
- Never send email, post anywhere, or place or describe an order. This is a
  paper model. No order-entry wording in code, comments or docs.
- No invented numbers. Committed price history must be real and sourced; if
  the source cannot be reached, commit no data, leave step 5 undone and say
  so. Synthetic rows live only in `tests/quant/conftest.py`.
- Every output carries `credit_is_assumed: true` and a `basis` string that
  starts with `SYNTHETIC`, until a real options quote feed exists.
- Every analyzed day is logged: TRADE, SKIP and VETO alike, with a reason.
- No look-ahead: a day's decision may read only rows dated before it.
- The repository is public: no secrets, API keys, personal data or email
  addresses in any file.
- `AGENTS.md` and `README.md` at the root are generated; do not edit them.
- Commit on the branch you were started on. Do not force-push and do not
  open a pull request unless asked.

## Stop and report instead of guessing when

- a test contradicts PLAN.md;
- the history source is unreachable or its licence forbids redistribution;
- passing the gate would need a third-party package or a protected file;
- the real-history backtest shows fewer than 30 trades (report it as
  inconclusive; do not tune parameters to produce a better number).

## Out of scope (owner decisions)

Changing the published morning paper, wiring the engine into the daily run,
adding an options quote feed, and anything involving real orders.

## Prompt to paste into Codex

> Read docs/quant-engine/CODEX.md and docs/quant-engine/PLAN.md, then
> implement the `quant/` package so that `bash scripts/quant_check.sh` prints
> `QUANT CHECK: PASS`. Follow every hard rule in CODEX.md. Do not modify
> tests/quant or scripts/quant_check.sh. When finished, report the gate
> output, the files you added, and anything you stopped on.
