# Sales Intelligence

Dashboard para analizar ventas desde un CSV: valida el archivo, limpia los datos, calcula indicadores
(ingresos, ganancia, ticket promedio, productos y categorías) y exporta un informe.

> Proyecto 01 de un portfolio de Ciencia de Datos e IA. En construcción.

## Cómo correrlo

```bash
uv sync
uv run python scripts/generate_data.py   # crea data/raw/ventas.csv con errores a propósito
uv run pytest
```

Más detalle en [`docs/project.md`](docs/project.md).
