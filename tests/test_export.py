import io

import pandas as pd

from sales_intelligence.export import kpi_table, results_report, statistical_summary, to_csv_bytes
from sales_intelligence.metrics import add_derived_columns


def sample():
    df = pd.DataFrame(
        [
            ("O1", "2026-01-10", "Cable", "Tecno", 1, 10000.0, 5000.0, "completed"),
            ("O1", "2026-01-10", "Mouse", "Tecno", 1, 20000.0, 5000.0, "completed"),
            ("O2", "2026-02-05", "Remera", "Ropa", 1, 30000.0, 5000.0, "completed"),
        ],
        columns=["order_id", "order_date", "product_name", "category", "quantity", "unit_price", "unit_cost", "status"],
    )
    df["order_date"] = pd.to_datetime(df["order_date"])
    return add_derived_columns(df)


def test_csv_export_round_trips_and_opens_in_excel():
    data = to_csv_bytes(sample())
    assert data.startswith(b"\xef\xbb\xbf")  # BOM: Excel reconoce los acentos
    back = pd.read_csv(io.BytesIO(data), encoding="utf-8-sig")
    assert len(back) == 3
    assert back["revenue"].sum() == 60000


def test_kpi_table_has_the_expected_values():
    table = kpi_table(sample()).set_index("Indicador")["Valor"]
    assert table["Ingresos totales"] == 60000
    assert table["Ganancia bruta estimada"] == 45000
    assert table["Pedidos únicos"] == 2
    assert table["Ticket promedio"] == 30000


def test_statistical_summary_includes_mean_and_median():
    summary = statistical_summary(sample())
    assert summary.loc["Media", "revenue"] == 20000
    assert summary.loc["Mediana", "revenue"] == 20000
    assert {"quantity", "unit_price", "revenue", "profit"} <= set(summary.columns)


def test_results_report_mentions_kpis_cleaning_and_top_product():
    cleaning = {"rows_in": 4, "duplicates_removed": 1, "rows_out": 3}
    report = results_report(sample(), cleaning)
    assert report.startswith("# Informe de ventas")
    assert "$60.000" in report
    assert "Remera" in report
    assert "Duplicados eliminados: 1" in report


def test_results_report_with_no_sales():
    report = results_report(sample().iloc[0:0], {})
    assert "No hay ventas" in report
