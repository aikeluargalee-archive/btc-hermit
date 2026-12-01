"""HERMIT compute — indicators from our own stored bars. No borrowed indicator values.

Every function takes plain lists and returns a float or None. None means "not enough history",
and the pack prints that rather than a plausible number.
"""


def sma(vals, n):
    if len(vals) < n:
        return None
    return sum(vals[-n:]) / n


def ema(vals, n):
    if len(vals) < n:
        return None
    k = 2 / (n + 1)
    e = sum(vals[:n]) / n
    for v in vals[n:]:
        e = v * k + e * (1 - k)
    return e


def _wilder_rma(vals, n):
    """Wilder's smoothed moving average seeded with SMA of first n items."""
    val = sum(vals[:n]) / n
    for v in vals[n:]:
        val = (val * (n - 1) + v) / n
    return val


def rsi(closes, n=14):
    """Wilder's RSI. Returns None when there are fewer than n + 1 closes."""
    if len(closes) < n + 1:
        return None
    gains, losses = [], []
    for a, b in zip(closes, closes[1:]):
        d = b - a
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    ag = _wilder_rma(gains, n)
    al = _wilder_rma(losses, n)
    if al == 0:
        return 100.0 if ag > 0 else 50.0
    rs = ag / al
    return 100.0 - 100.0 / (1.0 + rs)


def true_ranges(bars):
    out = []
    for i in range(1, len(bars)):
        h, l = bars[i][2], bars[i][3]
        pc = bars[i - 1][4]
        out.append(max(h - l, abs(h - pc), abs(l - pc)))
    return out


def atr(bars, n=14):
    """Wilder's ATR. Returns None when there are fewer than n + 1 bars."""
    tr = true_ranges(bars)
    if len(tr) < n:
        return None
    return _wilder_rma(tr, n)


def adx(bars, n=14):
    """Wilder's ADX. Returns None when there are fewer than 2n + 1 bars."""
    if len(bars) < 2 * n + 1:
        return None
    trs, pdm, ndm = [], [], []
    for i in range(1, len(bars)):
        h, l = bars[i][2], bars[i][3]
        ph, pl, pc = bars[i - 1][2], bars[i - 1][3], bars[i - 1][4]
        up, dn = h - ph, pl - l
        pdm.append(up if (up > dn and up > 0) else 0.0)
        ndm.append(dn if (dn > up and dn > 0) else 0.0)
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))

    def wilder(xs):
        acc = sum(xs[:n])
        out = [acc]
        for x in xs[n:]:
            acc = acc - acc / n + x
            out.append(acc)
        return out

    tr_s, p_s, n_s = wilder(trs), wilder(pdm), wilder(ndm)
    dxs = []
    for tr, p, nn in zip(tr_s, p_s, n_s):
        if tr == 0:
            dxs.append(0.0)
            continue
        pdi, ndi = 100 * p / tr, 100 * nn / tr
        if pdi + ndi == 0:
            dxs.append(0.0)
            continue
        dxs.append(100 * abs(pdi - ndi) / (pdi + ndi))
    if len(dxs) < n:
        return None
    return _wilder_rma(dxs, n)


def realized_vol(closes, n=30):
    """Annualised stdev of daily log returns, in percent."""
    if len(closes) < n + 1:
        return None
    rets = []
    for a, b in zip(closes[-n - 1:], closes[-n:]):
        if a > 0 and b > 0:
            rets.append(__import__("math").log(b / a))
    if len(rets) < 2:
        return None
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
    return (var ** 0.5) * (365 ** 0.5) * 100


def pct_change(series, periods=30):
    """series is [(ts, value)] ascending. Change over N rows, in percent."""
    if len(series) < periods + 1:
        return None
    old, new = series[-periods - 1][1], series[-1][1]
    if not old:
        return None
    return (new / old - 1) * 100


def percentile_of(series, value):
    """Where `value` sits in `series`, 0-100. None when there are fewer than 30 points."""
    vals = [v for _, v in series if v is not None]
    if len(vals) < 30 or value is None:
        return None
    below = sum(1 for v in vals if v <= value)
    return 100 * below / len(vals)


def correlation(xs, ys):
    n = min(len(xs), len(ys))
    if n < 20:
        return None
    xs, ys = xs[-n:], ys[-n:]
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    vx = sum((a - mx) ** 2 for a in xs) ** 0.5
    vy = sum((b - my) ** 2 for b in ys) ** 0.5
    if vx == 0 or vy == 0:
        return None
    return cov / (vx * vy)


def daily_returns(closes):
    return [(b / a - 1) for a, b in zip(closes, closes[1:]) if a]
