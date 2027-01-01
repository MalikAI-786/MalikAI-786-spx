import datetime as dt
import json
import os
import sys
import types

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from trading import ibkr_paper, run_daily, ticket as T  # noqa: E402

DAY = "2026-12-07"
SIG = {"date": DAY, "stand_down": False, "structure": "bear_call_spread",
       "short_strike": 7365, "long_strike": 7415, "credit_target": 10}


def sig(**kw):
    return dict(SIG, **kw)


def test_ticket_basic():
    t = T.build_ticket(SIG, DAY)
    assert (t["right"], t["quantity"], t["expiry"], t["width"], t["min_credit"]) == ("C", 1, "20261207", 50, 5.0)


@pytest.mark.parametrize("bad,word", [
    (sig(date="2026-12-04"), "dated"),
    (sig(stand_down=True), "stand-down"),
    (sig(structure="iron_condor"), "structure"),
    (sig(short_strike=7363), "multiple"),
    (sig(long_strike=7300), "above"),
    (sig(structure="bull_put_spread"), "below"),
    (sig(credit_target=60), "credit"),
    (sig(long_strike=7435, credit_target=14), "cap"),      # 70 wide: (70-7)*100 = 6300
    ({"date": DAY, "structure": "bear_call_spread"}, "missing"),
])
def test_ticket_refusals(bad, word):
    with pytest.raises(T.Refused, match=word):
        T.build_ticket(bad, DAY)


def test_quantity_is_always_one():
    assert T.build_ticket(sig(quantity=10, half_size=False), DAY)["quantity"] == 1


def test_price_ticket():
    t = T.price_ticket(T.build_ticket(SIG, DAY), 9.4, 10.3)
    assert t["limit_credit"] == 9.85 and t["max_loss_usd"] == 4015.0 and len(t["ticket_id"]) == 12


@pytest.mark.parametrize("bid,ask,word", [
    (None, 10, "quote"), (float("nan"), 10, "quote"), (-1, 2, "sane"), (10, 9, "sane"),
    (9, 51, "sane"), (5, 12, "wide"), (4.0, 4.4, "floor"),
])
def test_price_refusals(bid, ask, word):
    with pytest.raises(T.Refused, match=word):
        T.price_ticket(T.build_ticket(SIG, DAY), bid, ask)


def test_settle():
    t = T.build_ticket(SIG, DAY)
    assert T.settle(t, 10.0, 7300) == 1000.0
    assert T.settle(t, 10.0, 7375) == 0.0
    assert T.settle(t, 10.0, 7500) == -4000.0
    p = T.build_ticket(sig(structure="bull_put_spread", short_strike=7180, long_strike=7130), DAY)
    assert T.settle(p, 10.0, 7297) == 1000.0 and T.settle(p, 10.0, 7000) == -4000.0


class FakeIB:
    def __init__(self, accounts=("DU1234567",), positions=(), bid_ask=((12.0, 12.4), (2.2, 2.5)), fill=True):
        self.accounts, self._pos, self.ba, self.fill = accounts, positions, bid_ask, fill
        self.sent, self.cancelled = [], []
    def managedAccounts(self): return list(self.accounts)
    def positions(self): return list(self._pos)
    def openTrades(self): return []
    def qualifyContracts(self, *cs):
        for i, c in enumerate(cs): c.conId = 100 + i
        return list(cs)
    def reqMarketDataType(self, n): pass
    def reqTickers(self, *cs): return [types.SimpleNamespace(bid=b, ask=a) for b, a in self.ba]
    def sleep(self, s): pass
    def placeOrder(self, contract, order):
        self.sent.append((contract, order))
        st = types.SimpleNamespace(status="Filled" if self.fill else "Submitted",
                                   filled=1 if self.fill else 0, avgFillPrice=order.lmtPrice)
        return types.SimpleNamespace(isDone=lambda: self.fill, orderStatus=st)
    def cancelOrder(self, order): self.cancelled.append(order)


try:
    import ib_async  # noqa: F401
    HAVE_IB = True
except ImportError:
    HAVE_IB = False
needs_ib = pytest.mark.skipif(not HAVE_IB, reason="ib_async not installed")


@needs_ib
def test_place_on_paper():
    ib = FakeIB()
    r = ibkr_paper.place(ib, 4002, T.build_ticket(SIG, DAY))
    (bag, order), = ib.sent
    assert [l.action for l in bag.comboLegs] == ["SELL", "BUY"] and bag.secType == "BAG"
    assert order.totalQuantity == 1 and order.orderType == "LMT" and float(order.lmtPrice) == -r["limit_credit"]
    assert r["status"] == "Filled" and r["fill_credit"] == r["limit_credit"] and r["max_loss_usd"] <= 5000


@needs_ib
@pytest.mark.parametrize("kw,port,word", [
    (dict(accounts=("U7654321",)), 4002, "paper"),
    (dict(accounts=("DU1", "U2")), 4002, "paper"),
    (dict(accounts=()), 4002, "paper"),
    (dict(), 4001, "port"), (dict(), 7496, "port"),
    (dict(positions=(types.SimpleNamespace(contract=types.SimpleNamespace(symbol="SPX"), position=-1),)), 4002, "already"),
    (dict(bid_ask=((float("nan"), float("nan")), (2.2, 2.5))), 4002, "quote"),
])
def test_place_refuses_and_sends_nothing(kw, port, word):
    ib = FakeIB(**kw)
    with pytest.raises(T.Refused, match=word):
        ibkr_paper.place(ib, port, T.build_ticket(SIG, DAY))
    assert ib.sent == []


@needs_ib
def test_unfilled_is_cancelled():
    ib = FakeIB(fill=False)
    r = ibkr_paper.place(ib, 4002, T.build_ticket(SIG, DAY), fill_wait=4)
    assert r["status"] == "CancelledUnfilled" and r["fill_credit"] is None and len(ib.cancelled) == 1


def test_connect_refuses_live_port():
    with pytest.raises(T.Refused):
        ibkr_paper.connect(port=4001)


def test_runner_dry_run_once_per_day(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SPX_PAPER_LOG", str(tmp_path / "log.jsonl"))
    s = tmp_path / "sig.json"; s.write_text(json.dumps(SIG))
    a = types.SimpleNamespace(signal=str(s), port=4002, dry_run=True)
    now = dt.datetime(2026, 12, 7, 9, 50, tzinfo=run_daily.ET)
    run_daily.cmd_place(a, now); run_daily.cmd_place(a, now)
    log = run_daily.read_log()
    assert len(log) == 1 and log[0]["status"] == "DryRun"
    assert "already ran" in capsys.readouterr().out


def test_runner_logs_refusal_outside_window(tmp_path, monkeypatch):
    monkeypatch.setenv("SPX_PAPER_LOG", str(tmp_path / "log.jsonl"))
    s = tmp_path / "sig.json"; s.write_text(json.dumps(SIG))
    a = types.SimpleNamespace(signal=str(s), port=4002, dry_run=True)
    run_daily.cmd_place(a, dt.datetime(2026, 12, 7, 9, 10, tzinfo=run_daily.ET))
    assert run_daily.read_log()[0]["status"] == "Refused"
