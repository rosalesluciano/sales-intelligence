"""Indicadores comerciales.

Todas las funciones reciben un DataFrame que ya pasó por `add_derived_columns`.
No filtran nada por su cuenta: si hay que excluir pedidos cancelados, eso se hace antes.
"""

from __future__ import annotations

import pandas as pd


def add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Devuelve una copia de df con `revenue` y `profit` por línea.

    revenue = quantity * unit_price
    profit  = revenue - quantity * unit_cost   (NaN si falta el costo: ganancia desconocida)
    """
    out = df.copy()
    out["revenue"] = out["quantity"] * out["unit_price"]
    out["profit"] = out["revenue"] - out["quantity"] * out["unit_cost"]
    return out


def total_revenue(df: pd.DataFrame) -> float:
    return float(df["revenue"].sum())


def total_profit(df: pd.DataFrame) -> float:
    """Suma de profit. `.sum()` ignora los NaN: solo cuentan las líneas con costo conocido."""
    return float(df["profit"].sum())


def count_orders(df: pd.DataFrame) -> int:
    """Pedidos únicos: un pedido con varias líneas cuenta una sola vez."""
    return int(df["order_id"].nunique())


def average_ticket(df: pd.DataFrame) -> float:
    """Ingresos totales / pedidos únicos. Sin pedidos devuelve 0.0."""
    orders = count_orders(df)
    return total_revenue(df) / orders if orders else 0.0
