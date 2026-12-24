"""Trading strategies. Each one returns a per-bar signal: +1 buy, -1 sell/exit, 0 hold.

Signals use only data up to and including that bar. The backtest executes
a signal on the NEXT bar's open, so there is no look-ahead.
"""

from __future__ import annotations

from .data import Candle
from .indicators import bollinger, ema, rsi, sma


class Strategy:
    name = "base"

    def signals(self, candles: list[Candle]) -> list[int]:
        raise NotImplementedError


class TrendFollowing(Strategy):
    """Buy when a fast average is above a slow average and price is above the long trend."""

    name = "trend-following"

    def __init__(self, fast: int = 20, slow: int = 50, trend: int = 200) -> None:
        self.fast = fast
        self.slow = slow
        self.trend = trend

    def signals(self, candles: list[Candle]) -> list[int]:
        closes = [c.close for c in candles]
        fast = ema(closes, self.fast)
        slow = ema(closes, self.slow)
        trend = sma(closes, self.trend)
        out = [0] * len(closes)
        for i in range(len(closes)):
            if fast[i] is None or slow[i] is None or trend[i] is None:
                continue
            if fast[i] > slow[i] and closes[i] > trend[i]:
                out[i] = 1
            elif fast[i] < slow[i]:
                out[i] = -1
        return out


class Momentum(Strategy):
    """Buy when recent return is strong and price is above its medium average."""

    name = "momentum"

    def __init__(self, lookback: int = 20, entry_roc: float = 0.03, exit_roc: float = -0.02) -> None:
        self.lookback = lookback
        self.entry_roc = entry_roc
        self.exit_roc = exit_roc

    def signals(self, candles: list[Candle]) -> list[int]:
        closes = [c.close for c in candles]
        medium = sma(closes, 50)
        out = [0] * len(closes)
        for i in range(self.lookback, len(closes)):
            past = closes[i - self.lookback]
            if past <= 0 or medium[i] is None:
                continue
            roc = closes[i] / past - 1.0
            if roc > self.entry_roc and closes[i] > medium[i]:
                out[i] = 1
            elif roc < self.exit_roc or closes[i] < medium[i] * 0.95:
                out[i] = -1
        return out


class MeanReversion(Strategy):
    """Buy oversold dips (low RSI and below the lower Bollinger band); exit on recovery."""

    name = "mean-reversion"

    def __init__(self, rsi_period: int = 14, bb_period: int = 20, bb_mult: float = 2.0) -> None:
        self.rsi_period = rsi_period
        self.bb_period = bb_period
        self.bb_mult = bb_mult

    def signals(self, candles: list[Candle]) -> list[int]:
        closes = [c.close for c in candles]
        rsi_values = rsi(closes, self.rsi_period)
        middle, _upper, lower = bollinger(closes, self.bb_period, self.bb_mult)
        out = [0] * len(closes)
        for i in range(len(closes)):
            if rsi_values[i] is None or middle[i] is None or lower[i] is None:
                continue
            if rsi_values[i] < 30.0 and closes[i] < lower[i]:
                out[i] = 1
            elif rsi_values[i] > 55.0 or closes[i] > middle[i]:
                out[i] = -1
        return out


class Ensemble(Strategy):
    """Weighted vote of several strategies. Buy when the total vote is at least +1, sell at -1."""

    name = "ensemble"

    def __init__(self, members: list[tuple[Strategy, float]] | None = None) -> None:
        if members is None:
            members = [
                (TrendFollowing(), 1.0),
                (Momentum(), 1.0),
                (MeanReversion(), 1.0),
            ]
        self.members = members

    def signals(self, candles: list[Candle]) -> list[int]:
        votes = [[0] * len(candles) for _ in self.members]
        for j, (strategy, _weight) in enumerate(self.members):
            votes[j] = strategy.signals(candles)
        out = [0] * len(candles)
        for i in range(len(candles)):
            score = sum(weight * votes[j][i] for j, (_s, weight) in enumerate(self.members))
            if score >= 1.0:
                out[i] = 1
            elif score <= -1.0:
                out[i] = -1
        return out
