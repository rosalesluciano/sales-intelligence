import pandas as pd
import plotly.graph_objects as go
import pytest

from sales_intelligence import charts
from sales_intelligence.metrics import add_derived_columns


def sample():
    df = pd.DataFrame(
        [
            ("O1", "2026-01-10", "Cable", "Tecno", 10, 1000.0, 900.0, "completed"),
            ("O1", "2026-01-10", "Auriculares", "Tecno", 1, 20000.0, 10000.0, "completed"),
            ("O2", "2026-03-05", "Remera", "Ropa", 2, 5000.0, 2000.0, "completed"),
        ],
        columns=["order_id", "order_date", "product_name", "category", "quantity", "unit_price", "unit_cost", "status"],
    )
    df["order_date"] = pd.to_datetime(df["order_date"])
    return add_derived_columns(df)


CASES = [
    (charts.top_products_chart, "bar", "¿Qué productos venden más?", 3),
    (charts.monthly_revenue_chart, "scatter", "¿Cómo evolucionan las ventas?", 3),
    (charts.category_share_chart, "pie", "¿Cómo se distribuyen las categorías?", 2),
    (charts.price_quantity_chart, "scatter", "¿Existe relación entre precio y cantidad?", 3),
    (charts.order_value_histogram, "histogram", "¿Cómo se distribuyen los valores de venta?", 2),
]


@pytest.mark.parametrize("builder, trace_type, title, points", CASES)
def test_chart_type_title_and_data(builder, trace_type, title, points):
    fig = builder(sample())
    assert isinstance(fig, go.Figure)
    assert fig.data[0].type == trace_type
    assert fig.layout.title.text == title
    trace = fig.data[0]
    values = trace.values if trace_type == "pie" else (trace.x if trace.x is not None else trace.y)
    assert len(values) == points


@pytest.mark.parametrize("builder, trace_type, title, points", CASES)
def test_chart_with_empty_data_does_not_fail(builder, trace_type, title, points):
    fig = builder(sample().iloc[0:0])
    assert isinstance(fig, go.Figure)
    assert fig.layout.title.text == title
