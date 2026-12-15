# 📊 Sales Intelligence

Dashboard para analizar ventas a partir de un CSV. Valida el archivo, limpia los datos sin borrar nada en silencio,
calcula indicadores comerciales, muestra gráficos con filtros y exporta un informe. Todo sin que quien lo usa
tenga que abrir Python.

> Proyecto 01 de un portfolio de Ciencia de Datos e IA.

![Resumen: indicadores y evolución mensual](docs/img/resumen.png)

| Gráficos | Rentabilidad por producto |
|---|---|
| ![Gráficos](docs/img/graficos.png) | ![Productos](docs/img/productos.png) |

## Qué responde

| Pregunta | Dónde |
|---|---|
| ¿Cuánto se facturó y cuánto se ganó? | Resumen |
| ¿Cuál es el ticket promedio? | Resumen (se divide por **pedidos únicos**, no por líneas) |
| ¿Cómo evolucionan las ventas? | Resumen y Gráficos |
| ¿Qué productos y categorías venden más? | Gráficos y Productos y categorías |
| ¿Qué productos venden mucho pero dejan poco margen? | Productos y categorías |
| ¿Hay relación entre precio y cantidad? | Gráficos |
| ¿Qué problemas tenía el archivo y qué se hizo con cada uno? | Calidad de datos |

## Cómo correrlo

Requiere [uv](https://docs.astral.sh/uv/). uv instala Python 3.12 y las dependencias solo.

```bash
git clone https://github.com/rosalesluciano/sales-intelligence.git
cd sales-intelligence
uv sync
uv run streamlit run app/streamlit_app.py
```

La app abre con un dataset de ejemplo. También podés subir tu propio CSV desde la barra lateral.

Otros comandos:

```bash
uv run pytest                            # 74 pruebas
uv run python scripts/generate_data.py   # regenera el dataset de ejemplo
```

## Formato del CSV

Columnas obligatorias: `order_id`, `order_date`, `product_id`, `product_name`, `category`, `quantity`,
`unit_price`, `unit_cost`. Opcional: `status` (`completed` / `cancelled`).
Se aceptan separadores `,` o `;` y codificación UTF-8 o Latin-1, como los que exporta Excel.
El diccionario completo está en [`docs/project.md`](docs/project.md).

## Decisiones técnicas

**La limpieza distingue errores de datos faltantes.** Cada regla informa cuántas filas tocó, y las filas
excluidas se pueden ver con su motivo:

| Problema | Qué se hace | Por qué |
|---|---|---|
| Fila duplicada exacta | Se elimina | Es la misma venta cargada dos veces |
| Fecha `DD/MM/AAAA` o `AAAA/MM/DD` | Se convierte | El dato es correcto, cambia el formato |
| Fecha imposible o vacía | Se excluye | No se puede ubicar en el tiempo |
| Precio ≤ 0 | Se excluye | No se sabe si es un error de signo o una devolución |
| Cantidad vacía o ≤ 0 | Se excluye | No se puede calcular el ingreso |
| Sin categoría | Se conserva como «Sin categoría» | La venta existió |
| Sin costo | Se conserva; la ganancia queda desconocida | El ingreso sí se conoce |
| Pedido cancelado | Se conserva, fuera de los indicadores | No es un error |

**Otras decisiones:**
- El margen de cada producto se calcula solo con las líneas de costo conocido. Si no, las líneas sin costo lo bajarían artificialmente.
- La lógica vive en `src/sales_intelligence/` y la app de Streamlit solo muestra. Eso permite probar cada cálculo por separado.
- **El dataset de ejemplo es sintético** y trae errores puestos a propósito. Como el generador informa cuántos puso de cada tipo, hay un test que comprueba que la limpieza los encuentra todos.

## Resultados con el dataset de ejemplo

5.306 filas → 5.119 analizables. Con los pedidos completados:

- Ingresos: **$262.666.500**. Ganancia bruta estimada: **$115.221.800**.
- 2.839 pedidos. Ticket promedio de **$92.521**, con una mediana de $64.000: pocos pedidos grandes suben el promedio.
- Hogar concentra el **47 %** de los ingresos.
- El Cable USB-C vende 857 unidades con un **10 % de margen**: mucho volumen, poca ganancia.

El análisis completo está en [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb).

## Estructura

```
src/sales_intelligence/
  loader.py      lectura y validación del CSV
  cleaning.py    reglas de limpieza
  metrics.py     indicadores
  filters.py     filtros por categoría, producto y período
  charts.py      gráficos (Plotly)
  export.py      CSV limpio, indicadores, resumen estadístico e informe
  synthetic.py   generador del dataset de ejemplo
app/streamlit_app.py
notebooks/01_eda.ipynb
tests/
docs/project.md               documento del proyecto
odd/tasks/sales-intelligence.md  especificación y tareas
```

## Stack

Python 3.12 · pandas · NumPy · Plotly · Streamlit · pytest · uv

## Limitaciones y próximos pasos

- Los datos son sintéticos: los resultados ilustran el método, no un negocio real.
- Las fechas `DD/MM` y `MM/DD` son ambiguas. Se asume el formato argentino (día/mes).
- Próximos pasos posibles: comparar períodos, detectar anomalías, predecir ventas y segmentar clientes.
