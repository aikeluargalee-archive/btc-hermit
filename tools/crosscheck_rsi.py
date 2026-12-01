import calendar
import json
import time
import urllib.request

UA = {"User-Agent": "hermit/0.1"}


def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read())


d = get("https://www.okx.com/api/v5/market/candles?instId=BTC-USDT&bar=1Dutc&limit=40")
okx = []
for c in d["data"]:
    if str(c[8]) != "1":
        continue
    day = time.strftime("%Y-%m-%d", time.gmtime(int(c[0]) // 1000))
    okx.append((calendar.timegm(time.strptime(day, "%Y-%m-%d")), float(c[4])))
okx.sort()
print("  okx 1Dutc last 5:", [(time.strftime("%m-%d", time.gmtime(t)), px) for t, px in okx[-5:]])

cb = get("https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400")
cbs = sorted([(int(r[0]), float(r[4])) for r in cb])[-40:]
print("  coinbase 1D last 5:", [(time.strftime("%m-%d", time.gmtime(t)), px) for t, px in cbs[-5:]])


def rsi(cl, n=14):
    g = l = 0.0
    for a, b in zip(cl[-n - 1:], cl[-n:]):
        dd = b - a
        g += max(dd, 0)
        l += max(-dd, 0)
    g /= n
    l /= n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


print("  RSI14 okx :", round(rsi([p for _, p in okx]), 1))
print("  RSI14 cb  :", round(rsi([p for _, p in cbs]), 1))
overlap = sorted({t for t, _ in okx} & {t for t, _ in cbs})
print("  overlap days:", len(overlap))
for t in overlap[-3:]:
    o = dict(okx)[t]
    c = dict(cbs)[t]
    print("   ", time.strftime("%Y-%m-%d", time.gmtime(t)), "okx", o, "cb", c, "diff", round((o / c - 1) * 100, 3), "%")
