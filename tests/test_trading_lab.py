import pandas as pd
import pytest

from trading_lab import data, engine, metrics
from trading_lab.strategies import STRATEGIES


def candles(opens, closes):
    index = pd.date_range("2024-01-01", periods=len(opens), freq="1h", tz="UTC", name="time")
    return pd.DataFrame({
        "open": opens, "close": closes,
        "high": [max(o, c) for o, c in zip(opens, closes)],
        "low": [min(o, c) for o, c in zip(opens, closes)],
        "volume": 1.0,
    }, index=index).astype(float)


def test_signal_is_executed_on_next_open():
    frame = candles([100, 110, 120, 130], [105, 115, 125, 135])
    signal = pd.Series([1, 1, 0, 0], index=frame.index)
    result = engine.run(frame, signal, capital=1000, fee=0, slippage=0)
    trade = result.trades.iloc[0]
    assert (trade["entry_price"], trade["exit_price"]) == (110, 130)
    assert result.equity.iloc[-1] == pytest.approx(1000 * 130 / 110)


def test_costs_are_charged_on_both_sides():
    frame = candles([100] * 4, [100] * 4)
    signal = pd.Series([1, 0, 0, 0], index=frame.index)
    result = engine.run(frame, signal, capital=1000, fee=0.01, slippage=0.01)
    assert result.equity.iloc[-1] == pytest.approx(1000 * (99 * 0.99) / (101 * 1.01))


def test_open_position_is_not_counted_as_closed_trade():
    frame = candles([100, 100, 100], [100, 100, 120])
    result = engine.run(frame, pd.Series(1, index=frame.index), capital=1000, fee=0, slippage=0)
    assert metrics.compute(result, 1000)["Operaciones cerradas"] == 0
    assert result.equity.iloc[-1] == pytest.approx(1200)


@pytest.mark.parametrize("name", STRATEGIES)
def test_strategies_do_not_look_ahead(name):
    closes = [100 + (i * 37) % 53 - (i * 11) % 29 for i in range(400)]
    frame = candles(closes, closes)
    full = STRATEGIES[name](frame)
    for cut in (150, 260, 333):
        pd.testing.assert_series_equal(STRATEGIES[name](frame.iloc[:cut]), full.iloc[:cut])


def test_milliseconds_and_microseconds_give_same_dates():
    ms = data.parse_klines(b"1735689600000,1,2,0.5,1.5,10\n")
    us = data.parse_klines(b"1735689600000000,1,2,0.5,1.5,10\n")
    assert ms.index[0] == us.index[0] == pd.Timestamp("2025-01-01", tz="UTC")


def test_quality_report_finds_gaps_and_duplicates():
    frame = candles([1, 1, 1, 1], [1, 1, 1, 1])
    broken = pd.concat([frame.iloc[[0, 1, 3]], frame.iloc[[1]]]).sort_index()
    report = data.quality_report(broken, "1h")
    assert (report["duplicadas"], report["faltantes"]) == (1, 1)
