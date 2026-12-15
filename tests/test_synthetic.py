import pandas as pd

from sales_intelligence.synthetic import EXPECTED_COLUMNS, generate_sales


def test_generates_expected_columns_in_order():
    df, _ = generate_sales(n_orders=200, seed=1)
    assert list(df.columns) == EXPECTED_COLUMNS


def test_same_seed_gives_same_data():
    a, report_a = generate_sales(n_orders=200, seed=7)
    b, report_b = generate_sales(n_orders=200, seed=7)
    pd.testing.assert_frame_equal(a, b)
    assert report_a == report_b


def test_orders_can_have_several_lines():
    df, _ = generate_sales(n_orders=200, seed=1)
    lines_per_order = df.groupby("order_id").size()
    assert (lines_per_order > 1).any()


def test_report_counts_match_injected_errors():
    df, report = generate_sales(n_orders=500, seed=3)

    assert report["duplicate_rows"] == int(df.duplicated().sum())
    assert report["missing_quantity"] == int(df["quantity"].isna().sum())
    assert report["missing_category"] == int(df["category"].isna().sum())
    assert report["missing_unit_cost"] == int(df["unit_cost"].isna().sum())
    assert report["negative_price"] == int((df["unit_price"] < 0).sum())
    assert report["cancelled_rows"] == int((df["status"] == "cancelled").sum())

    parsed = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="coerce")
    assert report["bad_dates"] == int(parsed.isna().sum())


def test_every_error_type_is_present():
    _, report = generate_sales(n_orders=500, seed=3)
    for kind, count in report.items():
        if kind != "rows":
            assert count > 0, f"no se inyectó ningún error de tipo {kind}"


def test_report_counts_rows():
    df, report = generate_sales(n_orders=200, seed=1)
    assert report["rows"] == len(df)
