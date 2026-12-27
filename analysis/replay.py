"""Rebuild the After the Order case from public USD-M futures archives."""
import argparse
import hashlib
import itertools
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

SYMBOLS = """BTC ETH SOL BNB XRP DOGE ADA TRX LINK AVAX LTC BCH DOT UNI NEAR AAVE
XLM SUI ETC FIL ATOM APT OP ARB INJ WLD 1000PEPE 1000SHIB 1000BONK SEI TIA""".split()
DAY = "2025-09-09"
START = int(pd.Timestamp(DAY, tz="UTC").timestamp()) * 1000
BASE = "https://data.binance.vision/data/futures/um/"


def archive(cache, name):
    path = cache / ("futures_um_" + name.replace("/", "_"))
    check = path.with_suffix(".zip.CHECKSUM")
    for local, suffix in [(check, ".CHECKSUM"), (path, "")]:
        if not local.exists():
            with urlopen(BASE + name + suffix, timeout=90) as response:
                data = response.read()
            with local.open("xb") as out:
                out.write(data)
    with path.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != check.read_text().split()[0]:
            raise ValueError(f"Checksum failed for {name}")
    return path


def screen(cache, close, ranks, high):
    """Compare isolated first touches. Each signal gets an intact book."""
    side = ranks.ge(29).astype(int) - ranks.le(3).astype(int)
    weight = Decimal(5000) / 84
    book = {s: [weight * sign / Decimal(str(p)) if sign else Decimal(0)
                for sign, p in zip(side[s], close[s])] for s in SYMBOLS}
    periods = [("2025-01-09", "2026-06-17"), ("2026-07-01", "2026-11-17")]
    groups = []
    minute_files = {}
    for start, end in periods:
        days = side.loc[start:end]
        for gain in (100, 50, 25):
            rows = []
            for day, signals in days.iterrows():
                i = close.index.get_loc(day)
                for s in signals.index[signals == 1]:
                    target = float(Decimal(str(close.at[day, s])) * (100 + gain) / 100)
                    window = high[s].iloc[24*i:24*(i+14)]
                    assert len(window) == 336
                    qualifying = window >= target
                    if not qualifying.any():
                        continue
                    hour = qualifying.idxmax()
                    touch = hour
                    # Only the midnight candle can straddle the 00:20 roll.
                    if hour.hour == 0:
                        if (s, hour) not in minute_files:
                            pair = s + "USDT"
                            name = f"daily/klines/{pair}/1m/{pair}-1m-{hour:%Y-%m-%d}.zip"
                            df = pd.read_csv(archive(cache, name), nrows=60)
                            assert pd.date_range(hour, periods=60, freq="min").equals(
                                pd.DatetimeIndex(pd.to_datetime(df.open_time, unit="ms", utc=True)))
                            assert df.high.max() == window.at[hour]
                            minute_files[s, hour] = df.high
                        touch += pd.Timedelta(minutes=int((minute_files[s, hour] >= target).idxmax()))
                    roll = close.index.get_loc(hour.normalize()) - int(touch.hour == 0 and touch.minute < 20)
                    q = book[s][i]
                    net = sum(book[s][roll-13:roll+1])
                    if roll < i:
                        state = "Early"
                    elif net <= 0:
                        state = "Zero"
                    else:
                        state = "Full" if net >= q else "Partial"
                    rows.append([s, str(day.date()), str(hour.date()), state, float(f"{q:.9g}"), float(f"{net:.9g}")])
            counts = Counter(r[3] for r in rows)
            print(start, end, gain, "%", len(days)*3, "signals,", len(rows), "hits,",
                  len({r[0] for r in rows}), "symbols,", len({r[2] for r in rows}), "dates", dict(counts))
            groups.append([start, end, gain, len(days)*3, rows])
    print(len(minute_files), "midnight minute archives")
    return groups


