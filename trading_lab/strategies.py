"""Estrategias. Cada una devuelve la posición deseada al CIERRE de cada vela:
1 = estar comprado, 0 = estar fuera. El motor la ejecuta en la vela siguiente.

Regla de oro: el valor de una vela solo puede usar datos de esa vela y anteriores.

Para añadir una estrategia, escribe una función y regístrala en STRATEGIES.
"""

import pandas as pd


def sma_cross(frame, fast=20, slow=100):
    """Comprado mientras la media rápida está por encima de la lenta."""
    if not 0 < fast < slow:
        raise ValueError("Se necesita 0 < fast < slow")
    close = frame["close"]
    return (close.rolling(fast).mean() > close.rolling(slow).mean()).astype(int)


def rsi_reversion(frame, period=14, lower=30, upper=55):
    """Compra cuando el RSI cae bajo `lower` y vende cuando supera `upper`."""
    if period < 1 or lower >= upper:
        raise ValueError("Se necesita period >= 1 y lower < upper")
    change = frame["close"].diff()
    gain = change.clip(lower=0).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    loss = (-change.clip(upper=0)).ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rsi = 100 * gain / (gain + loss)
    signal = pd.Series(float("nan"), index=frame.index)
    signal[rsi < lower] = 1
    signal[rsi > upper] = 0
    return signal.ffill().fillna(0).astype(int)


STRATEGIES = {"sma_cross": sma_cross, "rsi_reversion": rsi_reversion}
