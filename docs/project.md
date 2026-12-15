# Sales Intelligence — documento del proyecto

## Problema

Una tienda online tiene miles de ventas en un CSV y quiere responder, sin abrir Python:
cuánto facturó, qué productos y categorías venden y rinden más, cómo evolucionan las ventas,
cuál es el ticket promedio y qué productos venden mucho pero dejan poca ganancia.

## Usuario

Quien administra el negocio. No programa: carga un archivo, filtra, mira gráficos y descarga un informe.

## Datos

Por ahora el proyecto usa un **dataset sintético** (`data/raw/ventas.csv`), generado con
`uv run python scripts/generate_data.py`. Tiene errores puestos a propósito para practicar la limpieza,
y el generador informa cuántos puso de cada tipo (`data/raw/ventas_errores.json`).

### Diccionario de columnas

| Columna | Tipo esperado | Obligatoria | Ejemplo | Significado |
|---|---|---|---|---|
| `order_id` | texto | sí | ORD00001 | Identificador del pedido. Un pedido puede tener varias líneas. |
| `order_date` | fecha `AAAA-MM-DD` | sí | 2025-01-15 | Fecha del pedido. |
| `product_id` | texto | sí | P001 | Identificador del producto. |
| `product_name` | texto | sí | Auriculares | Nombre del producto. |
| `category` | texto | sí | Tecnología | Categoría del producto. |
| `quantity` | entero > 0 | sí | 2 | Unidades vendidas en la línea. |
| `unit_price` | número > 0 | sí | 25000 | Precio unitario en pesos. |
| `unit_cost` | número ≥ 0 | sí | 14000 | Costo unitario en pesos. |
| `status` | `completed` / `cancelled` | no | completed | Estado del pedido. Si falta, se asume `completed`. |

### Variables derivadas

- `revenue = quantity * unit_price`
- `profit = revenue - (quantity * unit_cost)`
- Ticket promedio = ingresos totales / cantidad de **pedidos únicos** (`order_id` distintos), no de líneas.

### Errores que trae el dataset sintético

Filas duplicadas exactas, fechas en otro formato o inválidas, precios negativos, cantidades vacías,
productos sin categoría, costos faltantes y pedidos cancelados (que son válidos: no son duplicados).

## Stack

Python 3.12 (con uv), pandas, NumPy, Plotly, Streamlit y pytest. Sin LLM, sin base de datos.

## Estructura

```
src/sales_intelligence/   lógica (sin Streamlit)
  synthetic.py            generador del dataset con errores
  loader.py               lectura y validación del CSV
  cleaning.py             limpieza
  metrics.py              indicadores
  filters.py, charts.py   filtros y gráficos
  export.py               exportación
app/streamlit_app.py      interfaz
scripts/                  comandos de apoyo
tests/                    pruebas con pytest
odd/tasks/                especificación y tareas (ODD)
```

## Reglas

1. Los cálculos viven en `src/`, nunca dentro de la app de Streamlit. La app solo muestra.
2. Todo cálculo tiene un test con un resultado que se pueda verificar a mano.
3. La limpieza no borra filas en silencio: cada regla informa cuántas filas tocó y por qué.
4. Primero el test (que falla), después el código.

## Comandos

```bash
uv sync                                  # instalar dependencias
uv run python scripts/generate_data.py   # generar el dataset
uv run pytest                            # correr las pruebas
uv run streamlit run app/streamlit_app.py
```
