"""The money rules. Pure functions: whole cents in, whole cents out, exact arithmetic."""
from fractions import Fraction as F
from math import floor

POOLS = ("green", "red", "vol", "nocall")
START_CENTS = 1_000_000      # $10,000, also the balance everyone goes back to when a season ends
RESTART_BELOW = 10_000       # $100
ROUND_DAYS = 20
BORROW_RATE = F(4, 10_000)   # 0.04% a day on borrowed money
TRADE_RATE = F(5, 10_000)    # 0.05% on money that moves into a pool. Staying put, leaving and cash are free
BIG_MOVE = 1_000             # 1%, in 1/100,000ths
LONG_RUN = {"green": 55, "red": 45, "vol": 25}    # chance used when no forecast was shown
UNIT = 100_000               # returns are integers in 1/100,000ths


def cents(x):
    """Round half up to a whole cent."""
    return floor(x + F(1, 2))


def round_of(day):
    return (day - 1) // ROUND_DAYS + 1


def day_in_round(day):
    return (day - 1) % ROUND_DAYS + 1


def round_start(day):
    return day - day_in_round(day) + 1


def position(stake, half_lev):
    """Stake is a whole percent, leverage is stored in halves (3 means 1.5x)."""
    return F(stake * half_lev, 200)


def settle_day(balance, pool, stake, half_lev, pool_return, prev_pool=None, prev_position=0, market=None):
    """Signed ledger amounts for one day. They always add up to the change in balance.

    market is given only in a "home" season: the whole balance then holds the market, pool_return is what a call
    adds to it or takes away, and moving is free. A call can never cost more than the money behind it."""
    f, lev = F(stake, 100), F(half_lev, 2)
    if market is not None:
        borrow = BORROW_RATE * f * (lev - 1) if pool != "nocall" else 0
        call = max(-f, f * lev * F(pool_return, UNIT) - borrow)
        after, borrow_c = max(0, cents(balance * (1 + F(market, UNIT) + call))), cents(balance * borrow)
        return {"trade_cost": 0, "borrow_cost": -borrow_c, "pool_result": after - balance + borrow_c}
    held = prev_position if prev_pool == pool else 0
    added = max(0, position(stake, half_lev) - held)
    trade = TRADE_RATE * added
    borrow = BORROW_RATE * f * (lev - 1)
    growth = 1 + f * max(F(-1), lev * F(pool_return, UNIT) - BORROW_RATE * (lev - 1)) - trade
    after = max(0, cents(balance * growth))    # never below zero, even at full stake plus trading cost
    trade_c, borrow_c = cents(balance * trade), cents(balance * borrow)
    return {"trade_cost": -trade_c, "borrow_cost": -borrow_c,
            "pool_result": after - balance + trade_c + borrow_c}


def nocall_path(start, returns):
    """Balances for one season of the fourth pool: full stake, 1x, one trading fee on the way in, like any player."""
    out, held = [start], None
    for r in returns:
        out.append(out[-1] + sum(settle_day(out[-1], "nocall", 100, 2, r, held, 1).values()))
        held = "nocall"
    return out


def spy_path(start, returns):
    """Balances for the plain S&P 500, no fees."""
    out = [start]
    for r in returns:
        out.append(cents(out[-1] * F(UNIT + r, UNIT)))
    return out


def chance_of(pool, pg, pv):
    """The chance, in whole percent, that this call is right. None for no call or when no forecast was shown."""
    x = {"green": pg, "red": None if pg is None else 100 - pg, "vol": pv}.get(pool)
    return None if x is None else round(x)


def score_points(pool, spy, chance):
    """Skill in hundredths of a point: 100 if right, minus the chance. Stake and leverage play no part."""
    if not is_call(pool):
        return 0
    return 100 * is_right(pool, spy) - (LONG_RUN[pool] if chance is None else chance)


def is_call(pool):
    """No call is not a guess, so it is neither right nor wrong."""
    return pool != "nocall"


def is_right(pool, spy):
    return {"green": spy > 0, "red": spy < 0, "vol": abs(spy) >= BIG_MOVE}.get(pool, False)


def shortfall(balance, stake, half_lev, pool_return, market=None):
    """Loss beyond the stake that the cap wipes out. With real money the house would have to pay this."""
    lev, f = F(half_lev, 2), F(stake, 100)
    move = lev * F(pool_return, UNIT) - BORROW_RATE * (lev - 1)
    if market is not None:                       # what the cap wipes out, plus anything below an empty balance
        return cents(balance * (f * max(0, -1 - move) + max(0, -1 - F(market, UNIT) - max(-f, f * move))))
    return cents(balance * f * max(0, -1 - move))
