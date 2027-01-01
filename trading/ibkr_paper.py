"""Interactive Brokers adapter. PAPER ACCOUNTS ONLY.

It refuses to act unless every account on the connection is a paper account
(IBKR paper account ids start with "DU") and the port is a paper port. There
is no live mode in this file on purpose.

Needs `pip install ib_async` and a running IB Gateway or TWS logged in to the
paper account. The `ib` object is passed in, so tests drive it with a fake.
"""
from . import ticket as T

PAPER_PORTS = (4002, 7497)   # IB Gateway paper, TWS paper
PAPER_PREFIX = "DU"


def assert_paper(ib, port):
    if port not in PAPER_PORTS:
        raise T.Refused("port %s is not a paper port %s" % (port, PAPER_PORTS))
    accounts = list(ib.managedAccounts())
    if not accounts or not all(a.startswith(PAPER_PREFIX) for a in accounts):
        raise T.Refused("connection is not a paper-only login")


def connect(host="127.0.0.1", port=4002, client_id=17):
    if port not in PAPER_PORTS:
        raise T.Refused("port %s is not a paper port %s" % (port, PAPER_PORTS))
    from ib_async import IB
    ib = IB()
    ib.connect(host, port, clientId=client_id)
    return ib


def _legs(ib, tk):
    from ib_async import Option
    mk = lambda k: Option("SPX", tk["expiry"], k, tk["right"], "SMART", tradingClass=tk["trading_class"])
    short, long_ = mk(tk["short_strike"]), mk(tk["long_strike"])
    got = ib.qualifyContracts(short, long_)
    if len(got) != 2 or any(c is None or not getattr(c, "conId", 0) for c in got):
        raise T.Refused("could not find both option contracts")
    return got[0], got[1]


def quote(ib, short, long_, wait=4.0):
    """Credit bid/ask built from the two legs. Delayed data is accepted."""
    ib.reqMarketDataType(3)
    ts, tl = ib.reqTickers(short, long_)
    ib.sleep(wait)
    return ts.bid - tl.ask, ts.ask - tl.bid


def has_open_spx(ib):
    held = any(p.contract.symbol == "SPX" and p.position for p in ib.positions())
    working = any(t.contract.symbol == "SPX" and not t.isDone() for t in ib.openTrades())
    return held or working


def place(ib, port, base_ticket, fill_wait=120.0):
    """Quote, price, send one limit order, wait, cancel if unfilled.

    Returns a result dict for the log. Raises ticket.Refused before anything
    is sent if any check fails.
    """
    assert_paper(ib, port)
    if has_open_spx(ib):
        raise T.Refused("an SPX position or working order already exists")
    short, long_ = _legs(ib, base_ticket)
    bid, ask = quote(ib, short, long_)
    tk = T.price_ticket(base_ticket, bid, ask)

    from ib_async import ComboLeg, Contract, LimitOrder
    bag = Contract(symbol="SPX", secType="BAG", currency="USD", exchange="SMART", comboLegs=[
        ComboLeg(conId=short.conId, ratio=1, action="SELL", exchange="SMART"),
        ComboLeg(conId=long_.conId, ratio=1, action="BUY", exchange="SMART"),
    ])
    # Buying this combo at a negative price receives the credit.
    order = LimitOrder("BUY", tk["quantity"], -tk["limit_credit"], tif="DAY")
    trade = ib.placeOrder(bag, order)
    waited = 0.0
    while not trade.isDone() and waited < fill_wait:
        ib.sleep(2.0)
        waited += 2.0
    status = trade.orderStatus.status
    if not trade.isDone():
        ib.cancelOrder(order)
        ib.sleep(2.0)
        status = "CancelledUnfilled"
    filled = float(trade.orderStatus.filled or 0)
    fill_credit = -float(trade.orderStatus.avgFillPrice) if filled else None
    return dict(tk, account_kind="paper", status=status, filled=filled, fill_credit=fill_credit)
