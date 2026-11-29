"""cbBTC race bot: dip-recovery ride.

Design (long only, one asset, minute bars):
- Wait flat for a real crash: arm only when the 30-bar return is at or
  below -120 bps (a roughly 3.5-sigma 30-minute drop on the dev window).
- Buy the recovery, not the knife: once armed, enter only when the 5-bar
  return is at least +15 bps while the 30-bar return has climbed back
  above -120 bps, with 99.5% of cash.
- Ride with a trailing stop: 120 bps from the position's peak close, which
  tightens to 60 bps once the position is up 150 bps from entry. The wide
  trail survives ordinary pullbacks; the tightened one banks a strong rally
  before a late-window reversal can give it back.
- Fallback: if no trade has filled by bar 1200, lower the arm threshold
  to -60 bps so the entry can still reach the 1-trade guardrail on a
  quiet day. After a sell, re-arm on any fresh crash.
- Never exit on the 30-bar return while holding: the crash stays inside
  the 30-bar lookback for a while after entry, so that rule would sell
  into the recovery it was meant to catch.
All decisions use only the bars received; no clock, no files, no
randomness. All return math is integer basis points, so the two grading
runs produce identical orders.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
SLIP_BPS = 400        # max_slippage_bps sent with every order
DROP_BPS = 120        # 30-bar crash that arms an entry
DROP_BPS_LATE = 60    # arm threshold after bar 1200 with no trade yet
REC_BPS = 15          # 5-bar recovery that triggers the buy
TRAIL_BPS = 120       # trailing stop from the position peak
TRAIL_TIGHT_BPS = 60  # tightened trail once the position is up GAIN_BPS
GAIN_BPS = 150        # gain from entry that tightens the trail
LATE_BAR = 1200       # fallback arm threshold starts here
HISTORY = 30          # bars of history needed before any decision

closes = []           # every close seen, warm-up included
armed = False         # a crash was seen and a recovery entry is wanted
want_in = False       # an entry was decided and its fill is pending
want_bar = -1         # bar the pending entry was decided on
entry_price = 0       # close at the bar the entry was decided on
pos_peak = 0          # highest close since the entry
trades = 0            # fills seen so far (buys + sells)
was_holding = False


def _buy(state):
    notional = state.cash * 995 // 1000
    if notional < 100_000_000:
        return []
    return [{"side": "buy", "symbol": SYMBOL,
             "notional_quote_units": notional,
             "max_slippage_bps": SLIP_BPS}]


def _sell(state):
    return [{"side": "sell", "symbol": SYMBOL,
             "qty": state.positions[SYMBOL].qty,
             "max_slippage_bps": SLIP_BPS}]


def _r_bps(k, n):
    """Return over the last n bars in integer basis points."""
    if k < n:
        return 0
    return closes[k] * 10000 // closes[k - n] - 10000


def on_batch(state, batch):
    global armed, want_in, want_bar, entry_price, pos_peak, trades, was_holding

    bar = None
    for b in batch["bars"]:
        if b["symbol"] == SYMBOL:
            bar = b
    if bar is None:
        return []
    close = int(bar["c"])
    closes.append(close)
    k = len(closes) - 1
    holding = SYMBOL in state.positions and state.positions[SYMBOL].qty > 0

    # Fill bookkeeping: count a fill whenever the holding state flips.
    if holding and not was_holding:
        trades += 1
        pos_peak = close
    if was_holding and not holding:
        trades += 1
        want_in = False
        want_bar = -1
        entry_price = 0
        pos_peak = 0
    was_holding = holding
    if holding:
        pos_peak = max(pos_peak, close)
    if state.warming_up:
        return []
    if k < HISTORY:
        return []

    drop = DROP_BPS_LATE if (k >= LATE_BAR and trades == 0) else DROP_BPS
    r5 = _r_bps(k, 5)
    r30 = _r_bps(k, 30)

    if holding:
        # Trailing stop only: never exit on the 30-bar return itself.
        trail = TRAIL_TIGHT_BPS if close * 10000 >= entry_price * (10000 + GAIN_BPS) else TRAIL_BPS
        if close * 10000 < pos_peak * (10000 - trail):
            return _sell(state)
        return []

    if want_in:
        # A rejected entry would otherwise stick forever: if the fill has
        # not shown up after 3 bars, drop the pending entry and decide
        # afresh. (A normal fill lands on the next batch.)
        if k - want_bar >= 3:
            want_in = False
            want_bar = -1
            entry_price = 0
            pos_peak = 0
            armed = True  # keep the recovery signal: retry the entry
        else:
            return []  # entry fill still pending
    else:
        if r30 <= -drop:
            armed = True

    if armed and r5 >= REC_BPS and r30 > -drop:
        armed = False
        want_in = True
        want_bar = k
        entry_price = close
        pos_peak = close
        orders = _buy(state)
        if not orders:
            want_in = False
            want_bar = -1
            entry_price = 0
        return orders
    return []


makefun_bars.run(on_batch)
