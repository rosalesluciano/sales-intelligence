import io

import pandas as pd

from sales_intelligence.cleaning import UNKNOWN_CATEGORY, clean_sales
from sales_intelligence.loader import load_csv
from sales_intelligence.synthetic import generate_sales

COLUMNS = ["order_id", "order_date", "product_id", "product_name", "category", "quantity", "unit_price", "unit_cost"]
GOOD = ("ORD1", "2026-01-15", "P1", "Auriculares", "Tecnología", 2, 25000.0, 14000.0)


def frame(*rows, status=None):
    df = pd.DataFrame(list(rows), columns=COLUMNS)
    if status is not None:
        df["status"] = status
    return df


def with_(**changes):
    row = dict(zip(COLUMNS, GOOD))
    row.update(changes)
    return tuple(row[c] for c in COLUMNS)


def test_clean_row_passes_untouched():
    result = clean_sales(frame(GOOD))
    assert len(result.df) == 1
    assert result.excluded.empty
    assert result.df.loc[0, "order_date"] == pd.Timestamp("2026-01-15")
    assert result.df.loc[0, "quantity"] == 2


def test_exact_duplicates_are_removed_and_counted():
    result = clean_sales(frame(GOOD, GOOD, with_(order_id="ORD2")))
    assert len(result.df) == 2
    assert result.report["duplicates_removed"] == 1


def test_same_order_with_different_products_is_not_a_duplicate():
    result = clean_sales(frame(GOOD, with_(product_id="P2", product_name="Mouse")))
    assert len(result.df) == 2
    assert result.report["duplicates_removed"] == 0


def test_dates_in_other_formats_are_fixed():
    result = clean_sales(frame(with_(order_date="15/01/2026"), with_(order_id="ORD2", order_date="2026/01/15")))
    assert list(result.df["order_date"]) == [pd.Timestamp("2026-01-15")] * 2
    assert result.report["dates_fixed"] == 2


def test_impossible_or_empty_dates_are_excluded_with_reason():
    result = clean_sales(frame(with_(order_date="2026-02-30"), with_(order_id="ORD2", order_date=None), GOOD))
    assert len(result.df) == 1
    assert result.report["invalid_date"] == 2
    assert set(result.excluded["reason"]) == {"fecha inválida o vacía"}


def test_negative_or_zero_price_is_excluded():
    result = clean_sales(frame(with_(unit_price=-25000.0), with_(order_id="ORD2", unit_price=0.0), GOOD))
    assert len(result.df) == 1
    assert result.report["invalid_price"] == 2
    assert set(result.excluded["reason"]) == {"precio negativo o cero"}


def test_missing_or_non_positive_quantity_is_excluded():
    result = clean_sales(frame(with_(quantity=None), with_(order_id="ORD2", quantity=0), GOOD))
    assert len(result.df) == 1
    assert result.report["invalid_quantity"] == 2
    assert set(result.excluded["reason"]) == {"cantidad vacía o no positiva"}


def test_missing_category_is_kept_as_unknown():
    result = clean_sales(frame(with_(category=None)))
    assert result.df.loc[0, "category"] == UNKNOWN_CATEGORY
    assert result.report["category_filled"] == 1


def test_missing_cost_is_kept_and_counted():
    result = clean_sales(frame(with_(unit_cost=None)))
    assert len(result.df) == 1
    assert pd.isna(result.df.loc[0, "unit_cost"])
    assert result.report["unknown_cost"] == 1


def test_cancelled_orders_are_kept_not_treated_as_errors():
    result = clean_sales(frame(GOOD, with_(order_id="ORD2"), status=["completed", "cancelled"]))
    assert len(result.df) == 2
    assert result.excluded.empty


def test_missing_status_column_or_value_means_completed():
    assert list(clean_sales(frame(GOOD)).df["status"]) == ["completed"]
    assert list(clean_sales(frame(GOOD, status=[None])).df["status"]) == ["completed"]


def test_input_is_not_modified():
    original = frame(with_(category=None), GOOD)
    snapshot = original.copy()
    clean_sales(original)
    pd.testing.assert_frame_equal(original, snapshot)


def test_every_row_is_accounted_for():
    result = clean_sales(frame(GOOD, GOOD, with_(order_id="ORD2", unit_price=-1.0), with_(order_id="ORD3")))
    r = result.report
    assert r["rows_in"] == 4
    assert r["rows_out"] == len(result.df) == 2
    assert r["rows_in"] == r["rows_out"] + len(result.excluded) + r["duplicates_removed"]


def test_cleaning_finds_exactly_the_errors_the_generator_injected():
    raw, injected = generate_sales(n_orders=800, seed=11)
    buffer = io.BytesIO(raw.to_csv(index=False).encode("utf-8"))
    report = clean_sales(load_csv(buffer).df).report

    assert report["duplicates_removed"] == injected["duplicate_rows"]
    assert report["invalid_price"] == injected["negative_price"]
    assert report["invalid_quantity"] == injected["missing_quantity"]
    assert report["category_filled"] == injected["missing_category"]
    assert report["unknown_cost"] == injected["missing_unit_cost"]
    assert report["dates_fixed"] + report["invalid_date"] == injected["bad_dates"]
