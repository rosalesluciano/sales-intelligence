import math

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
