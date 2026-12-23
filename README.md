# Fantasy Optimizer

Proyecto de Estructura de Datos y Algoritmos II · Ingeniería Matemática · UAX.

Aplicación de optimización de alineaciones de fútbol con datos reales de LaLiga Fantasy. Permite construir el mejor once, optimizar una plantilla mediante compras y ventas simuladas con pizarra táctica comparativa, consultar el mercado y comparar cinco algoritmos.

## Ejecutar

Requisitos: Python 3.12 recomendado y conexión a internet para consultar el catálogo.

Abre una terminal desde la carpeta descomprimida que contiene `app.py` y `requirements.txt`. En Windows (PowerShell), con Python 3.12 instalado:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

En Linux/macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

No hace falta activar el entorno. Abre la dirección que indica Streamlit, normalmente http://localhost:8501. Para cerrar la aplicación, pulsa Ctrl+C en la terminal.

El catálogo se obtiene mediante una consulta pública de solo lectura a LaLiga Fantasy (maestro de jugadores, equipos, jornada actual y calendario). Se descarta el estado `out_of_league` y, cuando hay un calendario completo de 20 clubes, se contrasta la pertenencia a la competición. Los onces nuevos y el análisis algorítmico solo utilizan futbolistas con estado `ok`; las lesiones, sanciones, dudas y estados sin confirmar se ven en el mercado, pero quedan excluidos de las recomendaciones.

La aplicación intenta actualizar los datos al iniciar una sesión y cada cuatro horas de uso; también permite actualizarlos manualmente. Si la fuente falla, se conserva la última instantánea local disponible y se informa del fallo. Una copia de más de 24 horas permite consultar el mercado, pero no calcular alineaciones nuevas. No se inventan jugadores ni puntuaciones. La disponibilidad es el estado comunicado por LaLiga Fantasy y no garantiza que el jugador vaya a ser titular. El programa no es oficial y no realiza transacciones reales. Los datos locales de mercado y plantilla no se versionan. Una instalación nueva necesita una consulta correcta al servicio; si no responde y no existe una copia, se muestra un aviso y el botón de reintento, no se cargan datos ficticios.

### Comprobación rápida de la aplicación

1. En **Optimizador**, selecciona formación automática, presupuesto de 100 M€ y Branch and Bound. Pulsa **Calcular mejor once**. Comprueba los once jugadores, el coste y el estado de optimalidad.
2. En **Análisis algorítmico**, selecciona 15 candidatos y pulsa **Comparar cinco algoritmos** con el mismo presupuesto de prueba. Aumenta a 40 candidatos para observar cuándo se omite o interrumpe algún método. Los resultados dependen del catálogo actual.
3. Si no carga el catálogo, actualiza los datos y comprueba la conexión; la aplicación no sustituye los jugadores por datos ficticios.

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

### Relación con el temario (S15 y S16)

El ejercicio de Fantasy de la sesión 16 pedía un 4-4-2 con 100 M€ y planteaba la mochila 0/1 con cupos. El proyecto amplía ese problema con futbolistas reales, varias formaciones y restricciones de fichajes. Al contrastar en privado los 21 jugadores de la práctica, los cuatro métodos exactos coinciden en 61,90 puntos y 100 M€; el voraz por puntos/precio devuelve 50,40 y 69 M€. No se han incorporado los jugadores inventados de la práctica al catálogo de la aplicación.

Backtracking sigue el árbol de decisión de S15: incluir o no incluir cada candidato, descartar estados que incumplen los cupos o no pueden completarse dentro del saldo, y retroceder. Branch and Bound añade la poda por cota de S16. En este caso ambos recorridos usan una pila en profundidad: S16 admite este recorrido además del best-first de su ejemplo con cola de prioridad.

Una adaptación segura de la cota fraccionaria explicada en S16, utilizada en la resolución anterior de la práctica, consiste en tomar el mínimo de dos relajaciones: los mejores puntos por posición sin precio y la mochila fraccionaria sin cupos. Un voraz fraccionario que también fuerza los cupos no garantiza una cota superior. Para el catálogo grande usamos una cota de presupuesto ajustada que conserva los cupos. En un nodo con puntuación acumulada v, saldo restante b y q plazas pendientes por posición,

```text
puntos finales ≤ v + λ * b + suma(mejores q valores (puntos - λ * precio) de cada posición)
```

donde λ ≥ 0 (centésimas de punto por euro). Cualquier extensión factible gasta como máximo b, así que el lado derecho no puede infravalorar su puntuación. La elección λ = 0 recupera la cota sin precio; se toma el mínimo de varias λ válidas. Las tablas por sufijo evitan recalcular los mejores valores en cada nodo. Las puntuaciones son enteras, por lo que redondear hacia abajo la cota conserva la garantía. Si la cota no puede mejorar la mejor solución factible conocida, se poda la rama.

La programación dinámica de la mochila suele usar una tabla de coste O(n·W), que no es práctica cuando W está expresado en millones de euros exactos. Aquí se guardan solo los estados de coste y puntos alcanzables por posición y cuota. Un estado más caro y con igual o menor puntuación se descarta; las fronteras pueden crecer mucho y el peor caso sigue siendo costoso.

En una comprobación privada del 22/12/2026 se compararon ambos Branch and Bound con las mismas muestras de 40, 100, 400 y 482 jugadores disponibles, formación 4-4-2, semillas 42/43 (la muestra completa coincide) y cuatro presupuestos por tamaño. Con 0,5 s por ejecución, la variante de profundidad y cota ajustada certificó 32/32 resultados; la variante best-first con esas cotas adaptadas de S16 certificó 14/32 y alcanzó el límite en 18/32. Por eso se conserva la variante actual: el peor caso sigue siendo exponencial y estos tiempos no son garantías universales.

Para repetir la comparación desde la web, selecciona Análisis algorítmico y prueba 15, 40 y 100 candidatos, con la misma formación y objetivo. Los cinco métodos usan la misma muestra y presupuesto en cada comparación. La muestra se genera con semilla fija; los valores y tiempos pueden cambiar con la fecha del catálogo y el ordenador.

En Mi equipo, el saldo final es el saldo inicial más los ingresos de las ventas menos el coste de los fichajes. Si se fija un máximo de ventas, se prueba primero el motor elegido. Si alguna formación no devuelve un once que respete ese límite, se aplica programación dinámica con un estado adicional: número de jugadores conservados. La interfaz avisa cuando interviene ese segundo método; no atribuye su resultado exclusivamente al motor inicial. La formación automática compara siete formaciones; el mejor resultado se certifica globalmente solo cuando todas las demás son inviables o sus cotas superiores no pueden superarlo.

## Desarrollo

Se ha utilizado ChatGPT/Codex como apoyo para desarrollar, revisar y probar el código. Los algoritmos y los resultados quedan disponibles para su comprobación y explicación.

## Historial de desarrollo

Esta rama contiene únicamente la aplicación final y sus instrucciones. Las pruebas automatizadas, herramientas de benchmark, datos sintéticos de ensayo y documentación técnica se conservan en el [commit anterior a la reducción](https://github.com/miquelfuster/Fantasy/tree/e20fdc0efa3cf421e7fb42ad89906f006e090494). Para consultar o reproducir esas pruebas, utiliza ese commit; no forman parte de la instalación final.

