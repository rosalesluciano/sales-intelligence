import pandas as pd

from sales_intelligence.filters import filter_sales
from sales_intelligence.metrics import add_derived_columns, total_revenue


def sample():
    df = pd.DataFrame(
        [
            ("O1", "2026-01-10", "Cable", "Tecno", 10, 1000.0, 900.0),
            ("O1", "2026-01-10", "Auriculares", "Tecno", 1, 20000.0, 10000.0),
            ("O2", "2026-02-05", "Remera", "Ropa", 2, 5000.0, 2000.0),
            ("O3", "2026-03-20", "Sartén", "Hogar", 1, 30000.0, 18000.0),
        ],
        columns=["order_id", "order_date", "product_name", "category", "quantity", "unit_price", "unit_cost"],
    )
    df["order_date"] = pd.to_datetime(df["order_date"])
    return add_derived_columns(df)


def test_no_filters_returns_the_same_data():
    df = sample()
    pd.testing.assert_frame_equal(filter_sales(df), df)
    pd.testing.assert_frame_equal(filter_sales(df, categories=[], products=[]), df)


def test_filter_by_category():
    assert list(filter_sales(sample(), categories=["Tecno"])["product_name"]) == ["Cable", "Auriculares"]


def test_filter_by_product():
    assert list(filter_sales(sample(), products=["Remera", "Sartén"])["order_id"]) == ["O2", "O3"]


def test_date_range_is_inclusive():
    result = filter_sales(sample(), start="2026-01-10", end="2026-02-05")
    assert list(result["order_id"]) == ["O1", "O1", "O2"]


def test_end_date_includes_the_whole_day():
    df = sample()
    df.loc[3, "order_date"] = pd.Timestamp("2026-03-20 18:30")
    assert len(filter_sales(df, end="2026-03-20")) == 4


def test_filters_combine():
    result = filter_sales(sample(), categories=["Tecno", "Ropa"], start="2026-02-01")
    assert list(result["product_name"]) == ["Remera"]


def test_per_category_filters_add_up_to_the_total():
    df = sample()
    parts = sum(total_revenue(filter_sales(df, categories=[c])) for c in df["category"].unique())
    assert parts == total_revenue(df)


def test_input_is_not_modified():
    df = sample()
    snapshot = df.copy()
    filter_sales(df, categories=["Tecno"], start="2026-01-01")
    pd.testing.assert_frame_equal(df, snapshot)
