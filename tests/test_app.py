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
