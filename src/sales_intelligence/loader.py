"""Lectura y validación del CSV de ventas.

Este módulo solo lee y valida: no limpia ni corrige datos (eso es `cleaning.py`).
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pandas as pd

REQUIRED_COLUMNS = [
    "order_id",
    "order_date",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "unit_cost",
]
OPTIONAL_COLUMNS = ["status"]

# Si al menos esta proporción de valores se interpreta como fecha, la columna es de fechas.
DATE_THRESHOLD = 0.8


class InvalidFileError(ValueError):
    """El archivo no se puede usar. El mensaje está pensado para mostrarse al usuario."""


@dataclass
class LoadResult:
    df: pd.DataFrame

    @property
    def n_rows(self) -> int:
        return len(self.df)

    @property
    def columns(self) -> list[str]:
        return list(self.df.columns)

    def preview(self, n: int = 10) -> pd.DataFrame:
        return self.df.head(n)


def _read_bytes(source: str | Path | BinaryIO) -> bytes:
    if isinstance(source, (str, Path)):
        return Path(source).read_bytes()
    return source.read()


def _decode(raw: bytes) -> str:
    if b"\x00" in raw:
        raise InvalidFileError(
            "No se pudo leer el archivo como CSV. Parece un archivo binario (por ejemplo, un Excel .xlsx); "
            "exportalo como CSV e intentá de nuevo."
        )
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Excel en español suele guardar en Latin-1 / Windows-1252.
        return raw.decode("latin-1")


def _guess_separator(text: str) -> str:
    first_line = text.splitlines()[0]
    return ";" if first_line.count(";") > first_line.count(",") else ","


def load_csv(source: str | Path | BinaryIO) -> LoadResult:
    """Lee un CSV de ventas y comprueba que tenga lo mínimo para analizarlo.

    Acepta una ruta o un archivo abierto en modo binario (como el que entrega Streamlit).
    Lanza InvalidFileError con un mensaje claro si el archivo no sirve.
    """
    text = _decode(_read_bytes(source))
    if not text.strip():
        raise InvalidFileError("El archivo está vacío.")

    try:
        df = pd.read_csv(io.StringIO(text), sep=_guess_separator(text))
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise InvalidFileError(f"No se pudo leer el archivo como CSV. Detalle: {exc}") from exc

    df.columns = [str(c).strip().lower() for c in df.columns]

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise InvalidFileError(f"Faltan columnas obligatorias: {', '.join(missing)}.")

    if df.empty:
        raise InvalidFileError("El archivo no tiene registros: solo trae los nombres de las columnas.")

    known = REQUIRED_COLUMNS + [c for c in OPTIONAL_COLUMNS if c in df.columns]
    extra = [c for c in df.columns if c not in known]
    return LoadResult(df=df[known + extra])


def detect_column_types(df: pd.DataFrame) -> dict[str, str]:
    """Clasifica cada columna como 'número', 'fecha' o 'texto'."""
    types: dict[str, str] = {}
    for column in df.columns:
        values = df[column].dropna()
        if pd.api.types.is_numeric_dtype(df[column]):
            types[column] = "número"
        elif len(values) and pd.to_datetime(values, format="%Y-%m-%d", errors="coerce").notna().mean() >= DATE_THRESHOLD:
            types[column] = "fecha"
        else:
            types[column] = "texto"
    return types
