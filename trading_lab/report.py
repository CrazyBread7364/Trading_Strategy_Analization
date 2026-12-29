"""Gráfica: capital de la estrategia frente a comprar y mantener, y caídas."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(curves, path, title):
    """`curves` es {nombre: serie de capital}."""
    figure, (top, bottom) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, height_ratios=[2, 1])
    for name, equity in curves.items():
        top.plot(equity.index, equity, label=name, linewidth=1)
        bottom.plot(equity.index, (equity / equity.cummax() - 1) * 100, linewidth=1)
    top.set_title(title)
    top.set_ylabel("Capital")
    top.legend()
    bottom.set_ylabel("Caída desde máximo (%)")
    for axis in (top, bottom):
        axis.grid(alpha=0.3)
    figure.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=130)
    plt.close(figure)
