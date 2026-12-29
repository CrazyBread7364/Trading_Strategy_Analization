"""Motor de backtesting: solo compra (long), sin apalancamiento, con todo el capital."""

from dataclasses import dataclass

import pandas as pd


@dataclass
class Result:
    equity: pd.Series   # valor de la cuenta al cierre de cada vela
    trades: pd.DataFrame
    position: pd.Series  # 1 si había posición abierta al cierre de la vela


def run(frame, signal, capital=10_000.0, fee=0.001, slippage=0.0005):
    """Simula `signal` sobre `frame`.

    La señal calculada al cierre de la vela t se ejecuta en la apertura de t+1.
    `fee` y `slippage` son fracciones por operación (0.001 = 0,1 %).
    """
    if not signal.index.equals(frame.index):
        raise ValueError("La señal debe tener el mismo índice que los datos")
    if not signal.isin([0, 1]).all():
        raise ValueError("La señal solo puede contener 0 o 1")

    target = signal.shift(1, fill_value=0)
    cash, units = float(capital), 0.0
    entry = None
    equity, position, trades = [], [], []

    for time, open_, close, wanted in zip(frame.index, frame["open"], frame["close"], target):
        if wanted and not units:
            price = open_ * (1 + slippage)
            units = cash / (price * (1 + fee))
            entry = (time, price, cash)
            cash = 0.0
        elif not wanted and units:
            price = open_ * (1 - slippage)
            cash = units * price * (1 - fee)
            trades.append(_trade(entry, time, price, cash, closed=True))
            units = 0.0
        equity.append(cash + units * close)
        position.append(int(units > 0))

    if units:  # posición aún abierta: se valora al último cierre
        trades.append(_trade(entry, frame.index[-1], frame["close"].iloc[-1], equity[-1], closed=False))

    columns = ["entry_time", "entry_price", "exit_time", "exit_price", "return", "closed"]
    return Result(
        equity=pd.Series(equity, index=frame.index, name="equity"),
        trades=pd.DataFrame(trades, columns=columns),
        position=pd.Series(position, index=frame.index, name="position"),
    )


def _trade(entry, exit_time, exit_price, exit_value, closed):
    entry_time, entry_price, entry_value = entry
    return {
        "entry_time": entry_time, "entry_price": entry_price,
        "exit_time": exit_time, "exit_price": exit_price,
        "return": exit_value / entry_value - 1, "closed": closed,
    }
