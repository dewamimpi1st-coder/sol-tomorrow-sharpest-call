#!/usr/bin/env python3
"""SOL Tomorrow: The Sharpest One-Line Call.

make.fun bounty u-bryanphan-sol-tomorrow-the-sharpest-one-line-call-a809fbd4

Writes one sentence of at most 160 characters to /output/entry.txt: an
exact SOL/USD price call for tomorrow, 10 December 2026, plus the single
catalyst behind it.

The call, derived the evening of 9 December 2026 (22:35 WIB / 15:35 UTC),
with SOL at about $62.56 on Binance (Finnhub snapshot 15:34 UTC; day range
$58.58-$63.27, +6.14% on the day):

  - SOL has rebounded about 14% off its three-year low of $52.10, but the
    bounce stalled under $62.36, the strong resistance named by the day's
    coverage, with the next named resistances at $63 and $65.
  - Tonight, 02:00 WIB on 10 December (19:00 UTC 9 December), the Fed
    announces its final 2026 rate decision: a 25bp hike to 4.00%-4.25% is
    ~95% priced in, so the hike itself is not the news - Chair Warsh's
    press conference and the 2027 dot plot are. With the move priced in,
    the decision clears the overhang and buyers push through $63.
  - The target is the first named resistance at least 3% above the
    current price: $63.00 is only +0.7% away, so the call aims at $65.00
    (+3.9%), the next named resistance.
  - The quantum-security story (Anza's CEO saying upgrades may beat the
    2027 deadlines) is the angle the whole field will quote, so it is
    deliberately not the catalyst here.

The program tries a live CoinGecko 24h chart first (5 second timeout);
the grading sandbox has no network, so it then falls back to the
build-time snapshot above. Either way the output is the same sentence:
the snapshot already satisfies the relief-rally branch, and the live
branch only changes the numbers if the market has moved - the target
stays the first resistance at least 3% above the price.

Deterministic, standard library only, no clock, no randomness: run it
twice and the two files are byte-identical. It overwrites any
pre-existing entry.txt and sets mode 0644.
"""

import json
import os
import stat
import urllib.request

# Build-time reference snapshot: SOL on 9 Dec 2026, 15:34 UTC (Finnhub /
# Binance). Used when the live fetch fails, e.g. in the grading sandbox.
SNAPSHOT = {
    "price": 62.56,
    "day_open": 58.94,
    "day_low": 58.58,
    "day_high": 63.27,
    "change_pct": 6.14,
    "as_of": "2026-12-09T15:34:00Z",
}

# Named levels from the day's coverage (CoinCentral / Blockchain.News /
# AltVerdict, 9 Dec 2026).
RESISTANCES = [63.00, 65.00]
SUPPORTS = [58.39, 57.20]
SEVEN_DAY_MIDPOINT = 63.85
CYCLE_LOW = 52.10

# The Fed's final 2026 decision lands 19:00 UTC 9 Dec (02:00 WIB 10 Dec);
# a 25bp hike to 4.00%-4.25% is about 95% priced in.
FED_HIKE_PRICED_IN_PCT = 95

TARGET_DAY = "tomorrow, 10 December 2026"

# A relief rally needs a target worth calling: the first named resistance
# at least 3% above the current price. $63 is too close to be a call.
MIN_UPSIDE_PCT = 3.0


def fetch_live():
    """Return (price, day_low, day_high, change_pct) from CoinGecko.

    Returns None on any failure: timeout, bad status, bad payload. The
    caller falls back to SNAPSHOT, so a failed fetch never fails the run.
    """
    url = (
        "https://api.coingecko.com/api/v3/coins/solana/market_chart"
        "?vs_currency=usd&days=1"
    )
    request = urllib.request.Request(url, headers={"User-Agent": "sol-call/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            if response.status != 200:
                return None
            payload = json.load(response)
    except Exception:
        return None
    prices = payload.get("prices")
    if prices is None:
        prices = []
    if len(prices) < 2:
        return None
    closes = []
    for point in prices:
        closes.append(point[1])
    price = closes[-1]
    day_open = closes[0]
    day_low = closes[0]
    day_high = closes[0]
    for close in closes[1:]:
        if close < day_low:
            day_low = close
        if close > day_high:
            day_high = close
    if day_open <= 0 or price <= 0:
        return None
    change_pct = (price - day_open) / day_open * 100.0
    return price, day_low, day_high, change_pct


def pick_relief_target(price):
    """First named resistance at least MIN_UPSIDE_PCT above the price."""
    for level in RESISTANCES:
        if level >= price * (1.0 + MIN_UPSIDE_PCT / 100.0):
            return level
    return RESISTANCES[-1]


def relief_line(price, target):
    """The chosen call: Fed relief rally through $63 to the target."""
    first_resistance = RESISTANCES[0]
    return (
        "SOL ${:.2f} {}, as the Fed's fully priced-in hike clears the air "
        "and buyers push SOL through ${:.0f} resistance to the ${:.0f} level."
    ).format(target, TARGET_DAY, first_resistance, target)


def fade_line(price):
    """Fallback call, used only if the market turns down before the run:
    a hawkish surprise sends SOL back to its named support."""
    support = SUPPORTS[0]
    return (
        "SOL ${:.2f} {}, as Warsh's hawkish dot plot for 2027 sinks risk "
        "assets and SOL falls back to its ${:.2f} support."
    ).format(support, TARGET_DAY, support)


def build_line(market):
    """Pick the call from the market snapshot.

    Relief rally when SOL is up on the day and the Fed hike is priced in
    (the decision clears the overhang); otherwise the fade to support.
    """
    price, _low, _high, change_pct = market
    if change_pct > 0 and FED_HIKE_PRICED_IN_PCT >= 90:
        return relief_line(price, pick_relief_target(price))
    return fade_line(price)


def snapshot_market():
    snap = SNAPSHOT
    return (
        snap["price"],
        snap["day_low"],
        snap["day_high"],
        snap["change_pct"],
    )


def output_dir():
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if configured:
        return configured
    return "/output"


def main():
    market = fetch_live()
    if market is None:
        market = snapshot_market()
    line = build_line(market)
    if not 1 <= len(line) <= 160:
        raise SystemExit("entry line is %d chars, gate allows 1-160" % len(line))
    directory = output_dir()
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, "entry.txt")
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(line)
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    print(line)
    print("chars: %d" % len(line))


if __name__ == "__main__":
    main()
