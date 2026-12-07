import copy
import json
import subprocess
import sys

from quant import backtest, declog, engine

from conftest import make_rows


def test_evaluate_day_shape(rows):
    d = engine.evaluate_day(rows[:600], open_px=5100.0, vix=18.0, event=False)
    for key in declog.REQUIRED_FIELDS:
        assert key in d, key
    assert d["action"] in ("TRADE", "SKIP", "VETO")
    assert d["credit_is_assumed"] is True
    assert d["basis"].startswith("SYNTHETIC")
    if d["action"] == "TRADE":
        assert d["side"] in ("bear_call_spread", "bull_put_spread")
        assert d["short_strike"] % 5 == 0 and d["long_strike"] % 5 == 0
        assert 0.0 < d["p_win"] < 1.0


def test_short_history_is_vetoed(rows):
    d = engine.evaluate_day(rows[:20], open_px=5100.0, vix=18.0, event=False)
    assert d["action"] == "VETO" and "history" in d["reason"].lower()


def test_backtest_accounting(rows):
    s = backtest.run(rows)
    assert s["analyzed"] == s["skipped"] + s["vetoed"] + s["trades"]
    assert s["trades"] == s["wins"] + s["losses"]
    assert s["analyzed"] == len(s["decisions"])
    assert s["analyzed"] > 0
    assert s["basis"].startswith("SYNTHETIC")
    for d in s["decisions"]:
        if d["action"] == "TRADE":
            assert d["pnl_points"] is not None
        else:
            assert d["pnl_points"] is None  # skips and vetoes are logged, never scored


def test_event_days_are_vetoed():
    rows = make_rows(event_every=10)
    s = backtest.run(rows)
    by_date = {d["date"]: d for d in s["decisions"]}
    events = [r["date"] for r in rows if r["event"] and r["date"] in by_date]
    assert events
    assert all(by_date[e]["action"] == "VETO" for e in events)


def test_no_lookahead(rows):
    n = 700
    base = backtest.run(rows[:n])["decisions"]
    tampered = copy.deepcopy(rows)
    for r in tampered[n:]:
        r["close"] = r["close"] * 3.0
        r["vix"] = 80.0
    again = backtest.run(tampered)["decisions"][: len(base)]

    def strip(d):  # the decision for a day must not depend on later rows
        return {k: d[k] for k in ("date", "action", "side", "short_strike", "long_strike", "p_win", "size_fraction")}

    assert [strip(d) for d in base] == [strip(d) for d in again]


def test_deterministic(rows):
    assert backtest.run(rows) == backtest.run(rows)


def test_decision_log_records_skips(tmp_path):
    path = tmp_path / "decisions.jsonl"
    s = backtest.run(make_rows(n=500, event_every=10))
    for d in s["decisions"]:
        declog.append_decision(path, d)
    lines = path.read_text().splitlines()
    assert len(lines) == s["analyzed"]
    actions = {json.loads(line)["action"] for line in lines}
    assert "SKIP" in actions or "VETO" in actions
    # appending never rewrites earlier lines
    declog.append_decision(path, s["decisions"][0])
    assert path.read_text().splitlines()[: len(lines)] == lines


def test_log_rejects_incomplete_record(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        declog.append_decision(tmp_path / "x.jsonl", {"date": "D0001"})


def test_cli_backtest_on_csv(tmp_path, rows):
    csv_path = tmp_path / "hist.csv"
    with csv_path.open("w") as fh:
        fh.write("date,open,close,vix,event\n")
        for r in rows[:400]:
            fh.write("%s,%s,%s,%s,%d\n" % (r["date"], r["open"], r["close"], r["vix"], int(r["event"])))
    out = subprocess.run(
        [sys.executable, "-m", "quant.cli", "backtest", "--csv", str(csv_path), "--json"],
        capture_output=True, text=True, check=True,
    )
    summary = json.loads(out.stdout)
    assert summary["analyzed"] == summary["skipped"] + summary["vetoed"] + summary["trades"]
    assert "decisions" not in summary  # the CLI summary stays small
