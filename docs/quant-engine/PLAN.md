# Quant engine plan: a statistical edge test for the SPX Morning Paper

Status: PLAN ONLY. Nothing in this document is built yet. Educational
paper-trading research. Not investment advice.

## 1. What prompted this

The owner shared a public social-media post describing a trading bot and asked
for "something like this". The post claims a system that:

1. measures log returns of past windows, `r = ln(S_t / S_0)`, keeping only
   windows that resemble the current regime (volatility, hour, order flow);
2. prices the tail with a generalized Pareto model,
   `P(M > x) ~ p_u * [1 + xi * (x - u) / beta] ^ (-1 / xi)`;
3. trades only when model fair value beats the quoted price by a margin,
   sizes at quarter Kelly capped at 2% of the stack, vetoes thin or wide
   books, and logs every skip and veto alongside every trade.

### What we take from it, and what we do not

The post's profit figures are unverified marketing and end in a "reply for
access" pitch. We treat every number in it as unproven and copy none of them.
The method it describes is standard, sound risk engineering, and four ideas
are worth adopting:

| Idea | Why it improves the paper |
| --- | --- |
| A fitted tail probability instead of judgment scores | The five-bucket composite is hand-scored. Three recent setups sat within 0.05 of the stand-down line. |
| An explicit edge gate | Today a trade publishes when the composite crosses 0.30. It never asks whether the credit pays for the risk. |
| Fractional Kelly with a hard cap | "Half size" is currently a label, not a calculation. |
| Logging every skip and veto | The ledger already does this for stand-downs; the engine makes the reason machine-readable. |

What we do NOT build: live order placement, crypto prediction-market trading,
or anything that touches real money. That would break this repository's
educational-only rule and is the owner's decision, not an agent's.

## 2. Scope

A stdlib-only Python package, `quant/`, that for each trading day:

1. takes the futures-implied open, VIX and the day's event flag;
2. selects comparable past sessions (similar VIX);
3. fits a generalized Pareto tail to open-to-close log returns, separately for
   the up tail and the down tail;
4. computes the probability that each candidate short strike is breached at
   the close;
5. computes expected value per unit of spread width for the bear call and the
   bull put, and takes the better one;
6. returns TRADE, SKIP (no edge) or VETO (guard tripped), with a size and a
   reason, and appends the decision to a JSONL log.

A backtest runs the same function over history with no lookahead and reports
analyzed / skipped / vetoed / trades / wins / losses.

## 3. Known gaps (read before trusting any output)

1. **No live option quotes.** The post's edge test compares fair value with a
   quoted ask. This repository has no options feed; the paper uses a credit
   *target* of 20% of width. Until a quote source exists, the engine's "edge"
   is edge against an assumed credit, and every record carries
   `credit_is_assumed: true`. A real quote feed is an owner decision (cost,
   vendor).
2. **History source.** The fit needs daily SPX open and close plus VIX close
   for several years. Candidate public sources: Stooq daily OHLC (`^spx`) and
   FRED (`SP500`, `VIXCLS`). The builder must record the source URL, fetch
   date and row count in `quant/data/PROVENANCE.md`, and must stop and report
   if neither can be fetched. No synthetic or remembered prices in the
   committed dataset.
3. **Hold-to-close simplification.** Like the existing ledger, the backtest
   scores intrinsic value at the close and ignores intraday stops. It will
   overstate what a stop-following trader experiences on reversal days.
4. **Small-sample tails.** Conditioning on VIX shrinks the sample. Below a
   minimum number of exceedances the engine must fall back to the empirical
   frequency and say so in the record.
5. **A backtest is not evidence of future results.** The output is labelled
   SYNTHETIC everywhere, as the existing ledger is.

## 4. Architecture

```
quant/
  evt.py        log_return, select_windows, fit_gpd, tail_prob
  risk.py       kelly_fraction, position_fraction, decide
  engine.py     evaluate_day(history, open_px, vix, event) -> decision dict
  backtest.py   run(rows, ...) -> summary dict (no lookahead)
  declog.py     append_decision(path, record), REQUIRED_FIELDS
  cli.py        python3 -m quant.cli evaluate|backtest
  data/         fetch script, committed CSV, PROVENANCE.md
tests/quant/    acceptance tests (already written; they define the API)
scripts/quant_check.sh   the single pass/fail gate
```

Rules of the design:

- stdlib only (no numpy, scipy or pandas), so it runs in the scheduled session;
- core modules do no network I/O; only `quant/data/fetch_*.py` may;
- the engine never writes to `ledger/`; its log lives in `quant/log/`;
- deterministic: same inputs, same output.

## 5. Default parameters

| Parameter | Default | Source |
| --- | --- | --- |
| Tail threshold `u` | 90th percentile of the conditioned sample | common EVT practice |
| Minimum exceedances for a GPD fit | 30 | below this, empirical fallback |
| VIX similarity band | +/- 25% of today's VIX | design choice, to be tuned |
| Short / long strike | open +/- 1 sigma / +/- 1.5 sigma, rounded to 5 | existing paper rule |
| Assumed credit | 20% of width | existing paper rule |
| Minimum edge | 0.025 per unit width | the post's 2.5 cent margin, rescaled |
| Kelly multiplier / cap | 0.25 / 2% of stack | the post |
| Vetoes | event day (FOMC, CPI, PPI, jobs); VIX above 35; history too short | existing gates plus one new |

## 6. Phases

| Phase | Deliverable | Gate |
| --- | --- | --- |
| 0 | This plan, acceptance tests, check script (done in this commit) | tests fail only because `quant/` does not exist |
| 1 | `evt.py`, `risk.py`, `declog.py` | their tests pass |
| 2 | `engine.py`, `backtest.py`, `cli.py` | all of `tests/quant` passes |
| 3 | Data fetch + provenance + first real backtest report in `docs/quant-engine/BACKTEST.md` | owner reads the report |
| 4 | Shadow mode: the morning run logs the engine's decision beside the five-bucket call, publishes nothing new | 20 trading days of shadow log |
| 5 | Owner decides: keep as shadow, add an "engine says" line to the paper, or replace the composite | explicit owner approval in chat |

Phases 1 to 3 are the Codex job described in `CODEX.md`. Phases 4 and 5 change
what subscribers receive and are not delegated.

## 7. Decisions reserved for the owner

1. Whether to pay for an options quote feed (closes gap 1).
2. Whether the engine ever changes the published paper (phase 5).
3. Any move from paper to real orders. Not planned here.
