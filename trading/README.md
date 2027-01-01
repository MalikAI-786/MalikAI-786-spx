# trading/ — paper account runner (Interactive Brokers)

Sends one capped SPX credit spread per day to an Interactive Brokers **paper**
account, using that morning's published setup and the real option quote.
There is no live mode in this code.

Educational project. Nothing here is investment advice.

## What it does each day

1. Reads `signals/latest.json` (the setup the morning paper published).
2. Refuses on a stand-down day, a stale signal, or anything over the caps.
3. Connects to IB Gateway, checks the login is paper-only, reads the quote
   for both legs and prices a limit at the mid.
4. Sends one limit order, waits two minutes, cancels it if unfilled.
5. Writes one line to a private log outside this repository.

SPX options settle in cash at the close, so there is no closing order.

## Hard limits (in `ticket.py`, covered by tests)

| Limit | Value |
|---|---|
| Contracts per day | 1 |
| Worst-case loss per day | $5,000 |
| Orders per day | 1 (a second run sends nothing) |
| Market credit floor | half the published target |
| Quote width | refused above 35% of the mid |
| Time window | 09:35 to 15:00 ET |
| Accounts | paper only (`DU…` ids, ports 4002 / 7497) |

A setup wider than the loss cap allows is refused, not resized.

## One-time setup (on a computer that stays on during market hours)

1. In IBKR Client Portal, open the paper account and note its login.
2. Install IB Gateway, log in with the **paper** login, and in
   Configure → Settings → API enable socket clients on port 4002.
3. `git clone` this repository, then `pip install ib_async`.
4. Check it without sending anything:
   `python3 -m trading.run_daily place --dry-run`
5. Schedule `python3 -m trading.run_daily place` for 09:45 ET on weekdays
   (cron or Task Scheduler), with the repository pulled first.

After the close: `python3 -m trading.run_daily settle --close <SPX close>`.
Progress: `python3 -m trading.run_daily status`.

## Before any live step

Twenty paper days must be on the log, and the results reviewed. A live
adapter with a per-order approval step is a separate piece of work and is
not in this repository.

## Tests

`pytest tests/trading`
