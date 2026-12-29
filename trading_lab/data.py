"""Descarga, caché y revisión de velas históricas de Binance (mercado spot).

Fuente: el almacén público de datos históricos de Binance (data.binance.vision),
leído directamente desde su bucket de S3. No requiere cuenta ni API key.
"""

import hashlib
import io
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

BASE_URL = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
INTERVALS = {"15m": "15min", "1h": "1h", "4h": "4h", "1d": "1D"}
COLUMNS = ["open", "high", "low", "close", "volume"]


def _get(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def parse_klines(raw_csv):
    """Convierte el CSV de Binance en un DataFrame indexado por fecha UTC."""
    frame = pd.read_csv(io.BytesIO(raw_csv), header=None, usecols=range(6),
                        names=["time", *COLUMNS])
    # Algunos ficheros traen cabecera: se descarta cualquier fila no numérica.
    frame = frame[pd.to_numeric(frame["time"], errors="coerce").notna()].astype(float)
    time = frame.pop("time").astype("int64")
    # Desde 2025 Binance publica microsegundos; antes, milisegundos.
    time = time.where(time < 10**14, time // 1000)
    frame.index = pd.DatetimeIndex(pd.to_datetime(time, unit="ms", utc=True), name="time")
    return frame


def download_month(symbol, interval, month, cache_dir):
    """Devuelve las velas de un mes ("2024-03"), o None si no está publicado."""
    name = f"{symbol}-{interval}-{month}.zip"
    path = Path(cache_dir) / name
    if not path.exists():
        url = f"{BASE_URL}/data/spot/monthly/klines/{symbol}/{interval}/{name}"
        try:
            content = _get(url)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            raise
        expected = _get(url + ".CHECKSUM").split()[0].decode()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f"Checksum incorrecto en {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    with zipfile.ZipFile(path) as archive:
        return parse_klines(archive.read(archive.namelist()[0]))


def load(symbol, interval, start, end, cache_dir="data"):
    """Velas entre los meses `start` y `end` (formato AAAA-MM, ambos incluidos)."""
    if interval not in INTERVALS:
        raise ValueError(f"Temporalidad no soportada: {interval}")
    months = [str(m) for m in pd.period_range(start, end, freq="M")]
    if not months:
        raise ValueError("El mes final es anterior al inicial")
    frames = {m: download_month(symbol, interval, m, cache_dir) for m in months}
    missing = [m for m, f in frames.items() if f is None]
    if missing:
        raise ValueError(f"No hay datos publicados de {symbol} para: {', '.join(missing)}")
    return pd.concat(frames.values()).sort_index()


def load_csv(path):
    """Carga un CSV propio con columnas time, open, high, low, close, volume."""
    frame = pd.read_csv(path)
    frame["time"] = pd.to_datetime(frame["time"], utc=True)
    return frame.set_index("time")[COLUMNS].astype(float).sort_index()


def quality_report(frame, interval):
    """Cuenta duplicados, velas que faltan y precios imposibles."""
    unique = frame[~frame.index.duplicated()]
    expected = pd.date_range(unique.index[0], unique.index[-1], freq=INTERVALS[interval])
    bad = (
        (unique[["open", "high", "low", "close"]] <= 0).any(axis=1)
        | (unique["high"] < unique[["open", "close", "low"]].max(axis=1))
        | (unique["low"] > unique[["open", "close", "high"]].min(axis=1))
    )
    return {
        "velas": len(unique),
        "duplicadas": len(frame) - len(unique),
        "faltantes": len(expected.difference(unique.index)),
        "incoherentes": int(bad.sum()),
    }
