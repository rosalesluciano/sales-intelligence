"""Limpieza del CSV de ventas.

Principio: no borrar en silencio. Cada regla distingue entre
- errores que impiden analizar la fila  -> se excluye y queda en `excluded` con su motivo;
- datos faltantes que no la invalidan   -> se conserva y se informa;
- valores válidos que parecen raros      -> se conservan (p. ej. pedidos cancelados).

Reglas, en orden:
1. Duplicados exactos (todas las columnas iguales): se elimina la copia.
   Dos líneas del mismo pedido con productos distintos NO son duplicados.
2. Fechas: se acepta AAAA-MM-DD; DD/MM/AAAA (formato argentino) y AAAA/MM/DD se convierten.
   Fechas imposibles (30 de febrero) o vacías: se excluye la fila.
3. Precio <= 0: se excluye (no se puede saber si es un error de signo o una devolución).
4. Cantidad vacía o <= 0: se excluye (no hay forma de calcular el ingreso).
5. Categoría vacía: se conserva como "Sin categoría".
6. Costo vacío: se conserva; la ganancia de esa línea queda desconocida.
7. Estado: si falta la columna o el valor, se asume "completed".
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

UNKNOWN_CATEGORY = "Sin categoría"
DATE_FORMATS_FIXABLE = ("%d/%m/%Y", "%Y/%m/%d")

REASON_DATE = "fecha inválida o vacía"
REASON_PRICE = "precio negativo o cero"
REASON_QUANTITY = "cantidad vacía o no positiva"


@dataclass
class CleaningResult:
    df: pd.DataFrame
    """Filas listas para analizar."""
    excluded: pd.DataFrame
    """Filas excluidas, con la columna `reason`."""
    report: dict[str, int]
    """Cuántas filas tocó cada regla."""


def _parse_dates(raw: pd.Series) -> tuple[pd.Series, int]:
    text = raw.astype("string").str.strip()
    parsed = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    standard = parsed.notna()
    for fmt in DATE_FORMATS_FIXABLE:
        parsed = parsed.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    fixed = int((~standard & parsed.notna()).sum())
    return parsed, fixed


def clean_sales(df: pd.DataFrame) -> CleaningResult:
    rows_in = len(df)

    # 1. Duplicados exactos
    deduped = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = rows_in - len(deduped)
    data = deduped.copy()

    # Tipos
    data["order_date"], dates_fixed = _parse_dates(data["order_date"])
    data["quantity"] = pd.to_numeric(data["quantity"], errors="coerce")
    data["unit_price"] = pd.to_numeric(data["unit_price"], errors="coerce")
    data["unit_cost"] = pd.to_numeric(data["unit_cost"], errors="coerce")

    # 2-4. Errores que excluyen la fila (se registra el primer motivo encontrado)
    bad_date = data["order_date"].isna()
    bad_price = ~(data["unit_price"] > 0)
    bad_quantity = ~(data["quantity"] > 0)
    reason = pd.Series(
        np.select([bad_date, bad_price, bad_quantity], [REASON_DATE, REASON_PRICE, REASON_QUANTITY], default=""),
        index=data.index,
    )
    is_excluded = reason != ""
    excluded = deduped[is_excluded].assign(reason=reason[is_excluded])
    data = data[~is_excluded].copy()

    # 5. Categoría vacía
    missing_category = data["category"].isna() | (data["category"].astype("string").str.strip() == "")
    data.loc[missing_category, "category"] = UNKNOWN_CATEGORY

    # 6. Costo vacío (se conserva)
    unknown_cost = int(data["unit_cost"].isna().sum())

    # 7. Estado
    if "status" not in data.columns:
        data["status"] = "completed"
    data["status"] = data["status"].fillna("completed")

    data["quantity"] = data["quantity"].astype("int64")
    data = data.reset_index(drop=True)

    report = {
        "rows_in": rows_in,
        "duplicates_removed": duplicates_removed,
        "dates_fixed": dates_fixed,
        "invalid_date": int((reason == REASON_DATE).sum()),
        "invalid_price": int((reason == REASON_PRICE).sum()),
        "invalid_quantity": int((reason == REASON_QUANTITY).sum()),
        "category_filled": int(missing_category.sum()),
        "unknown_cost": unknown_cost,
        "rows_out": len(data),
    }
    return CleaningResult(df=data, excluded=excluded.reset_index(drop=True), report=report)
