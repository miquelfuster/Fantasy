# Fantasy Optimizer

Proyecto de Estructura de Datos y Algoritmos II · Ingeniería Matemática · UAX.

Aplicación de optimización de alineaciones de fútbol con datos reales de LaLiga Fantasy. Permite construir el mejor once, optimizar una plantilla mediante compras y ventas simuladas, consultar el mercado y comparar cinco algoritmos.

## Ejecutar

Requisitos: Python 3.12 recomendado y conexión a internet para consultar el catálogo.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

El catálogo se obtiene mediante una consulta pública de solo lectura al proveedor Fantasy. Si no responde, se conserva la última instantánea local disponible; no se sustituyen los jugadores por datos ficticios. El programa no es oficial y no realiza transacciones reales. Los datos locales de mercado y plantilla no se versionan.

## Código

- `app.py`: punto de entrada y cuatro pantallas.
- `models.py`: modelos y validación matemática.
- `algorithms/`: fuerza bruta, Greedy, Backtracking, Branch and Bound y programación dinámica con fronteras de Pareto.
- `fantasy/`: catálogo, estimaciones, restricciones, fichajes, simulación y comparación de algoritmos.
- `ui/`: componentes visuales, gráficas, estilos y fuentes con sus licencias.
- `.streamlit/`: configuración visual.

El objetivo es maximizar los puntos del once sujeto a cuotas por posición y presupuesto. Los importes se calculan en euros enteros y las puntuaciones en centésimas. Las estimaciones no garantizan resultados deportivos. Los límites de cálculo y certificados de optimalidad se distinguen en la interfaz.

## Historial de desarrollo

Esta rama contiene únicamente la aplicación final y sus instrucciones. Las 384 pruebas automatizadas, herramientas de benchmark, datos sintéticos de ensayo y documentación técnica se conservan en el [commit anterior a la reducción](https://github.com/miquelfuster/Fantasy/tree/e20fdc0efa3cf421e7fb42ad89906f006e090494). Para consultar o reproducir esas pruebas, utiliza ese commit; no forman parte de la instalación final.

