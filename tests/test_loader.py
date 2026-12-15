import io

import pytest

from sales_intelligence.loader import (
    REQUIRED_COLUMNS,
    InvalidFileError,
    detect_column_types,
    load_csv,
)

HEADER = "order_id,order_date,product_id,product_name,category,quantity,unit_price,unit_cost"
VALID = (
    HEADER
    + "\nORD1,2026-01-15,P001,Auriculares,Tecnología,2,25000,14000"
    + "\nORD1,2026-01-15,P002,Mouse,Tecnología,1,12000,7000"
    + "\nORD2,2026-01-16,P001,Auriculares,Tecnología,1,25000,14000\n"
)


def as_file(text: str, encoding: str = "utf-8") -> io.BytesIO:
    return io.BytesIO(text.encode(encoding))


def test_loads_valid_csv_and_reports_rows_and_columns():
    result = load_csv(as_file(VALID))
    assert result.n_rows == 3
    assert result.columns == REQUIRED_COLUMNS
    assert len(result.preview(2)) == 2


def test_accepts_a_path(tmp_path):
    path = tmp_path / "ventas.csv"
    path.write_text(VALID, encoding="utf-8")
    assert load_csv(path).n_rows == 3


def test_detects_dates_numbers_and_text():
    types = detect_column_types(load_csv(as_file(VALID)).df)
    assert types["order_date"] == "fecha"
    assert types["quantity"] == "número"
    assert types["unit_price"] == "número"
    assert types["product_name"] == "texto"


def test_missing_required_columns_names_them():
    text = "order_id,order_date,product_id,product_name,quantity,unit_price\nORD1,2026-01-15,P1,X,1,10\n"
    with pytest.raises(InvalidFileError) as error:
        load_csv(as_file(text))
    assert str(error.value) == "Faltan columnas obligatorias: category, unit_cost."


def test_empty_file_is_rejected():
    with pytest.raises(InvalidFileError) as error:
        load_csv(as_file(""))
    assert str(error.value) == "El archivo está vacío."


def test_header_without_rows_is_rejected():
    with pytest.raises(InvalidFileError) as error:
        load_csv(as_file(HEADER + "\n"))
    assert str(error.value) == "El archivo no tiene registros: solo trae los nombres de las columnas."


def test_binary_file_is_rejected_with_clear_message():
    garbage = io.BytesIO(bytes(range(256)) * 4)
    with pytest.raises(InvalidFileError) as error:
        load_csv(garbage)
    assert str(error.value).startswith("No se pudo leer el archivo como CSV.")


def test_semicolon_separator_from_excel_is_supported():
    assert load_csv(as_file(VALID.replace(",", ";"))).n_rows == 3


def test_latin1_encoding_is_supported():
    assert load_csv(as_file(VALID, encoding="latin-1")).df.loc[0, "category"] == "Tecnología"


def test_column_names_are_normalized():
    messy = VALID.replace("order_id", " Order_ID ").replace("category", "CATEGORY")
    assert load_csv(as_file(messy)).columns == REQUIRED_COLUMNS


def test_status_column_is_optional_but_kept():
    with_status = VALID.replace("unit_cost\n", "unit_cost,status\n").replace("14000\n", "14000,completed\n").replace(
        "7000\n", "7000,cancelled\n"
    )
    result = load_csv(as_file(with_status))
    assert "status" in result.columns
