# Sales Intelligence — documento ODD

Proyecto 01 del portfolio. Dashboard en Streamlit que recibe un CSV de ventas, lo valida, lo limpia, calcula indicadores y exporta resultados.
Fuente: `portfolio_ciencia_datos_ia.md`, sección 2. Modo: el agente escribe código y tests; el usuario verifica (desde L5).

## Specs

- **S1 — Columnas.** «`order_id` ORD001 Identificador del pedido · `order_date` 2026-01-15 Fecha · `product_id` P001 Identificador del producto · `product_name` Auriculares Nombre del producto · `category` Tecnología Categoría · `quantity` 2 Unidades · `unit_price` 25000 Precio unitario · `unit_cost` 14000 Costo unitario»
- **S2 — Variables derivadas.** «`revenue = quantity * unit_price` · `profit = revenue - (quantity * unit_cost)`»
- **S3 — Ticket promedio.** «Ticket promedio = Ingresos totales / Cantidad de pedidos». «si un pedido contiene varios productos, no se debe contar cada línea como un pedido distinto. Hay que contar los identificadores únicos de pedidos.»
- **S4 — Importación.** «Cargar archivos CSV. Detectar columnas. Identificar tipos de datos. Validar columnas obligatorias. Mostrar las primeras filas. Informar la cantidad de registros. Dar mensajes claros ante archivos inválidos.»
- **S5 — Limpieza.** «Filas duplicadas. Fechas mal formateadas. Precios negativos. Cantidades nulas. Productos sin categoría. Valores faltantes.» «No se deben eliminar datos indiscriminadamente. Hay que distinguir entre errores, datos faltantes y valores que pueden ser válidos. Por ejemplo, una venta cancelada no necesariamente es una venta duplicada.»
- **S6 — Análisis comercial.** «Ingresos totales. Ganancia bruta estimada. Cantidad de pedidos. Productos más vendidos. Productos más rentables. Categorías más importantes. Evolución mensual. Ticket promedio. Distribución de ventas.»
- **S7 — Visualización.** «Barras: ¿Qué productos venden más? · Líneas: ¿Cómo evolucionan las ventas? · Circular: ¿Cómo se distribuyen las categorías? · Dispersión: ¿Existe relación entre precio y cantidad? · Histograma: ¿Cómo se distribuyen los valores de venta?» «El usuario podrá filtrar por categoría, producto y período sin tener que abrir Python para cada consulta.»
- **S8 — Exportación.** «Un CSV limpio. Un resumen estadístico. Una tabla de indicadores. Un informe de resultados.»
- **S9 — Pruebas.** «tres ventas de $10.000, $20.000 y $30.000 deben sumar $60.000.» «Que la suma es correcta. Que los pedidos únicos se cuentan correctamente. Que los valores faltantes se manejan adecuadamente. Que los filtros no alteran incorrectamente los resultados. Que los archivos inválidos producen mensajes comprensibles.»
- **S10 — Finalización.** «otra persona puede cargar un CSV válido, comprender sus datos, explorar las ventas mediante gráficos y exportar un informe sin necesitar conocimientos de programación.»

## Tasks

| ID | Tarea | Specs | Quién | Estado | Commit |
|---|---|---|---|---|---|
| T1 | Estructura del repo, entorno uv (Python 3.12), pytest, `docs/project.md` | S10 | agente | hecha | 5d46f63 |
| T2 | Generador de dataset sintético con errores intencionales | S1, S5 | agente | hecha (6 tests) | 5d46f63 |
| T3 | Importación y validación del CSV (`loader.py`) | S1, S4, S9 | agente | hecha (11 tests) | 5d46f63 |
| T4 | Limpieza (`cleaning.py`) | S5, S9 | agente | hecha (14 tests) | abf1638 |
| T5 | Indicadores (`metrics.py`) parte 1: revenue, profit, pedidos, ticket | S2, S3, S9 | agente | hecha (9 tests) | abf1638 |
| T5b | Indicadores parte 2: top productos, rentabilidad, categorías, evolución mensual, distribución | S6 | agente | hecha (9 tests) | 3a9fc4c |
| T6 | Filtros y gráficos (`charts.py`, `filters.py`) | S7, S9 | agente | hecha (18 tests) | 3a9fc4c |
| T7 | App Streamlit | S4, S7, S10 | agente | hecha (2 tests + verificación en navegador) | e14a776 |
| T8 | Exportación (`export.py`) | S8 | agente | hecha (5 tests) | ecb0d53 |
| T9 | Notebook EDA, README en español, capturas | S10 | agente | hecha (notebook ejecutado y README); capturas pendientes | ver commit de documentación |

## Log

- **L1** — Pedido original del usuario: «quiero hacer estos 5 proyectos, que opinas ?» (adjunto `portfolio_ciencia_datos_ia.md`) y luego «perfecto, empecemos con el proyecto 1».
- **L2** — Decisiones: dataset generado con errores a propósito; documentación en español; un repo por proyecto en GitHub; modo guiado (el usuario escribe lo central); metodología ODD; decisiones técnicas a cargo del agente, se pregunta solo si cambia alcance o resultado.
- **L3** — Entorno: uv con Python 3.12 (el sistema tiene 3.14). Git global sin `user.name`/`user.email` al inicio: los commits esperan a que el usuario los configure.
- **L4** — Orden: T5 (indicadores básicos) antes que T4 (limpieza) para que el primer ejercicio del usuario sea corto. T4 queda con estas reglas propuestas: duplicados exactos se eliminan; fechas en `DD/MM/AAAA` o `AAAA/MM/DD` se convierten, las imposibles o vacías se excluyen; precios negativos y cantidades vacías se excluyen; categoría vacía pasa a «Sin categoría»; costo vacío se conserva (ganancia desconocida); pedidos cancelados se conservan pero no cuentan en los indicadores. Cada regla informa cuántas filas tocó.
- **L5** — Usuario: «me gustaria que cambiemos la dinamica, el codigo crealo vos y yo verifico que la solucion esté bien hecha». El agente escribe todo; el usuario verifica en cada punto de control.
- **L6** — Evidencia T4 sobre `data/raw/ventas.csv`: entran 5306 filas; 52 duplicados eliminados; 37 fechas corregidas y 41 inválidas (= 78 inyectadas); 42 precios, 52 cantidades excluidos; 63 categorías completadas; 42 costos desconocidos; quedan 5119. Solo pedidos completados: ingresos $262.666.500, ganancia $115.221.800, 2839 pedidos, ticket $92.521.
- **L7** — El subagente escritor no pudo correr (la sesión está en `proyectos IA`, que no es un repo Git); T5b–T9 se hicieron inline. Evidencia: 74 tests en verde; app verificada en el navegador (ingresos $262.666.500, 5 gráficos, sin errores). La conclusión «los baratos venden más» se corrigió: Spearman precio–unidades = -0,12 (débil).
