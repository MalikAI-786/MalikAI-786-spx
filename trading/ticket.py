"""Turn one day's published setup into a capped order ticket. Pure, stdlib only.

Nothing here talks to a broker. Every rule that limits size or loss lives in
this file so it can be tested without a connection.
"""
import hashlib
import json
import math

MAX_CONTRACTS = 1
MAX_LOSS_USD = 5000.0
MULTIPLIER = 100
STRIKE_STEP = 5
TICK = 0.05
MIN_CREDIT_FRACTION = 0.5   # refuse if the market pays under half the target
MAX_QUOTE_SPREAD_FRACTION = 0.35  # refuse if (ask - bid) exceeds this share of the mid
STRUCTURES = {"bear_call_spread": "C", "bull_put_spread": "P"}


class Refused(Exception):
    """The ticket was not built. The message is the reason to log."""


def build_ticket(signal, today):
    """signal: dict from signals/latest.json. today: 'YYYY-MM-DD'."""
    if signal.get("date") != today:
        raise Refused("signal is dated %s, not today %s" % (signal.get("date"), today))
    if signal.get("stand_down"):
        raise Refused("stand-down day")
    structure = signal.get("structure")
    if structure not in STRUCTURES:
        raise Refused("unknown structure %r" % (structure,))
    try:
        short, long_, target = (float(signal[k]) for k in ("short_strike", "long_strike", "credit_target"))
    except (KeyError, TypeError, ValueError):
        raise Refused("signal is missing strikes or credit target")
    for k in (short, long_):
        if k <= 0 or k % STRIKE_STEP:
            raise Refused("strike %s is not a positive multiple of %d" % (k, STRIKE_STEP))
    if structure == "bear_call_spread" and not long_ > short:
        raise Refused("bear call needs the long strike above the short strike")
    if structure == "bull_put_spread" and not long_ < short:
        raise Refused("bull put needs the long strike below the short strike")
    width = abs(long_ - short)
    if not 0 < target < width:
        raise Refused("credit target %s is outside (0, width %s)" % (target, width))
    min_credit = _round_up(target * MIN_CREDIT_FRACTION)
    worst = (width - min_credit) * MULTIPLIER * MAX_CONTRACTS
    if worst > MAX_LOSS_USD:
        raise Refused("worst-case loss $%.0f exceeds the $%.0f cap" % (worst, MAX_LOSS_USD))
    return {
        "date": today, "symbol": "SPX", "trading_class": "SPXW",
        "expiry": today.replace("-", ""), "right": STRUCTURES[structure],
        "structure": structure, "short_strike": short, "long_strike": long_,
        "width": width, "quantity": MAX_CONTRACTS,
        "credit_target": target, "min_credit": min_credit,
    }


def price_ticket(ticket, credit_bid, credit_ask):
    """Add a limit credit from the live spread quote. Returns a new dict."""
    for v in (credit_bid, credit_ask):
        if v is None or isinstance(v, bool) or not math.isfinite(v):
            raise Refused("no usable quote")
    if not 0 < credit_bid <= credit_ask < ticket["width"]:
        raise Refused("quote %s / %s is not a sane credit" % (credit_bid, credit_ask))
    mid = (credit_bid + credit_ask) / 2.0
    if (credit_ask - credit_bid) > MAX_QUOTE_SPREAD_FRACTION * mid:
        raise Refused("quote too wide: %.2f / %.2f" % (credit_bid, credit_ask))
    limit = _round_down(mid)
    if limit < ticket["min_credit"]:
        raise Refused("market credit %.2f is under the %.2f floor" % (limit, ticket["min_credit"]))
    max_loss = (ticket["width"] - limit) * MULTIPLIER * ticket["quantity"]
    if max_loss > MAX_LOSS_USD:
        raise Refused("worst-case loss $%.0f exceeds the $%.0f cap" % (max_loss, MAX_LOSS_USD))
    out = dict(ticket, limit_credit=limit, max_loss_usd=round(max_loss, 2),
               quote_bid=credit_bid, quote_ask=credit_ask)
    out["ticket_id"] = ticket_id(out)
    return out


def settle(ticket, fill_credit, spx_close):
    """Cash result in dollars for a filled ticket held to the close."""
    k = ticket["short_strike"]
    intrinsic = spx_close - k if ticket["right"] == "C" else k - spx_close
    intrinsic = min(max(intrinsic, 0.0), ticket["width"])
    return round((fill_credit - intrinsic) * MULTIPLIER * ticket["quantity"], 2)


def ticket_id(ticket):
    body = {k: ticket[k] for k in sorted(ticket) if k != "ticket_id"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]


def _round_down(x):
    return round(math.floor(x / TICK + 1e-9) * TICK, 2)


def _round_up(x):
    return round(math.ceil(x / TICK - 1e-9) * TICK, 2)
