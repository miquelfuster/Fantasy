# Fantasy Optimizer

Proyecto de Estructura de Datos y Algoritmos II · Ingeniería Matemática · UAX.

Aplicación de optimización de alineaciones de fútbol con datos reales de LaLiga Fantasy. Permite construir el mejor once, optimizar una plantilla mediante compras y ventas simuladas con pizarra táctica comparativa, consultar el mercado y comparar cinco algoritmos.

## Ejecutar

Requisitos: Python 3.12 recomendado y conexión a internet para consultar el catálogo.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

El catálogo se obtiene mediante una consulta pública de solo lectura a LaLiga Fantasy (maestro de jugadores, equipos, jornada actual y calendario). Se descarta el estado `out_of_league` y, cuando hay un calendario completo de 20 clubes, se contrasta la pertenencia a la competición. Los onces nuevos y el análisis algorítmico solo utilizan futbolistas con estado `ok`; las lesiones, sanciones, dudas y estados sin confirmar se ven en el mercado, pero quedan excluidos de las recomendaciones.

La aplicación intenta actualizar los datos al iniciar una sesión y cada cuatro horas de uso; también permite actualizarlos manualmente. Si la fuente falla, se conserva la última instantánea local disponible y se informa del fallo. Una copia de más de 24 horas permite consultar el mercado, pero no calcular alineaciones nuevas. No se inventan jugadores ni puntuaciones. La disponibilidad es el estado comunicado por LaLiga Fantasy y no garantiza que el jugador vaya a ser titular. El programa no es oficial y no realiza transacciones reales. Los datos locales de mercado y plantilla no se versionan.

## Código

- `app.py`: punto de entrada y cuatro pantallas.
- `models.py`: modelos y validación matemática.
- `algorithms/`: fuerza bruta, Greedy, Backtracking, Branch and Bound y programación dinámica con fronteras de Pareto.
- `fantasy/`: catálogo, estimaciones, restricciones, fichajes, simulación y comparación de algoritmos.
- `ui/`: componentes visuales, gráficas, estilos y fuentes con sus licencias.
- `.streamlit/`: configuración visual.

## Problema y algoritmos

Buscamos seleccionar once jugadores y maximizar la suma de sus puntos estimados, sin superar el presupuesto y respetando el número de jugadores de cada posición. Es una variante de la mochila 0/1: cada jugador se incluye una sola vez. Los precios se calculan en euros enteros y las puntuaciones en centésimas.

La estimación combina un 60 % de la media de temporada y un 40 % de la media de las últimas cinco jornadas disponibles. No predice con certeza el rendimiento futuro.

| Método | Estrategia | Garantía |
| --- | --- | --- |
| Fuerza bruta | Enumera las combinaciones por posición. | Óptimo si termina. |
| Greedy | Elige por relación puntos/precio manteniendo la factibilidad. | No garantiza el óptimo. |
| Backtracking | Descarta ramas que no cumplen las restricciones. | Óptimo si completa la búsqueda. |
| Branch and Bound | Añade una cota superior para descartar ramas que no pueden mejorar la solución. | Óptimo si lo certifica. |
| Programación dinámica | Conserva estados de coste y puntos que no están dominados. | Óptimo si completa el cálculo. |

La fuerza bruta se utiliza como referencia en muestras pequeñas. El análisis compara los mismos candidatos, formación, presupuesto y objetivo; las búsquedas interrumpidas se distinguen de los óptimos certificados. Los métodos exactos pueden tener un coste exponencial en el peor caso.

En Mi equipo, el saldo final es el saldo inicial más los ingresos de las ventas menos el coste de los fichajes. Si se fija un máximo de ventas, la búsqueda puede recurrir a programación dinámica para controlar cuántos jugadores deben conservarse. La formación automática compara siete formaciones; no se afirma que la mejor encontrada sea óptima si alguna formación sigue sin certificar.

## Historial de desarrollo

Esta rama contiene únicamente la aplicación final y sus instrucciones. Las 384 pruebas automatizadas, herramientas de benchmark, datos sintéticos de ensayo y documentación técnica se conservan en el [commit anterior a la reducción](https://github.com/miquelfuster/Fantasy/tree/e20fdc0efa3cf421e7fb42ad89906f006e090494). Para consultar o reproducir esas pruebas, utiliza ese commit; no forman parte de la instalación final.

