#!/usr/bin/env python3
"""Run the paper-trading agent on synthetic data or a CSV file.

Usage:
    python3 run_agent.py                       # synthetic market, seed 42
    python3 run_agent.py --seed 7 --bars 1200
    python3 run_agent.py --csv my_candles.csv --periods-per-year 365
"""

from __future__ import annotations

import argparse

from trading_agent import (
    Ensemble,
    MeanReversion,
    Momentum,
    RiskConfig,
    TrendFollowing,
    load_csv,
    run_backtest,
    synthetic_candles,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Paper-trading agent backtest")
    parser.add_argument("--csv", help="Path to OHLCV CSV (timestamp,open,high,low,close,volume)")
    parser.add_argument("--bars", type=int, default=800, help="Synthetic bars (default 800)")
    parser.add_argument("--seed", type=int, default=42, help="Synthetic data seed (default 42)")
    parser.add_argument("--cash", type=float, default=10_000.0, help="Starting paper cash")
    parser.add_argument(
        "--periods-per-year",
        type=float,
        default=365.0,
        help="Bars per year for annualized metrics (default 365)",
    )
    args = parser.parse_args()

    if args.csv:
        candles = load_csv(args.csv)
        source = args.csv
    else:
        candles = synthetic_candles(args.bars, args.seed)
        source = f"synthetic market (seed={args.seed}, {args.bars} bars)"

    cfg = RiskConfig(initial_cash=args.cash, periods_per_year=args.periods_per_year)
    strategies = [TrendFollowing(), Momentum(), MeanReversion(), Ensemble()]

    print(f"Data: {source}")
    print(f"Paper cash: ${args.cash:,.2f} | Fee: {cfg.fee_rate:.2%}/side | Slippage: {cfg.slippage:.2%}/side")
    print(f"Risk per trade: {cfg.risk_per_trade:.1%} | Stop: {cfg.atr_stop_mult}x ATR | "
          f"Target: {cfg.take_profit_r}R | Max drawdown stop: {cfg.max_drawdown:.0%}")
    print()
    header = (
        f"{'Strategy':<17} {'Return':>9} {'Buy&Hold':>9} {'CAGR':>8} {'MaxDD':>8} "
        f"{'Sharpe':>7} {'Trades':>7} {'Win%':>7} {'PF':>6} {'AvgTr%':>8} {'Exp%':>6}"
    )
    print(header)
    print("-" * len(header))
    for strategy in strategies:
        result = run_backtest(candles, strategy, cfg)
        m = result.metrics
        pf = "inf" if m["profit_factor"] == float("inf") else f"{m['profit_factor']:.2f}"
        print(
            f"{strategy.name:<17} {m['total_return_pct']:>8.2f}% {m['buy_hold_pct']:>8.2f}% "
            f"{m['cagr_pct']:>7.2f}% {m['max_drawdown_pct']:>7.2f}% {m['sharpe']:>7.2f} "
            f"{m['trades']:>7} {m['win_rate_pct']:>6.1f}% {pf:>6} "
            f"{m['avg_trade_pct']:>7.2f}% {m['exposure_pct']:>5.1f}%"
        )

    print()
    print("Paper trading only. No real orders. Past or simulated results do not predict future profits.")


if __name__ == "__main__":
    main()
