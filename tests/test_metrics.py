import math
import pytest

import pandas as pd

from sales_intelligence.metrics import (
    add_derived_columns,
    average_ticket,
    count_orders,
    total_profit,
    total_revenue,
)


def sales(rows):
    columns = ["order_id", "quantity", "unit_price", "unit_cost"]
    return add_derived_columns(pd.DataFrame(rows, columns=columns))


def test_three_sales_of_10k_20k_30k_add_up_to_60k():
    df = sales([("ORD1", 1, 10000, 5000), ("ORD2", 1, 20000, 5000), ("ORD3", 1, 30000, 5000)])
    assert total_revenue(df) == 60000


def test_revenue_is_quantity_times_unit_price():
    df = sales([("ORD1", 2, 25000, 14000)])
    assert df.loc[0, "revenue"] == 50000


def test_profit_is_revenue_minus_quantity_times_unit_cost():
    df = sales([("ORD1", 2, 25000, 14000)])
    assert df.loc[0, "profit"] == 22000


def test_profit_is_unknown_when_cost_is_missing():
    df = sales([("ORD1", 2, 25000, None)])
    assert math.isnan(df.loc[0, "profit"])


def test_total_profit_only_counts_rows_with_known_cost():
    df = sales([("ORD1", 2, 25000, 14000), ("ORD2", 1, 10000, None)])
    assert total_profit(df) == 22000


def test_add_derived_columns_does_not_modify_the_original():
    original = pd.DataFrame([("ORD1", 2, 25000, 14000)], columns=["order_id", "quantity", "unit_price", "unit_cost"])
    add_derived_columns(original)
    assert "revenue" not in original.columns


def test_orders_are_counted_by_unique_order_id_not_by_line():
    df = sales([("ORD1", 1, 10000, 0), ("ORD1", 1, 20000, 0), ("ORD2", 1, 30000, 0)])
    assert count_orders(df) == 2


def test_average_ticket_divides_revenue_by_unique_orders():
    df = sales([("ORD1", 1, 10000, 0), ("ORD1", 1, 20000, 0), ("ORD2", 1, 30000, 0)])
    assert average_ticket(df) == 30000


def test_average_ticket_of_no_sales_is_zero():
    df = sales([])
    assert average_ticket(df) == 0.0


# --- Parte 2: análisis comercial (S6) ---------------------------------------

from sales_intelligence.metrics import (  # noqa: E402
    completed_only,
    high_volume_low_margin,
    monthly_evolution,
    order_value_distribution,
    product_profitability,
    revenue_by_category,
    top_products_by_quantity,
    top_products_by_revenue,
)


def detailed(rows):
    columns = ["order_id", "order_date", "product_name", "category", "quantity", "unit_price", "unit_cost", "status"]
    df = pd.DataFrame(rows, columns=columns)
    df["order_date"] = pd.to_datetime(df["order_date"])
    return add_derived_columns(df)


SAMPLE = [
    ("O1", "2026-01-10", "Cable", "Tecno", 10, 1000, 900, "completed"),
    ("O1", "2026-01-10", "Auriculares", "Tecno", 1, 20000, 10000, "completed"),
    ("O2", "2026-03-05", "Remera", "Ropa", 2, 5000, 2000, "completed"),
    ("O3", "2026-03-20", "Cable", "Tecno", 5, 1000, 900, "cancelled"),
]


def test_completed_only_drops_cancelled_rows():
    df = completed_only(detailed(SAMPLE))
    assert list(df["order_id"]) == ["O1", "O1", "O2"]


def test_top_products_by_quantity_and_by_revenue():
    df = completed_only(detailed(SAMPLE))
    by_qty = top_products_by_quantity(df)
    by_rev = top_products_by_revenue(df)
    assert list(by_qty["product_name"]) == ["Cable", "Remera", "Auriculares"]
    assert list(by_rev["product_name"]) == ["Auriculares", "Cable", "Remera"]
    assert list(by_rev.columns) == ["product_name", "quantity", "revenue", "profit"]
    assert len(top_products_by_quantity(df, n=1)) == 1


def test_product_profitability_margin():
    table = product_profitability(completed_only(detailed(SAMPLE))).set_index("product_name")
    assert table.loc["Cable", "profit"] == 1000
    assert table.loc["Cable", "margin"] == pytest.approx(0.1)
    assert table.loc["Auriculares", "margin"] == pytest.approx(0.5)


def test_margin_ignores_rows_with_unknown_cost():
    rows = [
        ("O1", "2026-01-10", "Cable", "Tecno", 1, 1000, 900, "completed"),
        ("O2", "2026-01-11", "Cable", "Tecno", 1, 1000, None, "completed"),
    ]
    table = product_profitability(detailed(rows)).set_index("product_name")
    assert table.loc["Cable", "revenue"] == 2000
    assert table.loc["Cable", "margin"] == pytest.approx(0.1)


def test_high_volume_low_margin_finds_the_cable():
    flagged = high_volume_low_margin(completed_only(detailed(SAMPLE)))
    assert list(flagged["product_name"]) == ["Cable"]


def test_revenue_by_category_shares_add_up_to_one():
    table = revenue_by_category(completed_only(detailed(SAMPLE))).set_index("category")
    assert table.loc["Tecno", "revenue"] == 30000
    assert table.loc["Tecno", "orders"] == 1
    assert table.loc["Ropa", "share"] == pytest.approx(0.25)
    assert table["share"].sum() == pytest.approx(1.0)


def test_monthly_evolution_fills_months_without_sales():
    table = monthly_evolution(completed_only(detailed(SAMPLE)))
    assert list(table["month"]) == [pd.Timestamp("2026-01-01"), pd.Timestamp("2026-02-01"), pd.Timestamp("2026-03-01")]
    assert list(table["revenue"]) == [30000, 0, 10000]
    assert list(table["orders"]) == [1, 0, 1]


def test_order_value_distribution_sums_lines_of_each_order():
    values = order_value_distribution(completed_only(detailed(SAMPLE)))
    assert sorted(values) == [10000, 30000]


def test_part2_functions_accept_empty_data():
    empty = completed_only(detailed([]))
    for table in (
        top_products_by_quantity(empty),
        product_profitability(empty),
        high_volume_low_margin(empty),
        revenue_by_category(empty),
        monthly_evolution(empty),
    ):
        assert table.empty
    assert order_value_distribution(empty).empty