def signals(cache, full):
    first = "2024-12" if full else "2025-08"
    stop = "2026-12" if full else "2025-10"
    times = pd.date_range(first, stop, freq="h", inclusive="left", tz="UTC")
    closes, highs = {}, {}
    def load_symbol(symbol):
        pair = symbol + "USDT"
        files = (f"monthly/klines/{pair}/1h/{pair}-1h-{d:%Y-%m}.zip"
                 for d in pd.date_range(first, stop, freq="MS", inclusive="left"))
        df = pd.concat([pd.read_csv(archive(cache, f), usecols=["open_time", "high", "close"])
                        for f in files], ignore_index=True)
        assert times.equals(pd.DatetimeIndex(pd.to_datetime(df.open_time, unit="ms", utc=True)))
        assert (df.high >= df.close).all() and (df.close > 0).all()
        return df.close.to_numpy(), df.high.to_numpy()

    with ThreadPoolExecutor(max_workers=4) as pool:
        for symbol, pair in zip(SYMBOLS, pool.map(load_symbol, SYMBOLS), strict=True):
            closes[symbol], highs[symbol] = pair
    # Signal at midnight UTC. Only completed daily bars enter the ranking.
    close = pd.DataFrame(closes, index=times).shift().iloc[::24]
    ranks = close.pct_change(7, fill_method=None).rank(axis=1, method="first")
    high = pd.DataFrame(highs, index=times)
    if full:
        data = screen(cache, close, ranks, high)
        page = (Path(__file__).parents[1] / "prototype/index.html").read_text(encoding="utf-8")
        packed = page.split('<script type="application/json" id="observations">')[1].split("</script>")[0]
        assert data == json.loads(packed), "Screen differs from the offline observations"
        print("Verified", sum(len(g[4]) for g in data), "signal-target rows in the offline page")
    # The Aug 26 slot still counts at 00:17 UTC, before the 00:20 roll.
    assert 3 < ranks.WLD.at["2025-08-26"] < 29
    span = ranks.WLD.loc["2025-08-27":DAY]
    picks = span[(span <= 3) | (span >= 29)]
    prices = close.WLD.loc[picks.index]
    assert len(span) == 14 and list(picks.index.day) == [3, 4, 7, 8, 9]
    assert list(picks) == [2, 3, 30, 31, 31]
    assert prices.tolist() == [.8883, .8980, .9635, 1.0319, 1.5693]
    assert high.WLD.loc["2025-09-07":"2025-09-08"].max() < prices.iloc[2] * 2
    print("WLD ranks:", picks.astype(int).tolist(), "reference prices:", prices.tolist())
    return [(1 if rank >= 29 else -1) * Decimal(5000) / 84 / Decimal(str(px))
            for rank, px in zip(picks, prices, strict=True)]


