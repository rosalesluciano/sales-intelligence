"""Exportación: CSV limpio, resumen estadístico, tabla de indicadores e informe de resultados."""

from __future__ import annotations

import pandas as pd

from sales_intelligence.metrics import (
    average_ticket,
    count_orders,
    high_volume_low_margin,
    revenue_by_category,
    top_products_by_revenue,
    total_profit,
    total_revenue,
)

CLEANING_LABELS = {
    "rows_in": "Filas recibidas",
    "duplicates_removed": "Duplicados eliminados",
    "dates_fixed": "Fechas corregidas de formato",
    "invalid_date": "Excluidas por fecha inválida o vacía",
    "invalid_price": "Excluidas por precio negativo o cero",
    "invalid_quantity": "Excluidas por cantidad vacía o no positiva",
    "category_filled": "Categorías vacías completadas",
    "unknown_cost": "Líneas con costo desconocido",
    "rows_out": "Filas analizadas",
}

SUMMARY_COLUMNS = ["quantity", "unit_price", "unit_cost", "revenue", "profit"]


def money(value: float) -> str:
    """Formato argentino: $1.234.567"""
    return "$" + f"{value:,.0f}".replace(",", ".")


def percent(value: float) -> str:
    """Formato argentino: 46,4 %"""
    return f"{value * 100:.1f} %".replace(".", ",")


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """CSV en UTF-8 con BOM, para que Excel muestre bien los acentos."""
    return df.to_csv(index=False).encode("utf-8-sig")


def kpi_table(df: pd.DataFrame) -> pd.DataFrame:
    revenue = total_revenue(df)
    profit = total_profit(df)
    rows = [
        ("Ingresos totales", revenue),
        ("Ganancia bruta estimada", profit),
        ("Pedidos únicos", count_orders(df)),
        ("Ticket promedio", average_ticket(df)),
        ("Unidades vendidas", int(df["quantity"].sum())),
        ("Líneas de venta", len(df)),
    ]
    return pd.DataFrame(rows, columns=["Indicador", "Valor"])


def statistical_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Media, mediana, desvío, mínimo, cuartiles y máximo de las columnas numéricas."""
    numeric = df[[c for c in SUMMARY_COLUMNS if c in df.columns]]
    summary = numeric.describe().drop(index="count")
    summary.loc["median"] = numeric.median()
    labels = {
        "mean": "Media",
        "median": "Mediana",
        "std": "Desvío estándar",
        "min": "Mínimo",
        "25%": "Percentil 25",
        "50%": "Percentil 50",
        "75%": "Percentil 75",
        "max": "Máximo",
    }
    return summary.rename(index=labels).loc[list(labels.values())]


def results_report(df: pd.DataFrame, cleaning_report: dict[str, int]) -> str:
    """Informe en Markdown para descargar o leer sin abrir Python."""
    lines = ["# Informe de ventas", ""]
    if df.empty:
        lines.append("No hay ventas para los filtros seleccionados.")
        return "\n".join(lines) + "\n"

    start, end = df["order_date"].min(), df["order_date"].max()
    lines += [
        f"Período analizado: {start:%d/%m/%Y} al {end:%d/%m/%Y}.",
        "",
        "## Indicadores",
        "",
        f"- Ingresos totales: {money(total_revenue(df))}",
        f"- Ganancia bruta estimada: {money(total_profit(df))}",
        f"- Pedidos únicos: {count_orders(df)}",
        f"- Ticket promedio: {money(average_ticket(df))}",
        "",
        "## Productos que más facturan",
        "",
    ]
    for _, row in top_products_by_revenue(df, 5).iterrows():
        lines.append(f"- {row['product_name']}: {money(row['revenue'])} ({int(row['quantity'])} unidades)")

    lines += ["", "## Categorías", ""]
    for _, row in revenue_by_category(df).iterrows():
        lines.append(f"- {row['category']}: {money(row['revenue'])} ({row['share']:.1%} de los ingresos)")

    flagged = high_volume_low_margin(df)
    lines += ["", "## Mucho volumen, poco margen", ""]
    if flagged.empty:
        lines.append("Ningún producto combina volumen alto con margen bajo.")
    for _, row in flagged.iterrows():
        lines.append(f"- {row['product_name']}: {int(row['quantity'])} unidades, margen {row['margin']:.1%}")

    if cleaning_report:
        lines += ["", "## Calidad de los datos", ""]
        for key, label in CLEANING_LABELS.items():
            if key in cleaning_report:
                lines.append(f"- {label}: {cleaning_report[key]}")

    lines += ["", "La ganancia es estimada: no incluye las líneas con costo desconocido."]
    return "\n".join(lines) + "\n"
