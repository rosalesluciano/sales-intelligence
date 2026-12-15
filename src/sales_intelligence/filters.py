"""Filtros del dashboard: categoría, producto y período."""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd


def filter_sales(
    df: pd.DataFrame,
    categories: Sequence[str] | None = None,
    products: Sequence[str] | None = None,
    start: str | pd.Timestamp | None = None,
    end: str | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Devuelve las filas que cumplen todos los filtros indicados.

    Un filtro vacío o None no filtra. Las fechas son inclusivas y `end` incluye el día completo.
    No modifica `df`.
    """
    mask = pd.Series(True, index=df.index)
    if categories:
        mask &= df["category"].isin(categories)
    if products:
        mask &= df["product_name"].isin(products)
    if start is not None:
        mask &= df["order_date"] >= pd.Timestamp(start).normalize()
    if end is not None:
        mask &= df["order_date"] < pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
    return df[mask].copy()
