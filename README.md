<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://malikai-786.github.io/assets/brand/banners/malikai-786-spx/banner-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://malikai-786.github.io/assets/brand/banners/malikai-786-spx/banner-light.png">
    <img alt="Research Instrument — Yasir A. Malik" src="https://malikai-786.github.io/assets/brand/banners/malikai-786-spx/banner-light.png" width="100%">
  </picture>
</p>

# Research instrument

A governed, fully instrumented decision pipeline, built to study AI decision
quality with markets as the test bed.

I needed a system where a machine makes a call, the call is recorded before the
outcome is known, and the record cannot be quietly revised afterwards. Markets
provide exactly that: a daily decision with an unambiguous answer a few hours
later.

So the interesting part is not the trading. It is the governance scaffolding
around it — a five-bucket scored model, calibration against a rolling ledger,
cross-checks across three independent AI sources, an append-only ledger, and
integrity hashes so a prediction cannot be edited after the fact. It is the
control environment I argue for in writing, built so that I have to live inside
it.

> ## DISCLAIMER
>
> **This project is for educational and research purposes only. It is NOT
> investment advice, NOT a recommendation, and NOT an offer to buy or sell any
> security. No compensation flows are associated with this project. Past
> performance does not indicate future results. Options trading involves
> substantial risk of loss. Do not act on signals produced by this system with
> real money.**

## How it runs

At 9:00 AM ET on US trading days it runs the five-bucket model (futures, macro,
news, international, sentiment), scores a composite with a calibration overlay
from a rolling ten-day ledger, writes a morning report, updates the public
dashboard, and drafts the 9:30 AM email. At 4:15 PM ET it determines the
outcome, updates the running ledger, and drafts a close-of-day email.

## Tech stack

- **Python** — the trackers, the ledger utilities, and a standard-library-only
  analytics package
- **bash** — the pre-flight check that runs before the morning pipeline
- **Claude Code skills** — the morning, close, accountability and portfolio
  procedures are written as versioned skill files under `scripts/`
- **GitHub Actions** — an integrity audit over the ledger, and a manual-only
  sync to the dashboard repository
- **GitHub Pages** — the public dashboard, published from
  [index007.html](https://github.com/MalikAI-786/index007.html)

## Running it offline

```bash
git clone https://github.com/MalikAI-786/MalikAI-786-spx.git
cd MalikAI-786-spx

# Weekly outlook against the synthetic fixture — no market-data host needed
python scripts/portfolio_track.py --fixture tests/fixtures/prices.json --dry-run

# Rebuild the public accountability summary from the append-only ledger
python scripts/accountability_track.py build
```

`tests/fixtures/prices.json` is a seeded synthetic series, not market data.
Account setup for the two repositories is in
[`GITHUB-SETUP.md`](GITHUB-SETUP.md).

## Layout

| Path | What it is |
| --- | --- |
| `scripts/` | The skill files, the close, accountability, portfolio and lessons-learned trackers, and the pre-flight check |
| `analytics/` | Risk metrics and a correlated Monte Carlo, ported from my 2021 Columbia FinTech coursework |
| `ledger/` | Append-only signal, paper P&L and accountability ledgers |
| `sources/` | Adapters, model cards and an agreement index for three AI peer sources. **Placeholder wiring** — all three abstain until they are switched on |
| `audits/` | The self-audit memo behind the v5.0 redesign |
| `docs/` | Ledger and portfolio schemas, analytics provenance, the proposed daily risk controls |
| `portfolio/` | The outlook basket — tickers and percentage weights only |
| `SPX-Reports/` | Dated morning and close reports |
| `dashboard/` | The performance page and the public-safe JSON behind it |
| `tests/fixtures/` | The synthetic price series used for offline runs |

## Documentation

- [`audits/AUDIT-MEMO-v5.0.md`](audits/AUDIT-MEMO-v5.0.md) — the self-audit of
  v4.1 that produced the v5.0 redesign
- [`docs/LEDGER-SCHEMA.md`](docs/LEDGER-SCHEMA.md) — every ledger column and the
  invariants enforced on it
- [`docs/PORTFOLIO-SCHEMA.md`](docs/PORTFOLIO-SCHEMA.md) — the weekly outlook:
  what goes in, what is public, what is never committed
- [`docs/ANALYTICS-PROVENANCE.md`](docs/ANALYTICS-PROVENANCE.md) — which
  notebook each number traces back to
- [`docs/daily-risk-control-v1.md`](docs/daily-risk-control-v1.md) — proposed
  risk and publication gates; paper trading only
- [`sources/README.md`](sources/README.md) — why the AI peers replaced the
  human ones, and their current status

## License

[MIT](LICENSE) — Copyright (c) 2026 Yasir A. Malik. Questions:
[open an issue](https://github.com/MalikAI-786/MalikAI-786-spx/issues).

---

<sub>[Profile](https://github.com/MalikAI-786) · [Site](https://malikai-786.github.io) · [Brand system](https://malikai-786.github.io/brand.html) · [Newsletter](https://proofoverpromise.substack.com) · [LinkedIn](https://linkedin.com/in/yasiramalik)</sub>

<sub><b>Yasir A. Malik</b> · Audit · Risk · Governance · Newark, NJ · NYC metro</sub>
