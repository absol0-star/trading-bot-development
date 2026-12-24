"""A paper-trading agent: strategies, risk control, and an honest backtest."""

from .backtest import RiskConfig, run_backtest
from .data import Candle, load_csv, synthetic_candles
from .strategies import Ensemble, MeanReversion, Momentum, TrendFollowing

__all__ = [
    "Candle",
    "synthetic_candles",
    "load_csv",
    "RiskConfig",
    "run_backtest",
    "TrendFollowing",
    "Momentum",
    "MeanReversion",
    "Ensemble",
]
