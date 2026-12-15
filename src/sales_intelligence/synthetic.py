"""Generador de un dataset de ventas sintético con errores puestos a propósito.

Sirve para practicar la limpieza sabiendo de antemano qué problemas tiene el archivo.
Cada tipo de error se inyecta en filas distintas, así el informe dice exactamente cuántos hay.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

EXPECTED_COLUMNS = [
    "order_id",
    "order_date",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "unit_cost",
    "status",
]

# (product_id, nombre, categoría, precio, costo). Precios en pesos.
# Algunos productos venden mucho pero dejan poco margen (cables, fundas, yerba).
CATALOG = [
    ("P001", "Auriculares", "Tecnología", 25000, 14000),
    ("P002", "Mouse inalámbrico", "Tecnología", 12000, 7000),
    ("P003", "Teclado mecánico", "Tecnología", 48000, 30000),
    ("P004", "Cable USB-C", "Tecnología", 4000, 3600),
    ("P005", "Funda de celular", "Tecnología", 6000, 5300),
    ("P006", "Zapatillas running", "Indumentaria", 90000, 52000),
    ("P007", "Remera algodón", "Indumentaria", 15000, 6000),
    ("P008", "Campera rompeviento", "Indumentaria", 70000, 38000),
    ("P009", "Medias pack x3", "Indumentaria", 5000, 4400),
    ("P010", "Sartén antiadherente", "Hogar", 32000, 18000),
    ("P011", "Juego de sábanas", "Hogar", 45000, 24000),
    ("P012", "Lámpara de escritorio", "Hogar", 28000, 15000),
    ("P013", "Yerba mate 1kg", "Almacén", 5500, 5000),
    ("P014", "Café en grano 500g", "Almacén", 14000, 8500),
    ("P015", "Aceite de oliva 1L", "Almacén", 18000, 12500),
    ("P016", "Pelota de fútbol", "Deportes", 35000, 19000),
    ("P017", "Botella térmica", "Deportes", 22000, 11000),
    ("P018", "Mat de yoga", "Deportes", 26000, 13000),
]

# Proporción de filas afectadas por cada tipo de error (mínimo 1 fila de cada uno).
ERROR_RATES = {
    "bad_dates": 0.015,
    "negative_price": 0.008,
    "missing_quantity": 0.01,
    "missing_category": 0.012,
    "missing_unit_cost": 0.008,
}
DUPLICATE_RATE = 0.01
CANCELLED_ORDER_RATE = 0.04

BAD_DATE_STYLES = ("dmy_slash", "ymd_slash", "impossible", "empty")


def _base_rows(n_orders: int, rng: np.random.Generator) -> pd.DataFrame:
    """Pedidos limpios: cada pedido tiene de 1 a 4 productos distintos."""
    start = pd.Timestamp("2025-01-01")
    # Más ventas hacia fin de año (estacionalidad simple).
    day_weights = np.linspace(1.0, 1.8, 365)
    day_weights /= day_weights.sum()

    popularity = rng.dirichlet(np.ones(len(CATALOG)) * 0.8)

    rows = []
    for i in range(1, n_orders + 1):
        order_id = f"ORD{i:05d}"
        date = start + pd.Timedelta(days=int(rng.choice(365, p=day_weights)))
        n_lines = int(rng.choice([1, 2, 3, 4], p=[0.5, 0.3, 0.15, 0.05]))
        products = rng.choice(len(CATALOG), size=n_lines, replace=False, p=popularity)
        for idx in products:
            pid, name, category, price, cost = CATALOG[idx]
            rows.append(
                {
                    "order_id": order_id,
                    "order_date": date.strftime("%Y-%m-%d"),
                    "product_id": pid,
                    "product_name": name,
                    "category": category,
                    "quantity": int(rng.choice([1, 1, 1, 2, 2, 3, 5])),
                    "unit_price": float(price),
                    "unit_cost": float(cost),
                    "status": "completed",
                }
            )
    df = pd.DataFrame(rows, columns=EXPECTED_COLUMNS)
    df["quantity"] = df["quantity"].astype("Int64")
    df["unit_cost"] = df["unit_cost"].astype("float64")
    return df


def _break_date(date_text: str, style: str) -> str | None:
    year, month, day = date_text.split("-")
    if style == "dmy_slash":
        return f"{day}/{month}/{year}"
    if style == "ymd_slash":
        return f"{year}/{month}/{day}"
    if style == "impossible":
        return f"{year}-02-30"
    return None  # vacía


def generate_sales(n_orders: int = 3000, seed: int = 42) -> tuple[pd.DataFrame, dict[str, int]]:
    """Devuelve (dataframe con errores, informe con la cantidad de cada error)."""
    rng = np.random.default_rng(seed)
    df = _base_rows(n_orders, rng)
    n = len(df)

    # Pedidos cancelados: son ventas válidas, no errores. Se marcan pedidos enteros.
    order_ids = df["order_id"].unique()
    n_cancelled = max(1, int(len(order_ids) * CANCELLED_ORDER_RATE))
    cancelled = rng.choice(order_ids, size=n_cancelled, replace=False)
    df.loc[df["order_id"].isin(cancelled), "status"] = "cancelled"

    # Cada tipo de error va a filas distintas para que los conteos sean exactos.
    counts = {kind: max(1, int(n * rate)) for kind, rate in ERROR_RATES.items()}
    shuffled = rng.permutation(n)
    picked: dict[str, np.ndarray] = {}
    offset = 0
    for kind, count in counts.items():
        picked[kind] = shuffled[offset : offset + count]
        offset += count

    styles = rng.choice(BAD_DATE_STYLES, size=counts["bad_dates"])
    for row, style in zip(picked["bad_dates"], styles):
        df.at[row, "order_date"] = _break_date(df.at[row, "order_date"], style)
    df.loc[picked["negative_price"], "unit_price"] *= -1
    df.loc[picked["missing_quantity"], "quantity"] = pd.NA
    df.loc[picked["missing_category"], "category"] = None
    df.loc[picked["missing_unit_cost"], "unit_cost"] = np.nan

    # Duplicados exactos de filas sanas y completadas (así no alteran los otros conteos).
    used = shuffled[:offset]
    healthy = np.setdiff1d(np.flatnonzero(df["status"] == "completed"), used)
    n_dupes = max(1, int(n * DUPLICATE_RATE))
    dupes = df.loc[rng.choice(healthy, size=n_dupes, replace=False)]
    df = pd.concat([df, dupes]).sort_values("order_id", kind="stable").reset_index(drop=True)

    report = {
        "rows": len(df),
        "duplicate_rows": n_dupes,
        **counts,
        "cancelled_rows": int((df["status"] == "cancelled").sum()),
    }
    return df, report