def trades(cache):
    bars = pd.read_csv(archive(cache, f"daily/klines/WLDUSDT/1m/WLDUSDT-1m-{DAY}.zip"))
    assert list(bars.open_time) == list(range(START, START + 86400000, 60000))
    path = archive(cache, f"daily/trades/WLDUSDT/WLDUSDT-trades-{DAY}.zip")
    tape = pd.read_csv(path, usecols=["time", "price", "id"])
    assert tape.time.is_monotonic_increasing and tape.id.diff().iloc[1:].gt(0).all()
    millis = tape.time - START
    candles = tape.groupby(millis // 60000).price.agg(["first", "max", "min", "last", "size"])
    assert (candles.to_numpy() == bars[["open", "high", "low", "close", "count"]].to_numpy()).all()
    target = 1.9270
    at_price = millis[tape.price >= target]
    hits = at_price[at_price < 260 * 60000]
    per_sec = (hits // 1000).value_counts().sort_index().to_dict()
    assert per_sec == {1048: 197, 1049: 1501, 1050: 1695, 1051: 771, 1052: 453}
    assert (hits.min(), hits.max(), at_price.iloc[len(hits)]) == (1048798, 1052767, 24477314)
    second_hit = millis[tape.price >= 2.0638].iloc[0]
    assert second_hit == 37269373
    print("Later opportunities (UTC ms after midnight):", at_price.iloc[len(hits)], second_hit)
    assert bars.high.iloc[:260].max() == 1.9409 and bars.high.iloc[20:260].max() == 1.8951
    assert bars.open.iloc[260] == 1.8370 and len(tape) == 11767767
    print(f"{len(tape):,} rows. All 1,440 OHLC and count records agree. Noncontiguous ID steps:",
          (tape.id.diff() > 1).sum())
    print("Qualifying prints:", len(hits), "per UTC second:", per_sec)
    return per_sec


def exit_split(net, leg, filled):
    """Split a retired long into remaining reduction and new short, in units.

    Use Decimal quantities. Net includes the leg and excludes this exit's fills.
    Requires an otherwise aligned book, no intervening trades and a known fill.
    """
    if filled is None:
        return None
    if not all(x.is_finite() for x in (net, leg, filled)) or leg <= 0:
        raise ValueError("Invalid quantity")
    if not 0 <= filled <= min(leg, max(0, net)):
        raise ValueError("Fill exceeds the leg or available long")
    reduction = min(leg, max(0, net))
    return reduction - filled, leg - reduction


def fit_rule(cases):
    """Learn a vote threshold and clock cutoff from time-sorted simulation labels."""
    best = (len(cases) + 1, 0, 0)
    for votes in (1, 2, 3):
        errors = sum((omitted >= votes) != full for _, omitted, full in cases)
        for time, rows in itertools.groupby(cases, key=lambda case: case[0]):
            # Extending the cutoff flips only cases that were one vote short.
            errors += sum(1 - 2 * full for _, omitted, full in rows if omitted == votes - 1)
            best = min(best, (errors, time, votes))
    return best


def partial_buy(q, last_print, bought):
    """Count unavoidable errors when arrival time and omission count are all we see."""
    a, b, claim, other, order = q
    if not bought.is_finite() or not 0 <= bought <= order:
        raise ValueError("Buy exceeds order or is invalid")
    cases = []
    conflicts = 0
    for t in range(60, 1201):
        long = claim + other + (bought if t <= last_print else 0)
        # The two middle states give the model the same input (t, 1).
        labels = [long + short >= claim for short in (a + b, b, a, 0)]
        conflicts += labels[1] != labels[2]
        cases.extend(zip([t] * 4, (0, 1, 1, 2), labels))
    return conflicts, fit_rule(cases)[0]


def shared_exit(net, first, second, filled):
    """Upper bounds in priority order, conditional on the first order being final."""
    available = max(0, net)
    limit = min(available, first)
    if filled is None:
        return limit, None
    if not filled.is_finite() or not 0 <= filled <= limit:
        raise ValueError("First fill outside the available inventory")
    return limit, min(second, available - filled)


def evaluate_split(cases, held_out):
    train = [case for case in cases if not held_out(case[0])]
    test = [case for case in cases if held_out(case[0])]
    errors, first, votes = fit_rule(train)
    assert errors == 0 and votes == 2
    # With perfect separation the first negative needing one more vote bounds the cutoff.
    last = next(t for t, n, y in train if n == votes - 1 and not y) - 1
    misses = deferred = 0
    for t, n, y in test:
        early = n + (t <= first) >= votes
        late = n + (t <= last) >= votes
        misses += early != y
        deferred += early != late
        assert early == y or (not early and late)
    print(f"Train {len(train)}, test {len(test)}, cutoff {first}..{last}s, votes {votes}, "
          f"misses {misses}, deferred {deferred}, errors among decided 0")
    return first, last, misses, deferred


def audit(q, seconds):
    first, second, claim, other, new = q
    before = first + second + claim + other
    print(f"Net before {before:+.6f}, after {before + new:+.6f}, after retirement {before + new - claim:+.6f}")
    for fill in (Decimal(0), Decimal(10), before + new):
        close, short = exit_split(before + new, claim, fill)
        print(f"Earlier arrival: filled {fill:.6f}, left to close {close:.6f}, new short {short:.6f}")
        assert short == claim - (before + new)
    best = [0] * 4
    counts = [0] * 4
    full = [0] * 4
    cases = []
    size_errors = 0
    joint_misses = []
    last_print = max(seconds)
    for activation, omit_a, omit_b in itertools.product(range(60, 1201), [False, True], [False, True]):
        old = before - first * omit_a - second * omit_b
        # Spend the available net long only once, even when multiple prints qualify.
        used = Decimal(0)
        for sec in seconds:
            net = old + (new if sec >= activation else 0)
            used += min(claim - used, max(0, net - used))
        edits = int(activation != 1200) + omit_a + omit_b
        counts[edits] += 1
        best[edits] = max(best[edits], used)
        full[edits] += used == claim
        cases.append((activation, omit_a + omit_b, used == claim))
        enough = old + new >= claim
        size_errors += enough != (used == claim)
        if (activation <= last_print and enough) != (used == claim):
            assert used == claim
            joint_misses.append(activation)
    print("Changes / states / full capacity / best units")
    for i in range(4):
        print(i, counts[i], full[i], f"{best[i]:.6f}")
    assert counts == [1, 1142, 2281, 1140] and full == [0, 0, 1987, 1140]
    assert round(best[1], 4) == Decimal("53.1776") and best[2] == claim
    assert round((before + new) / claim * 100, 2) == Decimal("39.01")
    assert fit_rule(cases) == (0, 1052, 2)
    even = evaluate_split(cases, lambda t: t % 2 == 0)
    odd = evaluate_split(cases, lambda t: t % 2 == 1)
    gap = evaluate_split(cases, lambda t: t // 60 == 17)
    assert even == (1051, 1052, 2, 2) and odd == (1052, 1053, 0, 2)
    assert gap == (1019, 1079, 66, 120)
    hidden = [(t, n, y) for t, n, y in cases if t // 60 == 17]
    assert all(((n + (t <= gap[0]) >= 2) != (n + (t <= gap[1]) >= 2)) == (n == 1)
               for t, n, _ in hidden)
    assert Counter(n for _, n, _ in hidden) == {0: 60, 1: 120, 2: 60}
    print("Decisions on time-sensitive rows: 0 of 120")
    nine = Decimal(9)
    conflicts, refit = partial_buy(q, last_print, nine)
    assert conflicts == refit == 993
    for short in (second, first):
        print(f"9 WLD buy: need {-short-other:.6f}, net {short+other+claim+nine:.6f}")
    print("Conflicting pairs / minimum refit errors / ambiguous rows:", conflicts, refit, conflicts*2)
    available = before + new
    for earlier, later in ((claim, other), (other, claim)):
        for traded in (Decimal(0), Decimal(10), available, None):
            cap, left = shared_exit(available, earlier, later, traded)
            assert cap == available and left == (None if traded is None else available - traded)
    print(f"Two independent caps {2*available:.6f}, shared limit {available:.6f}")
    baselines = [sum(not y for _, _, y in cases),
                 sum((t <= last_print) != y for t, _, y in cases), size_errors, len(joint_misses)]
    print("Errors for price / time / final size / time AND size / held-out votes:", *baselines, even[2]+odd[2])
    print("Time AND size misses within 00:17:", sum(t // 60 == 17 for t in joint_misses))
    assert baselines == [1437, 1141, 296, 148] and joint_misses == list(range(1053, 1201))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="Folder for checksum-verified public ZIPs")
    parser.add_argument("--screen", action="store_true", help="Verify both 31-market samples against the offline page")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O so the reconstruction checks are enabled")
    args.cache.mkdir(parents=True, exist_ok=True)
    audit(signals(args.cache, args.screen), trades(args.cache))
