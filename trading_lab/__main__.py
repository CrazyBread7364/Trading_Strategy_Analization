"""Uso: python -m trading_lab --strategy sma_cross --param fast=20 --param slow=100"""

import argparse
from pathlib import Path

import pandas as pd

from . import data, engine, metrics, report
from .strategies import STRATEGIES


def parse_params(items):
    params = {}
    for item in items:
        key, _, value = item.partition("=")
        params[key] = int(value)
    return params


def main(argv=None):
    parser = argparse.ArgumentParser(prog="trading_lab", description="Backtest de estrategias.")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="1h", choices=data.INTERVALS)
    parser.add_argument("--start", default="2021-01", help="mes inicial AAAA-MM")
    parser.add_argument("--end", default="2025-12", help="mes final AAAA-MM")
    parser.add_argument("--csv", help="usar un CSV propio en lugar de descargar")
    parser.add_argument("--strategy", default="sma_cross", choices=STRATEGIES)
    parser.add_argument("--param", action="append", default=[], metavar="nombre=entero")
    parser.add_argument("--capital", type=float, default=10_000)
    parser.add_argument("--fee", type=float, default=0.001, help="comisión por operación")
    parser.add_argument("--slippage", type=float, default=0.0005)
    parser.add_argument("--out", default="reports")
    args = parser.parse_args(argv)

    if args.csv:
        frame, label = data.load_csv(args.csv), Path(args.csv).stem
    else:
        frame = data.load(args.symbol, args.interval, args.start, args.end)
        label = f"{args.symbol}_{args.interval}"

    quality = data.quality_report(frame, args.interval)
    print("Datos:", ", ".join(f"{k}={v}" for k, v in quality.items()))
    frame = frame[~frame.index.duplicated()]
    print(f"Periodo: {frame.index[0]:%Y-%m-%d} a {frame.index[-1]:%Y-%m-%d}\n")

    signal = STRATEGIES[args.strategy](frame, **parse_params(args.param))
    options = dict(capital=args.capital, fee=args.fee, slippage=args.slippage)
    result = engine.run(frame, signal, **options)
    hold = engine.run(frame, pd.Series(1, index=frame.index), **options)

    print(metrics.table({
        args.strategy: metrics.compute(result, args.capital),
        "comprar y mantener": metrics.compute(hold, args.capital),
    }))

    stem = f"{label}_{args.strategy}"
    out = Path(args.out)
    report.plot({args.strategy: result.equity, "comprar y mantener": hold.equity},
                out / f"{stem}.png", f"{label} · {args.strategy}")
    result.trades.to_csv(out / f"{stem}_operaciones.csv", index=False)
    print(f"\nInforme guardado en {out}/{stem}.png y {out}/{stem}_operaciones.csv")


if __name__ == "__main__":
    main()
