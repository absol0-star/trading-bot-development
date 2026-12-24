"""Price data: a synthetic market generator and a CSV loader."""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass


@dataclass
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float


def synthetic_candles(
    n: int = 800,
    seed: int = 42,
    start_price: float = 100.0,
) -> list[Candle]:
    """Build a fake market with bull, chop, bear, pump, and crash regimes.

    The data is deterministic for a given seed. It is not real market data.
    """
    rng = random.Random(seed)
    # (name, drift per bar, volatility per bar)
    regimes = [
        ("bull", 0.0030, 0.014),
        ("chop", 0.0000, 0.010),
        ("bear", -0.0035, 0.022),
        ("chop", 0.0000, 0.009),
        ("pump", 0.0080, 0.030),
        ("bear", -0.0060, 0.030),
        ("bull", 0.0035, 0.015),
    ]

    price = start_price
    candles: list[Candle] = []
    regime_index = 0
    bars_left = 0
    drift, vol = 0.0, 0.01

    for i in range(n):
        if bars_left <= 0:
            _, drift, vol = regimes[regime_index % len(regimes)]
            regime_index += 1
            bars_left = rng.randint(50, 120)
        bars_left -= 1

        ret = drift + vol * rng.gauss(0.0, 1.0)
        ret = max(-0.25, min(0.25, ret))

        open_ = price
        close = round(price * (1.0 + ret), 4)
        wick = (abs(ret) * 0.5 + vol * 0.5) * rng.random()
        high = round(max(open_, close) * (1.0 + wick), 4)
        low = round(min(open_, close) * (1.0 - wick * rng.random()), 4)
        volume = round(1000.0 * (1.0 + abs(ret) / max(vol, 1e-9)) * rng.uniform(0.5, 2.0), 2)

        candles.append(Candle(i, open_, high, low, close, volume))
        price = close

    return candles


def load_csv(path: str) -> list[Candle]:
    """Load OHLCV candles from a CSV with a header row.

    Required columns (case-insensitive): timestamp, open, high, low, close, volume.
    """
    candles: list[Candle] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty")
        fields = {name.strip().lower(): name for name in reader.fieldnames}
        required = ("timestamp", "open", "high", "low", "close", "volume")
        missing = [name for name in required if name not in fields]
        if missing:
            raise ValueError(f"CSV is missing columns: {', '.join(missing)}")
        for row in reader:
            candles.append(
                Candle(
                    timestamp=int(float(row[fields["timestamp"]])),
                    open=float(row[fields["open"]]),
                    high=float(row[fields["high"]]),
                    low=float(row[fields["low"]]),
                    close=float(row[fields["close"]]),
                    volume=float(row[fields["volume"]]),
                )
            )
    if len(candles) < 2:
        raise ValueError("CSV needs at least 2 candles")
    return candles
