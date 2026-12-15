"""Sales Intelligence — dashboard de ventas.

Correr con: uv run streamlit run app/streamlit_app.py
La app solo muestra: toda la lógica vive en src/sales_intelligence.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import streamlit as st

from sales_intelligence import charts
from sales_intelligence.cleaning import clean_sales
from sales_intelligence.export import (
    CLEANING_LABELS,
    kpi_table,
    money,
    percent,
    results_report,
    statistical_summary,
    to_csv_bytes,
)
from sales_intelligence.filters import filter_sales
from sales_intelligence.loader import REQUIRED_COLUMNS, InvalidFileError, detect_column_types, load_csv
from sales_intelligence.metrics import (
    add_derived_columns,
    average_ticket,
    completed_only,
    count_orders,
    high_volume_low_margin,
    product_profitability,
    revenue_by_category,
    total_profit,
    total_revenue,
)

EXAMPLE_FILE = Path(__file__).resolve().parent.parent / "data" / "raw" / "ventas.csv"

st.set_page_config(page_title="Sales Intelligence", page_icon="📊", layout="wide")


@st.cache_data(show_spinner="Procesando el archivo…")
def process(raw: bytes):
    loaded = load_csv(io.BytesIO(raw))
    cleaned = clean_sales(loaded.df)
    return loaded.df, detect_column_types(loaded.df), cleaned.df, cleaned.excluded, cleaned.report


# Encabezados en español y formatos locales para las tablas de la app.
COLUMN_LABELS = {
    "product_name": "Producto",
    "category": "Categoría",
    "quantity": "Unidades",
    "revenue": "Ingresos",
    "profit": "Ganancia",
    "margin": "Margen",
    "orders": "Pedidos",
    "share": "Participación",
}
MONEY_COLUMNS = ["Ingresos", "Ganancia"]
PERCENT_COLUMNS = ["Margen", "Participación"]


def show_table(table: pd.DataFrame) -> None:
    """Muestra una tabla de análisis con nombres en español, $ con punto de miles y % con coma."""
    table = table.rename(columns=COLUMN_LABELS)
    formats = {c: money for c in MONEY_COLUMNS if c in table.columns}
    formats |= {c: percent for c in PERCENT_COLUMNS if c in table.columns}
    if "Unidades" in table.columns:
        formats["Unidades"] = lambda v: f"{v:,.0f}".replace(",", ".")
    if "Pedidos" in table.columns:
        formats["Pedidos"] = lambda v: f"{v:,.0f}".replace(",", ".")
    st.dataframe(table.style.format(formats, na_rep="—"), use_container_width=True, hide_index=True)


# --- Carga ------------------------------------------------------------------

st.title("📊 Sales Intelligence")
st.caption("Cargá un CSV de ventas para validarlo, limpiarlo y explorar sus indicadores.")

with st.sidebar:
    st.header("1. Datos")
    upload = st.file_uploader("Archivo CSV", type=["csv"])
    use_example = st.checkbox("Usar el dataset de ejemplo", value=upload is None, disabled=upload is not None)
    with st.expander("Columnas obligatorias"):
        st.write(", ".join(f"`{c}`" for c in REQUIRED_COLUMNS))
        st.caption("Opcional: `status` (completed / cancelled).")

if upload is not None:
    raw_bytes = upload.getvalue()
elif use_example and EXAMPLE_FILE.exists():
    raw_bytes = EXAMPLE_FILE.read_bytes()
else:
    st.info("Subí un archivo CSV o marcá «Usar el dataset de ejemplo» en la barra lateral.")
    st.stop()

try:
    raw_df, column_types, clean_df, excluded, cleaning_report = process(raw_bytes)
except InvalidFileError as error:
    st.error(f"No se pudo usar el archivo. {error}")
    st.stop()

sales = add_derived_columns(clean_df)

# --- Filtros ----------------------------------------------------------------

with st.sidebar:
    st.header("2. Filtros")
    include_cancelled = st.checkbox("Incluir pedidos cancelados", value=False)
    categories = st.multiselect("Categorías", sorted(sales["category"].unique()))
    product_options = sales if not categories else sales[sales["category"].isin(categories)]
    products = st.multiselect("Productos", sorted(product_options["product_name"].unique()))
    min_date, max_date = sales["order_date"].min().date(), sales["order_date"].max().date()
    period = st.date_input("Período", value=(min_date, max_date), min_value=min_date, max_value=max_date)

start, end = (period[0], period[1]) if isinstance(period, tuple) and len(period) == 2 else (min_date, max_date)
base = sales if include_cancelled else completed_only(sales)
view = filter_sales(base, categories=categories, products=products, start=start, end=end)

# --- Pestañas ---------------------------------------------------------------

tab_summary, tab_charts, tab_products, tab_quality, tab_export = st.tabs(
    ["Resumen", "Gráficos", "Productos y categorías", "Calidad de datos", "Exportar"]
)

with tab_summary:
    if view.empty:
        st.warning("No hay ventas para los filtros seleccionados.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Ingresos totales", money(total_revenue(view)))
        c2.metric("Ganancia bruta estimada", money(total_profit(view)))
        c3.metric("Pedidos", f"{count_orders(view):,}".replace(",", "."))
        c4.metric("Ticket promedio", money(average_ticket(view)))
        st.caption(
            "Los pedidos se cuentan por `order_id` único. La ganancia excluye las líneas con costo desconocido."
            + ("" if include_cancelled else " Los pedidos cancelados no se incluyen.")
        )
        st.plotly_chart(charts.monthly_revenue_chart(view), use_container_width=True)

with tab_charts:
    if view.empty:
        st.warning("No hay ventas para los filtros seleccionados.")
    else:
        left, right = st.columns(2)
        left.plotly_chart(charts.top_products_chart(view), use_container_width=True)
        right.plotly_chart(charts.category_share_chart(view), use_container_width=True)
        left.plotly_chart(charts.price_quantity_chart(view), use_container_width=True)
        right.plotly_chart(charts.order_value_histogram(view), use_container_width=True)

with tab_products:
    st.subheader("Rentabilidad por producto")
    show_table(product_profitability(view))
    st.subheader("Mucho volumen, poco margen")
    flagged = high_volume_low_margin(view)
    if flagged.empty:
        st.write("Ningún producto combina volumen alto (cuartil superior) con margen bajo (cuartil inferior).")
    else:
        show_table(flagged)
    st.subheader("Categorías")
    show_table(revenue_by_category(view))

with tab_quality:
    st.subheader("Archivo recibido")
    c1, c2 = st.columns(2)
    c1.metric("Registros", f"{len(raw_df):,}".replace(",", "."))
    c2.metric("Columnas", len(raw_df.columns))
    st.dataframe(
        pd.DataFrame({"Columna": list(column_types), "Tipo detectado": list(column_types.values())}),
        hide_index=True,
    )
    st.write("Primeras filas:")
    st.dataframe(raw_df.head(10), use_container_width=True, hide_index=True)

    st.subheader("Limpieza")
    st.dataframe(
        pd.DataFrame(
            [(label, cleaning_report[key]) for key, label in CLEANING_LABELS.items()],
            columns=["Regla", "Filas"],
        ),
        hide_index=True,
    )
    if not excluded.empty:
        with st.expander(f"Ver las {len(excluded)} filas excluidas y el motivo"):
            st.dataframe(excluded, use_container_width=True, hide_index=True)

with tab_export:
    st.write("Las descargas respetan los filtros seleccionados.")
    st.download_button("CSV limpio", to_csv_bytes(view), "ventas_limpias.csv", "text/csv")
    st.download_button(
        "Tabla de indicadores", to_csv_bytes(kpi_table(view)), "indicadores.csv", "text/csv"
    )
    if not view.empty:
        st.download_button(
            "Resumen estadístico",
            statistical_summary(view).to_csv().encode("utf-8-sig"),
            "resumen_estadistico.csv",
            "text/csv",
        )
    report = results_report(view, cleaning_report)
    st.download_button("Informe de resultados (Markdown)", report.encode("utf-8"), "informe.md", "text/markdown")
    with st.expander("Vista previa del informe"):
        st.markdown(report)
