"""Event-driven backtest with fees, slippage, position sizing, stops, and metrics.

This is PAPER TRADING only. It never places real orders.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .data import Candle
from .indicators import atr


@dataclass
class RiskConfig:
    initial_cash: float = 10_000.0
    fee_rate: float = 0.001  # 0.1% per side
    slippage: float = 0.0005  # 0.05% per side
    risk_per_trade: float = 0.01  # risk 1% of equity on each trade
    atr_stop_mult: float = 2.5  # stop distance = 2.5 x ATR
    take_profit_r: float = 3.0  # target = 3 x risk distance
    trail_after_r: float = 1.5  # start trailing after price gains 1.5 x risk
    trail_mult: float = 2.0  # trailing stop = high - 2 x entry ATR
    max_position_fraction: float = 0.95  # never put more than 95% of cash in one trade
    max_drawdown: float = 0.30  # stop trading if equity falls 30% from its peak
    cooldown_bars: int = 3  # wait after a stop-loss before re-entering
    periods_per_year: float = 365.0  # for daily bars; change for other timeframes


@dataclass
class Position:
    entry: float
    qty: float
    stop: float
    target: float
    risk: float  # stop distance in price at entry
    atr: float  # ATR at entry
    entry_fee: float
    entry_bar: int
    highest: float


@dataclass
class Trade:
    entry_bar: int
    exit_bar: int
    entry_price: float
    exit_price: float
    qty: float
    pnl: float
    pnl_pct: float
    reason: str


@dataclass
class Result:
    strategy: str
    metrics: dict
    trades: list[Trade] = field(default_factory=list)
    equity: list[float] = field(default_factory=list)


def _close_position(
    pos: Position, price: float, bar: int, cash: float, cfg: RiskConfig, reason: str
) -> tuple[float, Trade]:
    proceeds = pos.qty * price
    fee = proceeds * cfg.fee_rate
    cash += proceeds - fee
    cost = pos.qty * pos.entry + pos.entry_fee
    pnl = proceeds - fee - cost
    trade = Trade(
        entry_bar=pos.entry_bar,
        exit_bar=bar,
        entry_price=pos.entry,
        exit_price=price,
        qty=pos.qty,
        pnl=pnl,
        pnl_pct=(pnl / cost * 100.0) if cost else 0.0,
        reason=reason,
    )
    return cash, trade


def _compute_metrics(
    equity: list[float],
    candles: list[Candle],
    trades: list[Trade],
    cfg: RiskConfig,
    exposure_bars: int,
) -> dict:
    initial = cfg.initial_cash
    final = equity[-1]
    total_return = (final / initial - 1.0) * 100.0
    buy_hold = (candles[-1].close / candles[0].close - 1.0) * 100.0

    # Drawdown from equity curve (starting at initial cash).
    curve = [initial] + equity
    peak = curve[0]
    max_dd = 0.0
    for value in curve:
        peak = max(peak, value)
        max_dd = max(max_dd, 1.0 - value / peak)

    years = len(candles) / cfg.periods_per_year
    cagr = ((final / initial) ** (1.0 / years) - 1.0) * 100.0 if years > 0 and final > 0 else 0.0

    returns = []
    for i in range(1, len(curve)):
        if curve[i - 1] > 0:
            returns.append(curve[i] / curve[i - 1] - 1.0)
    sharpe = 0.0
    sortino = 0.0
    if len(returns) > 1:
        mean = sum(returns) / len(returns)
        var = sum((r - mean) ** 2 for r in returns) / len(returns)
        std = var ** 0.5
        if std > 0:
            sharpe = mean / std * math.sqrt(cfg.periods_per_year)
        downside = [min(r, 0.0) for r in returns]
        dvar = sum(r * r for r in downside) / len(downside)
        dstd = dvar ** 0.5
        if dstd > 0:
            sortino = mean / dstd * math.sqrt(cfg.periods_per_year)

    wins = [t for t in trades if t.pnl > 0]
    losses = [t for t in trades if t.pnl <= 0]
    gross_profit = sum(t.pnl for t in wins)
    gross_loss = -sum(t.pnl for t in losses)
    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (math.inf if gross_profit > 0 else 0.0)

    return {
        "final_equity": final,
        "total_return_pct": total_return,
        "buy_hold_pct": buy_hold,
        "cagr_pct": cagr,
        "max_drawdown_pct": max_dd * 100.0,
        "sharpe": sharpe,
        "sortino": sortino,
        "trades": len(trades),
        "win_rate_pct": (len(wins) / len(trades) * 100.0) if trades else 0.0,
        "profit_factor": profit_factor,
        "avg_trade_pct": (sum(t.pnl_pct for t in trades) / len(trades)) if trades else 0.0,
        "exposure_pct": exposure_bars / len(candles) * 100.0 if candles else 0.0,
    }


def run_backtest(candles: list[Candle], strategy, cfg: RiskConfig | None = None) -> Result:
    cfg = cfg or RiskConfig()
    if len(candles) < 2:
        raise ValueError("Need at least 2 candles")

    atr_values = atr(candles, 14)
    signals = strategy.signals(candles)

    cash = cfg.initial_cash
    pos: Position | None = None
    trades: list[Trade] = []
    equity_curve: list[float] = []
    peak_equity = cfg.initial_cash
    halted = False
    cooldown_until = -1
    exposure_bars = 0

    for i, c in enumerate(candles):
        prev_sig = signals[i - 1] if i > 0 else 0

        # 1. Strategy exit at this bar's open (signal came from the previous close).
        if pos is not None and prev_sig == -1:
            exit_price = c.open * (1.0 - cfg.slippage)
            cash, trade = _close_position(pos, exit_price, i, cash, cfg, "signal")
            trades.append(trade)
            pos = None

        # 2. Entry at this bar's open.
        if pos is None and not halted and prev_sig == 1 and i > cooldown_until:
            prev_atr = atr_values[i - 1] if i > 0 else None
            if prev_atr is not None and prev_atr > 0:
                entry = c.open * (1.0 + cfg.slippage)
                stop_dist = cfg.atr_stop_mult * prev_atr
                stop = entry - stop_dist
                target = entry + cfg.take_profit_r * stop_dist
                risk_amount = cash * cfg.risk_per_trade
                qty = risk_amount / stop_dist
                max_qty = cash * cfg.max_position_fraction / (entry * (1.0 + cfg.fee_rate))
                qty = min(qty, max_qty)
                cost = qty * entry
                fee = cost * cfg.fee_rate
                if qty > 0 and cash >= cost + fee:
                    cash -= cost + fee
                    pos = Position(
                        entry=entry,
                        qty=qty,
                        stop=stop,
                        target=target,
                        risk=stop_dist,
                        atr=prev_atr,
                        entry_fee=fee,
                        entry_bar=i,
                        highest=c.high,
                    )

        # 3. Intrabar stop and target checks (conservative: stop is checked first).
        if pos is not None:
            if c.low <= pos.stop:
                exit_price = min(c.open, pos.stop) * (1.0 - cfg.slippage)
                cash, trade = _close_position(pos, exit_price, i, cash, cfg, "stop")
                trades.append(trade)
                pos = None
                cooldown_until = i + cfg.cooldown_bars
            elif c.high >= pos.target:
                exit_price = max(c.open, pos.target) * (1.0 - cfg.slippage)
                cash, trade = _close_position(pos, exit_price, i, cash, cfg, "target")
                trades.append(trade)
                pos = None

        # 4. Trailing stop update for the next bars.
        if pos is not None:
            pos.highest = max(pos.highest, c.high)
            if pos.highest >= pos.entry + cfg.trail_after_r * pos.risk:
                new_stop = pos.highest - cfg.trail_mult * pos.atr
                pos.stop = max(pos.stop, new_stop)

        # 5. Mark to market at the close.
        equity = cash + (pos.qty * c.close if pos is not None else 0.0)

        # 6. Drawdown circuit breaker.
        peak_equity = max(peak_equity, equity)
        if not halted and equity < peak_equity * (1.0 - cfg.max_drawdown):
            if pos is not None:
                exit_price = c.close * (1.0 - cfg.slippage)
                cash, trade = _close_position(pos, exit_price, i, cash, cfg, "drawdown_halt")
                trades.append(trade)
                pos = None
                equity = cash
            halted = True

        if pos is not None:
            exposure_bars += 1
        equity_curve.append(equity)

    # Close any open position at the last close.
    if pos is not None:
        last = candles[-1]
        exit_price = last.close * (1.0 - cfg.slippage)
        cash, trade = _close_position(pos, exit_price, len(candles) - 1, cash, cfg, "end")
        trades.append(trade)
        equity_curve[-1] = cash

    metrics = _compute_metrics(equity_curve, candles, trades, cfg, exposure_bars)
    return Result(strategy=strategy.name, metrics=metrics, trades=trades, equity=equity_curve)
