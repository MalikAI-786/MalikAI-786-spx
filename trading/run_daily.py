"""Daily paper-trading runner.

  python3 -m trading.run_daily place  [--signal signals/latest.json] [--port 4002] [--dry-run]
  python3 -m trading.run_daily settle --close 7405.98 [--date YYYY-MM-DD]
  python3 -m trading.run_daily status

The log is private and lives outside the repository (default
~/.spx-paper/log.jsonl, override with SPX_PAPER_LOG). One record per day:
orders, refusals and errors alike.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

from . import ticket as T

ET = ZoneInfo("America/New_York")
WINDOW = (dt.time(9, 35), dt.time(15, 0))
PAPER_DAYS_REQUIRED = 20


def log_path():
    return os.environ.get("SPX_PAPER_LOG") or os.path.expanduser("~/.spx-paper/log.jsonl")


def read_log():
    try:
        with open(log_path()) as fh:
            return [json.loads(l) for l in fh if l.strip()]
    except FileNotFoundError:
        return []


def append_log(rec):
    os.makedirs(os.path.dirname(log_path()), exist_ok=True)
    with open(log_path(), "a") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")


def load_signal(src):
    if src.startswith("https://"):
        with urllib.request.urlopen(src, timeout=20) as r:
            return json.load(r)
    with open(src) as fh:
        return json.load(fh)


def cmd_place(a, now=None):
    now = now or dt.datetime.now(ET)
    today = now.date().isoformat()
    if any(r.get("date") == today and r.get("kind") == "place" for r in read_log()):
        print("already ran today; nothing sent"); return 0
    rec = {"kind": "place", "date": today, "at": now.isoformat(timespec="seconds")}
    try:
        if not WINDOW[0] <= now.time() <= WINDOW[1]:
            raise T.Refused("outside the %s-%s ET window" % WINDOW)
        base = T.build_ticket(load_signal(a.signal), today)
        if a.dry_run:
            rec.update(base, status="DryRun")
        else:
            from . import ibkr_paper
            ib = ibkr_paper.connect(port=a.port)
            try:
                rec.update(ibkr_paper.place(ib, a.port, base))
            finally:
                ib.disconnect()
    except T.Refused as e:
        rec.update(status="Refused", reason=str(e))
    except Exception as e:  # connection or broker error: log it, send nothing more
        rec.update(status="Error", reason="%s: %s" % (type(e).__name__, e))
    append_log(rec)
    print(json.dumps(rec, indent=2, sort_keys=True))
    return 0 if rec["status"] not in ("Error",) else 1


def cmd_settle(a):
    date = a.date or dt.datetime.now(ET).date().isoformat()
    for r in read_log():
        if r.get("date") == date and r.get("kind") == "place" and r.get("filled"):
            pnl = T.settle(r, r["fill_credit"], a.close)
            append_log({"kind": "settle", "date": date, "spx_close": a.close, "pnl_usd": pnl})
            print("paper result for %s: $%.2f" % (date, pnl)); return 0
    print("no filled paper order on %s" % date); return 0


def cmd_status(a):
    log = read_log()
    settled = [r for r in log if r.get("kind") == "settle"]
    days = len({r["date"] for r in log if r.get("kind") == "place"})
    print("paper days run: %d of %d required before any live step" % (days, PAPER_DAYS_REQUIRED))
    print("filled and settled: %d, net $%.2f" % (len(settled), sum(r["pnl_usd"] for r in settled)))
    for r in log[-10:]:
        print(" ", r.get("date"), r.get("kind"), r.get("status", ""), r.get("reason", r.get("pnl_usd", "")))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="trading.run_daily")
    sp = p.add_subparsers(dest="cmd", required=True)
    pl = sp.add_parser("place"); pl.add_argument("--signal", default="signals/latest.json")
    pl.add_argument("--port", type=int, default=4002); pl.add_argument("--dry-run", action="store_true")
    se = sp.add_parser("settle"); se.add_argument("--close", type=float, required=True); se.add_argument("--date")
    sp.add_parser("status")
    a = p.parse_args(argv)
    return {"place": cmd_place, "settle": cmd_settle, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
