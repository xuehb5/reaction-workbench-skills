from decimal import Decimal as D, InvalidOperation
from itertools import product

def num(x):
    try:
        v = D(str(x))
    except InvalidOperation as err:
        raise ValueError("expected a decimal number") from err
    if not v.is_finite():
        raise ValueError("nonfinite value")
    return v


def counts(x, zero=False):
    v = num(x)
    if v != int(v) or v < (0 if zero else 1):
        raise ValueError("invalid count")
    return int(v)


def grid(axes):
    if not axes or any(not isinstance(v, list) or not v for v in axes.values()):
        raise ValueError("empty domain")
    for row in product(*axes.values()):
        yield dict(zip(axes, row))


def booking(n, capacity, minutes, setup, quantum, rate, fixed=0):
    """One serial booking, setup once, last batch also uses a full cycle."""
    n, k = counts(n), counts(capacity)
    t, s, q, r, f = map(num, (minutes, setup, quantum, rate, fixed))
    if min(t, q) <= 0 or min(s, r, f) < 0:
        raise ValueError("invalid time or cost")
    batches = (n+k-1)//k
    used = s + batches*t
    billed = (used/q).to_integral_value(rounding="ROUND_CEILING")*q
    return dict(batches=batches, occupied_min=used, billed_min=billed, fee=f+billed*r)


