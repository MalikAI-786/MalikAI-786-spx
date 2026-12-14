# Daily SPX risk and publication controls

Status: proposed research controls; paper trading only. No order execution.

## Risk gates
- Separate market score from trade eligibility. Missing or stale critical market data, unknown brokerage equity/buying power, open exposure or realized loss: BLOCKED.
- Use dedicated, user-approved trading capital only; exclude household reserves, retirement assets, business operating funds and borrowed funds. No account balance is assumed to be risk capital.
- Defined-risk structures only. For a credit spread, theoretical max loss = (strike width - net credit) * 100 * contracts + fees. Debit spread max loss = debit * 100 * contracts + fees. Include slippage and all concurrent exposure in budget checks. No naked selling, no averaging down. No automatic orders.
- Require user-approved per-trade, daily and weekly limits; no default live allocation. Paper-trade until current broker positions and loss limits are independently verified. Stop when limit is reached or data is stale.
- At 9:30 ET opening range is not yet known; mark confirmation pending. Never use later data in a morning forecast. No current strike examples unless timestamped option chain is verified. Neutral score is not evidence of a profitable short-volatility strategy.

## Reporting and audit
- Check exchange calendar and session time. Record source URLs, quote timestamps, data coverage, model version, raw bucket scores and deterministic weighted arithmetic. Score missing critical inputs as unavailable rather than inventing numbers.
- Compare only peer forecasts for the identical session and cutoff; missing peers are null. Historical peer scores are not today's inputs. Compute mean and dispersion on eligible scores, disclose sample size.
- Archive dated sanitized research reports in SPX-Reports/; never overwrite original forecast after outcome. Distinguish proposed paper setups from confirmed actual fills. Record outcomes separately, fees and slippage, direction accuracy, drawdown, sample size and baseline. Do not backfill a morning prediction from later quotes.
- Public GitHub must never contain account balances, personal email content, actual private brokerage fills, credentials, account IDs or personal risk limits. Archive public market analysis and hypothetical setups only; keep private records in authenticated systems and private email.
- Confirm commit and public URL before claiming publication; if Pages cannot be verified, email the confirmed GitHub file link. If GitHub write fails, send private report with clear failure notice. Avoid duplicate dated reports and email sends.
