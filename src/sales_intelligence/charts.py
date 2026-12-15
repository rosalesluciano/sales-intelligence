"""Gráficos del dashboard (Plotly). Cada uno responde una pregunta del negocio.

Reciben datos ya limpios, con `revenue` y `profit`, y normalmente solo pedidos completados.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from sales_intelligence.metrics import (
    monthly_evolution,
    order_value_distribution,
    revenue_by_category,
    top_products_by_quantity,
)


def _layout(fig: go.Figure, title: str, x: str | None = None, y: str | None = None) -> go.Figure:
    fig.update_layout(title=title, xaxis_title=x, yaxis_title=y, template="plotly_white")
    return fig


def top_products_chart(df: pd.DataFrame, n: int = 10) -> go.Figure:
    """Barras: ¿Qué productos venden más?"""
    table = top_products_by_quantity(df, n)
    fig = go.Figure(go.Bar(x=table["product_name"], y=table["quantity"], name="Unidades"))
    return _layout(fig, "¿Qué productos venden más?", "Producto", "Unidades vendidas")


def monthly_revenue_chart(df: pd.DataFrame) -> go.Figure:
    """Líneas: ¿Cómo evolucionan las ventas?"""
    table = monthly_evolution(df)
    fig = go.Figure(go.Scatter(x=table["month"], y=table["revenue"], mode="lines+markers", name="Ingresos"))
    return _layout(fig, "¿Cómo evolucionan las ventas?", "Mes", "Ingresos ($)")


def category_share_chart(df: pd.DataFrame) -> go.Figure:
    """Circular: ¿Cómo se distribuyen las categorías?"""
    table = revenue_by_category(df)
    fig = go.Figure(go.Pie(labels=table["category"], values=table["revenue"], hole=0.35))
    return _layout(fig, "¿Cómo se distribuyen las categorías?")


def price_quantity_chart(df: pd.DataFrame) -> go.Figure:
    """Dispersión: ¿Existe relación entre precio y cantidad? Un punto por producto."""
    table = df.groupby("product_name", as_index=False).agg(
        unit_price=("unit_price", "mean"), quantity=("quantity", "sum")
    )
    fig = go.Figure(
        go.Scatter(
            x=table["unit_price"], y=table["quantity"], mode="markers", text=table["product_name"], name="Productos"
        )
    )
    return _layout(fig, "¿Existe relación entre precio y cantidad?", "Precio unitario promedio ($)", "Unidades vendidas")


def order_value_histogram(df: pd.DataFrame) -> go.Figure:
    """Histograma: ¿Cómo se distribuyen los valores de venta? (importe por pedido)."""
    values = order_value_distribution(df)
    fig = go.Figure(go.Histogram(x=values, nbinsx=30, name="Pedidos"))
    return _layout(fig, "¿Cómo se distribuyen los valores de venta?", "Importe del pedido ($)", "Cantidad de pedidos")
