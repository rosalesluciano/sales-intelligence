"""Prueba de humo de la app con el motor de pruebas de Streamlit."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


def test_app_runs_with_example_data_and_shows_kpis():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Ingresos totales" in labels
    assert "Ticket promedio" in labels


def test_app_without_data_asks_for_a_file():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    at.sidebar.checkbox[0].uncheck().run()
    assert not at.exception
    assert any("Subí un archivo CSV" in i.value for i in at.info)


def test_product_and_category_tables_use_spanish_headers_and_local_formats():
    at = AppTest.from_file(APP, default_timeout=60).run()
    tables = [df.value for df in at.dataframe]
    products = next(t for t in tables if "Producto" in getattr(t, "columns", []))
    assert list(products.columns) == ["Producto", "Unidades", "Ingresos", "Ganancia", "Margen"]
    categories = next(t for t in tables if "Categoría" in getattr(t, "columns", []))
    assert list(categories.columns) == ["Categoría", "Ingresos", "Ganancia", "Pedidos", "Participación"]


def test_display_formats_follow_argentine_style():
    from sales_intelligence.export import money, percent

    assert money(58548000) == "$58.548.000"
    assert percent(0.4643) == "46,4 %"
