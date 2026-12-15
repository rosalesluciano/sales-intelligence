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


# --- Análisis comercial -----------------------------------------------------


def completed_only(df: pd.DataFrame) -> pd.DataFrame:
    """Solo los pedidos completados: los cancelados no suman ingresos."""
    return df[df["status"] == "completed"].copy()


def _by_product(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("product_name", as_index=False)[["quantity", "revenue", "profit"]].sum()


def top_products_by_quantity(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Productos más vendidos por unidades."""
    return _by_product(df).sort_values("quantity", ascending=False).head(n).reset_index(drop=True)


def top_products_by_revenue(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Productos que más facturan."""
    return _by_product(df).sort_values("revenue", ascending=False).head(n).reset_index(drop=True)


def product_profitability(df: pd.DataFrame) -> pd.DataFrame:
    """Ganancia y margen por producto, de mayor a menor ganancia.

    margin = ganancia / ingresos, calculado SOLO con las líneas de costo conocido;
    si no, las líneas sin costo bajarían el margen artificialmente.
    """
    table = _by_product(df)
    known = df[df["profit"].notna()]
    known_revenue = known.groupby("product_name")["revenue"].sum()
    table["margin"] = table["profit"] / table["product_name"].map(known_revenue)
    return table.sort_values("profit", ascending=False).reset_index(drop=True)


def high_volume_low_margin(
    df: pd.DataFrame, volume_quantile: float = 0.75, margin_quantile: float = 0.25
) -> pd.DataFrame:
    """Productos que venden mucho (cuartil superior de unidades) pero dejan poco margen (cuartil inferior)."""
    table = product_profitability(df)
    if table.empty:
        return table
    many = table["quantity"] >= table["quantity"].quantile(volume_quantile)
    thin = table["margin"] <= table["margin"].quantile(margin_quantile)
    return table[many & thin].reset_index(drop=True)


def revenue_by_category(df: pd.DataFrame) -> pd.DataFrame:
    """Ingresos, ganancia, pedidos únicos y participación de cada categoría."""
    table = df.groupby("category", as_index=False).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique")
    )
    total = table["revenue"].sum()
    table["share"] = table["revenue"] / total if total else 0.0
    return table.sort_values("revenue", ascending=False).reset_index(drop=True)


def monthly_evolution(df: pd.DataFrame) -> pd.DataFrame:
    """Ingresos, ganancia y pedidos por mes. Los meses sin ventas aparecen con 0."""
    columns = ["month", "revenue", "profit", "orders"]
    if df.empty:
        return pd.DataFrame(columns=columns)
    month = df["order_date"].dt.to_period("M")
    table = df.groupby(month).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("order_id", "nunique")
    )
    all_months = pd.period_range(table.index.min(), table.index.max(), freq="M")
    table = table.reindex(all_months, fill_value=0)
    table.index = table.index.to_timestamp()
    return table.rename_axis("month").reset_index()[columns]


def order_value_distribution(df: pd.DataFrame) -> pd.Series:
    """Importe total de cada pedido (suma de sus líneas). Sirve para el histograma."""
    return df.groupby("order_id")["revenue"].sum().rename("order_value")
