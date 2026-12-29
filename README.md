# Trading_Strategy_Analization

Herramienta para probar estrategias de trading con datos históricos, como paso previo a un bot automatizado.

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

En Windows, el segundo comando es `.venv\Scripts\activate`.

## Uso

```bash
python -m trading_lab --strategy sma_cross
```

```bash
python -m trading_lab --strategy rsi_reversion --symbol ETHUSDT --start 2022-01 --end 2025-12
```

Los parámetros de la estrategia se cambian con `--param`:

```bash
python -m trading_lab --strategy sma_cross --param fast=50 --param slow=200
```

`python -m trading_lab --help` muestra todas las opciones. La gráfica y la lista de operaciones se guardan en `reports/`; los datos descargados, en `data/`.

## Supuestos de la simulación

- La señal se calcula al cierre de una vela y se ejecuta en la apertura de la siguiente.
- Solo compras (sin ventas en corto ni apalancamiento) y con todo el capital en cada operación.
- Comisión del 0,1 % y deslizamiento del 0,05 % por cada compra y cada venta.
- Sin mínimos de orden, sin intereses por el dinero parado y sin impuestos.
- Si faltan velas, se opera en la siguiente disponible.

## Añadir una estrategia

En `trading_lab/strategies.py`, escribe una función que devuelva 1 (comprado) o 0 (fuera) para cada vela, usando solo datos de esa vela y anteriores, y regístrala en `STRATEGIES`. Las pruebas comprueban que ninguna estrategia registrada mire el futuro:

```bash
python -m pytest
```

## Siguientes pasos

1. Validación: separar periodo de ajuste y de prueba, y medir la sensibilidad a los parámetros.
2. Gestión de riesgo: tamaño de posición y stop-loss.
3. Paper trading en tiempo real.
4. Bot con dinero real, con límites de pérdida y botón de apagado.
