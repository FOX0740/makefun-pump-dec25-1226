"""Pump.fun 6H paper sprint (Dec 25): reserve-velocity sniper with
mechanical exits.

New bonding curves are mostly noise. The ones worth a paper stake show
three things at once, early: real SOL reserve already a few SOL deep,
reserve still climbing steeply over the last ~minute, and price only a
modest multiple above launch (demand proven, not yet exhausted). We take
small cap-limited stakes in those, at most five open (harness cap), one
entry per coin ever, and leave on rules alone: take profit, stop loss,
trailing giveback once armed, reserve bleed from peak, staleness, or a
hard time stop. Breadth across fresh coins clears the round-trip
guardrail. Deterministic; paper money only.
"""

import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL

# Entry gate: early, liquid enough, still accelerating.
MIN_REAL_SOL = 1.5
MAX_REAL_SOL = 10.0
MIN_TRADES = 4
MAX_AGE_SLOTS = 800           # ~5 minutes after creation; dev grading
                              # showed later entries mostly pay fees
MIN_LAUNCH_MULT = 1.15
MAX_LAUNCH_MULT = 4.0
GROWTH_WINDOW = 90            # slots back for reserve-velocity check
MIN_GROWTH = 0.80             # reserve up >=80% over that window; dev
                              # trials: 0.50 and 1.10 both graded worse
STAKE_SOL = 0.035
MIN_STAKE_SOL = 0.012
BUY_SLIPPAGE_BPS = 2500
SELL_SLIPPAGE_BPS = 4000

# Exit rules.
TAKE_PROFIT = 1.55
STOP_LOSS = 0.72
TRAIL_ARM = 1.22
TRAIL_GIVEBACK = 0.70
RESERVE_BLEED = 0.60
MAX_HOLD_SLOTS = 2700
STALE_SLOTS = 550


class Coin:
    __slots__ = ("born", "launch_price", "hist", "bought", "entry_slot",
                 "peak_mult", "peak_real", "last_growth", "done")

    def __init__(self, slot, price):
        self.born = slot
        self.launch_price = price
        self.hist = deque()
        self.bought = False
        self.entry_slot = None
        self.peak_mult = 0.0
        self.peak_real = 0
        self.last_growth = slot
        self.done = False


coins = {}


def price_of(curve):
    return curve.virtual_quote_reserves / curve.virtual_token_reserves \
        if curve.virtual_token_reserves > 0 else 0.0


def track(state, batch):
    touched = []
    for e in batch["events"]:
        mint = e["mint"]
        curve = state.curves.get(mint)
        if curve is None:
            continue
        coin = coins.get(mint)
        if coin is None:
            coin = Coin(e["slot"] if e["event"] == "CreateEvent" else None,
                        price_of(curve))
            coins[mint] = coin
        if e["event"] == "CreateEvent":
            coin.born = e["slot"]
            coin.launch_price = price_of(curve)
        elif e["event"] == "TradeEvent":
            rq = curve.real_quote_reserves
            if coin.hist and rq > coin.hist[-1][1] * 1.02:
                coin.last_growth = e["slot"]
            coin.hist.append((e["slot"], rq))
            while coin.hist and coin.hist[0][0] < e["slot"] - GROWTH_WINDOW - 60:
                coin.hist.popleft()
            touched.append(mint)
        elif e["event"] == "CompleteEvent":
            coin.done = True
    return touched


def reserve_growth(coin, slot, real_now):
    old = None
    for s, rq in coin.hist:
        if s <= slot - GROWTH_WINDOW:
            old = rq
        else:
            break
    if old is None:
        if coin.hist and coin.hist[0][0] <= slot - GROWTH_WINDOW // 3:
            old = coin.hist[0][1]
        else:
            return None
    return real_now / old - 1.0 if old > 0 else None


def exits(state, slot):
    orders = []
    for mint, holding in list(state.positions.items()):
        coin = coins.get(mint)
        curve = state.curves.get(mint)
        if coin is None or curve is None or curve.complete:
            continue
        if coin.entry_slot is None:
            coin.entry_slot = slot
        mult = holding.token_amount * price_of(curve) / holding.cost_lamports \
            if holding.cost_lamports else 0.0
        coin.peak_mult = max(coin.peak_mult, mult)
        coin.peak_real = max(coin.peak_real, curve.real_quote_reserves)
        age = slot - coin.entry_slot
        sell = (
            mult >= TAKE_PROFIT
            or mult <= STOP_LOSS
            or (coin.peak_mult >= TRAIL_ARM
                and mult <= coin.peak_mult * TRAIL_GIVEBACK)
            or (coin.peak_real > 0
                and curve.real_quote_reserves <= coin.peak_real * RESERVE_BLEED)
            or age >= MAX_HOLD_SLOTS
            or (mult < 1.0 and age >= STALE_SLOTS
                and slot - coin.last_growth >= STALE_SLOTS)
        )
        if sell:
            orders.append({"side": "sell", "mint": mint,
                           "token_amount": holding.token_amount,
                           "max_slippage_bps": SELL_SLIPPAGE_BPS})
            coin.done = True
    return orders


def entries(state, batch, touched, slots_free, free_cash):
    # Rank candidates by reserve velocity so scarce slots go to the
    # fastest-climbing curves in this batch, not merely the first seen.
    cands = []
    seen = set()
    slot = batch["slot"]
    for mint in touched:
        if mint in seen or mint in state.positions:
            continue
        seen.add(mint)
        coin = coins[mint]
        curve = state.curves.get(mint)
        if coin.bought or coin.done or curve is None or curve.complete:
            continue
        if coin.born is not None and slot - coin.born > MAX_AGE_SLOTS:
            continue
        real_sol = curve.real_quote_reserves / SOL
        if not (MIN_REAL_SOL <= real_sol <= MAX_REAL_SOL):
            continue
        if curve.trades < MIN_TRADES:
            continue
        if coin.launch_price > 0:
            mult = price_of(curve) / coin.launch_price
            if not (MIN_LAUNCH_MULT <= mult <= MAX_LAUNCH_MULT):
                continue
        g = reserve_growth(coin, slot, curve.real_quote_reserves)
        if g is None or g < MIN_GROWTH:
            continue
        cands.append((g, mint))
    cands.sort(reverse=True)
    orders = []
    for _g, mint in cands:
        if slots_free <= 0 or len(orders) >= 8:
            break
        amount = min(state.max_buy_lamports(mint), int(STAKE_SOL * SOL))
        if amount < int(MIN_STAKE_SOL * SOL):
            continue
        if free_cash < amount + state.tx_fee_lamports():
            continue
        orders.append({"side": "buy", "mint": mint, "quote_lamports": amount,
                       "max_slippage_bps": BUY_SLIPPAGE_BPS})
        coin = coins[mint]
        coin.bought = True
        coin.entry_slot = slot
        coin.peak_real = state.curves[mint].real_quote_reserves
        coin.last_growth = slot
        free_cash -= amount + state.tx_fee_lamports()
        slots_free -= 1
    return orders


def on_batch(state, batch):
    touched = track(state, batch)
    orders = exits(state, batch["slot"])
    caps = state.hello["caps"]
    slots_free = caps["max_open_positions"] - state.committed_position_count()
    room = caps["max_orders_per_batch"] - len(orders)
    if slots_free > 0 and room > 0:
        buys = entries(state, batch, touched, slots_free,
                       state.free_cash_lamports())
        orders.extend(buys[:room])
    if batch["seq"] % 2000 == 1999:
        for mint in [m for m, c in coins.items()
                     if c.done and m not in state.positions]:
            del coins[mint]
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
