# Fantasy Optimizer

Trabajo de Estructura de Datos y Algoritmos II (Ingeniería Matemática, UAX).

La idea del proyecto es ayudar a un usuario de Fantasy a elegir su mejor equipo sin tener que comparar todos los jugadores a mano. Partimos de los datos de LaLiga Fantasy y buscamos el once que consiga más puntos estimados sin superar el presupuesto ni incumplir la formación elegida.

La web permite optimizar un once, comparar el equipo actual con el nuevo, simular fichajes y ventas, consultar el mercado y comparar el rendimiento de los algoritmos.

## Cómo ejecutarlo

Recomendamos Python 3.12. Desde la carpeta del proyecto, en Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

En Linux o macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

La web se abre en el navegador (normalmente en http://localhost:8501). Se necesita conexión a internet para obtener los datos la primera vez.

## Algoritmos

El problema es una variante de la mochila 0/1 con restricciones por posición. Hemos utilizado cinco métodos para comparar el tiempo de ejecución y la calidad de las soluciones.

| Algoritmo | Cómo funciona |
| --- | --- |
| Fuerza bruta | Prueba todas las combinaciones posibles. Nos sirve de referencia con pocos jugadores. |
| Greedy | Prioriza a los jugadores con mejor relación puntos/precio. Es rápido, pero puede no encontrar el óptimo. |
| Backtracking | Descarta las combinaciones que no cumplen las restricciones. |
| Branch and Bound | Además, descarta ramas que no pueden mejorar la mejor solución encontrada. |
| Programación dinámica | Guarda las combinaciones de coste y puntos útiles, eliminando las dominadas (más caras y sin mejora de puntos). |

En las sesiones 15 y 16 vimos Backtracking y Branch and Bound. Este trabajo amplía el ejercicio de Fantasy de la sesión 16 con datos reales y varias formaciones. Para Branch and Bound ajustamos la cota teniendo en cuenta el presupuesto y las plazas de cada posición.

Los cuatro métodos exactos garantizan el óptimo cuando completan o certifican la búsqueda. Si se alcanza el límite de tiempo, la web lo indica. No siempre es mejor el mismo algoritmo.

## Datos y limitaciones

- Los datos proceden de LaLiga Fantasy. Se excluyen de la optimización los jugadores lesionados, sancionados, en duda, fuera de la liga o con disponibilidad sin confirmar.
- La estimación combina un 60 % de la media de temporada y un 40 % de la media de las últimas cinco jornadas disponibles. Es una estimación, no una garantía de puntos futuros.
- Los datos se actualizan automáticamente y también se pueden actualizar a mano. Si la fuente falla, se utiliza la última copia disponible; con más de 24 horas de antigüedad no se calculan nuevos onces.
- Los fichajes y las ventas son simulados. Si es necesario respetar un máximo de ventas, la aplicación puede recurrir a la programación dinámica y lo indica en pantalla.

## Cómo probarlo

1. En **Optimizador**, selecciona un presupuesto de 100 M€, formación automática y Branch and Bound. Calcula el once y comprueba su coste y puntuación.
2. En **Análisis algorítmico**, compara los cinco métodos con 15, 40 y 100 candidatos para ver cómo cambia el tiempo de ejecución.

Los algoritmos se comparan con los mismos jugadores, presupuesto, formación y objetivo. Los resultados pueden variar según el catálogo y el ordenador.

## Estructura del proyecto

- `app.py`: aplicación web.
- `models.py`: jugadores, problemas y resultados.
- `algorithms/`: implementación de los cinco algoritmos.
- `fantasy/`: datos de jugadores, optimización, fichajes y simulación.
- `ui/`: componentes visuales.
- `requirements.txt`: dependencias.

Las pruebas y los benchmarks utilizados durante el desarrollo se conservan en [esta versión del repositorio](https://github.com/miquelfuster/Fantasy/tree/e20fdc0efa3cf421e7fb42ad89906f006e090494).

Hemos usado ChatGPT/Codex como apoyo para desarrollar, revisar y probar el código.
