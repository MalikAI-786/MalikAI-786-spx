"""Shared synthetic data for the quant acceptance tests. No real prices."""
import math
import os
import random
import sys

import pytest

# Make the repository root importable so `import quant` works however pytest is started.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))


def make_rows(n=900, seed=7, event_every=None):
    rng = random.Random(seed)
    rows, px = [], 5000.0
    for i in range(n):
        vix = 14.0 + 10.0 * abs(math.sin(i / 37.0)) + rng.random() * 3.0
        sigma = vix / 100.0 / math.sqrt(252.0)
        shock = rng.gauss(0.0, sigma)
        if rng.random() < 0.03:  # fat tail
            shock *= 3.5
        open_px = px * math.exp(rng.gauss(0.0, sigma * 0.3))
        close_px = open_px * math.exp(shock)
        rows.append({
            "date": "D%04d" % i,
            "open": round(open_px, 2),
            "close": round(close_px, 2),
            "vix": round(vix, 2),
            "event": bool(event_every and i % event_every == 0),
        })
        px = close_px
    return rows


@pytest.fixture
def rows():
    return make_rows()
