"""Métricas de un resultado de backtest."""

import math

import pandas as pd


def compute(result, capital):
    equity = result.equity
    # El capital inicial cuenta como primer punto: así entran los costes de la primera compra.
    curve = pd.concat([pd.Series([capital]), equity.reset_index(drop=True)], ignore_index=True)
    returns = curve.pct_change().dropna()

    step = equity.index.to_series().diff().median()
    bars_per_year = pd.Timedelta(days=365) / step
    years = len(equity) / bars_per_year
    total = equity.iloc[-1] / capital - 1
    std = returns.std()

    closed = result.trades[result.trades["closed"]]["return"]
    gains, losses = closed[closed > 0].sum(), -closed[closed < 0].sum()

    return {
        "Rentabilidad total": total,
        "Rentabilidad anual": (1 + total) ** (1 / years) - 1 if years >= 1 else math.nan,
        "Caída máxima": (curve / curve.cummax() - 1).min(),
        "Sharpe": returns.mean() / std * math.sqrt(bars_per_year) if std > 0 else math.nan,
        "Operaciones cerradas": len(closed),
        "Aciertos": (closed > 0).mean() if len(closed) else math.nan,
        "Factor de beneficio": gains / losses if losses > 0 else math.nan,
        "Tiempo en mercado": result.position.mean(),
    }


PERCENT = {"Rentabilidad total", "Rentabilidad anual", "Caída máxima", "Aciertos", "Tiempo en mercado"}


def format_value(name, value):
    if isinstance(value, float) and math.isnan(value):
        return "-"
    if name in PERCENT:
        return f"{value:.1%}"
    return str(value) if isinstance(value, int) else f"{value:.2f}"


def table(columns):
    """Texto con una columna por cada entrada {título: métricas}."""
    names = next(iter(columns.values())).keys()
    lines = [f"{'':24}" + "".join(f"{title:>18}" for title in columns)]
    for name in names:
        lines.append(f"{name:24}" + "".join(f"{format_value(name, m[name]):>18}" for m in columns.values()))
    return "\n".join(lines)
