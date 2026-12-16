# Fantasy Optimizer

**Optimización matemática de un once de fútbol con presupuesto limitado**

Proyecto grupal de Estructura de Datos y Algoritmos II · Grado en Ingeniería Matemática · UAX · Curso 2026/27

> **Versión 4.0 · Scouting Editorial.** Cuatro espacios: Mi equipo, Optimizador, Mercado y Análisis algorítmico. Catálogo real de LaLiga Fantasy, sin datos ficticios en la aplicación.

## Inicio rápido

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

El catálogo se carga desde la última instantánea local o se solicita automáticamente al abrir la aplicación por primera vez. Pulsa **Actualizar datos** para consultar el mercado de nuevo. La consulta de solo lectura usa el endpoint público de competición 1 descrito por proyectos no oficiales (https://github.com/odoral/laliga-fantasy-mcp y https://github.com/sergioalmela/la-liga-fantasy-analyzer). No requiere credenciales, no modifica cuentas, no ejecuta fichajes ni pujas. El acceso depende de la disponibilidad y condiciones del proveedor; no es una API con soporte garantizado. Si el proveedor no responde, se conserva la última instantánea local. Si no existe, la web indica que no hay datos y permite reintentar; nunca sustituye jugadores reales por inventados. No se incluyen los datos masivos del proveedor en el repositorio público.

- Catálogo: todos los registros válidos de futbolistas de competición 1; entrenadores y filas sin identidad, precio o club válidos se omiten, con contador visible. La fuente puede no cubrir todas las plantillas o tener retraso. La fecha es de consulta, no necesariamente la fecha de cada valoración. La aplicación no garantiza cobertura hasta comprobar la respuesta real.
- Precio: euros enteros exactos; se muestran también en millones. No confundir con Transfermarkt.
- Puntuación: histórico acumulado, media de temporada o estimación propia (60 % media, 40 % últimas cinco jornadas disponibles; si no existen datos recientes, media). No se inventan los datos faltantes. Se muestran estados del proveedor, jornadas recientes y rival/localía cuando el calendario está disponible, sin inferir probabilidades de titularidad. La pantalla Mercado permite comparar hasta cuatro fichajes.
- Siete formaciones estándar: [reglamento de LaLiga Fantasy](https://laligafantasy.zendesk.com/hc/es/articles/115002390733--Puedo-jugar-con-cualquier-esquema-estrat%C3%A9gico). Formación automática compara las siete con un límite compartido.
- Jugadores obligatorios/excluidos, equipos considerados, estado OK opcional y mercado ordenado por rentabilidad. No es el juego oficial.
- Optimizador sin límite salarial: ordena por puntuación dentro de cada posición y compara las formaciones solicitadas; es exacto porque no hay una restricción de coste que acople posiciones.
- Mi equipo: introduce jugadores actuales y saldo. Permite optimizar mediante fichajes y ventas, completar sin vender (máximo once actuales) o solo elegir el once actual. Para fichajes, se maximiza la suma de puntos del once final sujeto a que su coste no exceda el saldo más el valor de la plantilla original. El saldo posterior es saldo inicial + ventas - compras y puede ser cero. No se penaliza gastar, ni se obliga a agotar el saldo si una solución puntúa más. Se venden los jugadores iniciales no seleccionados y se compran los nuevos; los conservados no se vuelven a pagar. La simulación liquida también los suplentes que quedan fuera del once final, salvo en el modo solo alineación o si se protegen como suplentes. Por defecto se usa el valor de mercado, con ofertas de compra y venta personalizables; no incluye subastas, comisiones, ofertas ni reglas especiales de ligas privadas. No realiza transacciones reales.
- Motor predeterminado: Branch and Bound con cotas enteras. Programación dinámica con fronteras de Pareto es una segunda alternativa exacta. Greedy es aproximado. Fuerza bruta y Backtracking se reservan al laboratorio, donde se pueden controlar tamaño y tiempo. El comparador nuevo mide los cinco métodos sobre una muestra reproducible del mismo catálogo. Nunca se muestra una búsqueda interrumpida como óptima sin un certificado.
- LaLiga Fantasy puede tener puntuaciones negativas. Se traslada cada puntuación por una constante para usar los algoritmos previos; la suma se corrige al presentar resultados. Todas las formaciones tienen once plazas. Los puntos se almacenan en centésimas.
- Referencias de diseño funcional: https://www.calculadorafantasy.com/ y https://www.futbolfantasy.com/analytics. No se han copiado sus interfaces, fotografías, código ni bases de datos.
- La carpeta local `.fantasy-cache/` está excluida de Git. No subir datos de terceros sin autorización. El adaptador interno de importación (sin opción pública en la web) acepta un archivo JSON con una lista de jugadores o un objeto con players/elements/data. Cada jugador debe contener id, nickname/name, positionId (1 a 4), marketValue, team (nombre o ID con tabla de equipos), y points/averagePoints si están disponibles. El adaptador admite las listas opcionales weekPoints y lastStats.

## Datos y resultados de la versión 4.0

El catálogo consultado el 16 de diciembre de 2026 contenía 867 futbolistas de 20 clubes. De ellos, 602 tenían puntuaciones por jornada anteriores a la J17. El campo real era `weekPoints`. El adaptador reúne las observaciones fechadas de ese campo y `lastStats`, conserva ceros y negativos, descarta jornadas contradictorias y separa el historial completo de las últimas cinco observaciones. Al preparar la J17 se excluyen la propia jornada y las posteriores, incluso si hay registros adelantados.

La evaluación reconstruye la media previa de cada jugador y pronostica una jornada cuando dispone de las dos inmediatamente anteriores. El orden es el número de jornada. Una instantánea no permite reconstruir la fecha exacta de publicación, revisiones posteriores ni la información disponible antes de un partido aplazado. La muestra evalúa rendimiento condicionado a que exista puntuación. La media reconstruida puede diferir de la media oficial.

| Predictor | MAE J13–16 | RMSE J13–16 | Sesgo J13–16 |
| --- | ---: | ---: | ---: |
| Media previa | 2,470 | 3,427 | +0,046 |
| Última jornada | 2,976 | 4,422 | +0,129 |
| Forma ponderada | 2,497 | 3,579 | +0,135 |
| 60 % media previa + 40 % últimas cinco | 2,453 | 3,431 | +0,082 |

Las cuatro jornadas finales reúnen 1.564 observaciones de 462 jugadores. En las 14 jornadas evaluables hubo 5.464 observaciones de 541 jugadores. Se conserva el modelo 60/40 por su sencillez y su MAE. La diferencia frente a la media es pequeña. El precio es una valoración puntual. Minutos, historial de precios, rendimiento desglosado por sede, titularidad y dificultad del rival carecen de serie validada en este conector. Se muestran el estado y el próximo emparejamiento publicados.

**Mi equipo y Mercado.** El entrenamiento admite un límite de valor de plantilla y un intervalo de saldo, incluido cero. Con límite de valor se parte de un once asequible y se sustituyen plazas en orden aleatorio dentro del presupuesto. Esto produce escenarios factibles, con una distribución distinta del muestreo uniforme. Desde el comparador del Mercado se pueden incorporar candidatos a una copia de simulación y recuperar los jugadores y el saldo personales. El plan de operaciones detalla cada cobro y pago y el saldo después de cada movimiento.

**Laboratorio.** El comparador incluye pseudocódigo, memoria, nodos visitados y podados, y certificados. El experimento ampliado usa tres semillas y tres repeticiones por tamaño y conserva las filas individuales en CSV. Los tiempos dependen del equipo y de la instantánea. Con 40 candidatos, 0,25 s y las semillas 42–44, las medianas locales fueron 0,253 ms para Greedy, 1,011 ms para Pareto, 16,320 ms para B&B y 250,119 ms para Backtracking. Pareto certificó las nueve ejecuciones, B&B agotó el límite en parte de ellas, Backtracking lo agotó en todas y fuerza bruta superó el umbral de enumeración.

El optimizador sin presupuesto reutiliza la clasificación por posición para las siete formaciones. Comparación local de las funciones de V3.1 y V4 con los mismos 867 registros ya interpretados, nueve tandas de veinte llamadas por objetivo. Con Media la mediana cayó de 1,765 a 0,777 ms y con Estimación de 6,893 a 0,978 ms. Ambas versiones dieron 107,52 y 108,65 puntos respectivamente en 3-4-3. La comparación aísla el cambio del motor.

Para reproducir el recorrido visual con Chromium y una instantánea local:

```bash
python -m pip install playwright==1.56.0
python -m playwright install chromium
python tests/browser_v2.py --local-catalog
```

Las capturas locales quedan en `browser-check/real/`. El recorrido de CI usa un catálogo de prueba explícito para que las verificaciones sean reproducibles.

### Motor Pareto

Por posición se construyen fronteras de estados (coste, puntuación, selección) para cada cuota. Se elimina un estado si otro de la misma cuota cuesta menos o igual y puntúa más o igual. La unión de las fronteras de las cuatro posiciones mantiene los estados no dominados, y el mayor valor factible es óptimo si termina. El peor caso sigue siendo combinatorio; se aplica un límite temporal cooperativo y un máximo de 100.000 estados por frontera. Los límites de recursos devuelven un resultado factible no certificado cuando no se ha probado el óptimo. No se redondean los precios para acelerar el cálculo. Los experimentos históricos de este README corresponden al laboratorio v0.2–v0.4 y no a la nueva interfaz real.

La aplicación tiene un único punto de entrada: `app.py`. **Análisis algorítmico** usa muestras del catálogo real. La interfaz anterior, sus borradores académicos y los resultados de experimentos históricos se conservan en el [snapshot de Git anterior a la limpieza](https://github.com/miquelfuster/Fantasy/tree/8fd41c421d974cebe5625cdff767557d7bbd988f), no en el árbol de trabajo actual.


## Estructura actual

| Archivo o carpeta | Función |
| --- | --- |
| `app.py` | Única aplicación Streamlit; cuatro secciones. |
| `fantasy/` | Catálogo real, puntuaciones, optimización, fichajes, restricciones, simulación y laboratorio. |
| `algorithms/` | Fuerza bruta, Greedy, Backtracking, Branch and Bound, programación dinámica y utilidades. |
| `models.py` | Contratos matemáticos y validación de soluciones. |
| `ui/` | Presentación editorial, fuentes locales con licencias, campo, tablas, gráficas y guías. Incluye pruebas de presentación. |
| `.streamlit/` | Configuración del tema. |
| `requirements.txt` | Dependencias necesarias para ejecutar la web. |
| `tests/`, `requirements-dev.txt`, `.github/workflows/` | Verificación automatizada y reproducible. |
| `data/`, `data_loader.py`, `benchmarks/` | Datos de prueba, generador y herramientas de medición; no se usan al abrir la web. |

Los dos CSV sintéticos son fixtures de pruebas, no futbolistas disponibles en la aplicación. La web no los carga, ni siquiera si falla la API. Se conservan para comparar solvers con problemas controlados y comprobar la interfaz sin red. No hay un segundo ejecutable de usuario.

## Modelo y algoritmos

Se selecciona un conjunto de once futbolistas que maximiza la suma de puntuaciones del objetivo, con una cuota por posición y una restricción de presupuesto. En el caso de la plantilla propia, conservar un jugador equivale a renunciar al ingreso de su venta; los suplentes protegidos quedan fuera de ese presupuesto equivalente. Las compras y ventas se validan con los importes enteros exactos.

| Método | Estrategia | Garantía |
| --- | --- | --- |
| Fuerza bruta | Producto de combinaciones válidas por posición. | Óptimo si termina. |
| Greedy | Elección local por rentabilidad y verificación de factibilidad restante. | No garantiza optimalidad. |
| Backtracking | DFS con poda por restricciones. | Óptimo si termina. |
| Branch and Bound | DFS con cotas superiores y poda por incumbente. | Óptimo con certificado válido. |
| Programación dinámica | Fronteras de estados no dominados por coste y puntuación. | Óptimo si termina o se demuestra por cotas. |

La búsqueda exhaustiva y las fronteras pueden crecer de forma combinatoria. Los límites de tiempo y recursos no convierten una solución factible en óptima. Las omisiones se distinguen de los límites alcanzados.

## Verificación y desarrollo

Para ejecutar la web basta el inicio rápido anterior. Las pruebas y las herramientas de navegador son opcionales para el usuario final.

```bash
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
python -m benchmarks.run_benchmarks --output benchmarks/results.csv
python -m benchmarks.summarize benchmarks/results.csv
```

El benchmark de consola conserva el protocolo de cuatro métodos sobre instancias sintéticas para reproducir los experimentos originales; el laboratorio actual compara los cinco métodos sobre datos reales. Los CSV y metadatos de nuevas ejecuciones se generan localmente y no se versionan. Las pruebas de navegador y el flujo de CI utilizan fixtures de prueba explícitos.

- [Comprobaciones automatizadas](https://github.com/miquelfuster/Fantasy/actions).
- [Sistema de diseño](ui/DESIGN.md).
- [Documentación técnica histórica completa](https://github.com/miquelfuster/Fantasy/tree/8fd41c421d974cebe5625cdff767557d7bbd988f/README.md).
- [Resultados experimentales históricos](https://github.com/miquelfuster/Fantasy/tree/8fd41c421d974cebe5625cdff767557d7bbd988f/benchmarks).
- [Borradores académicos antiguos, no válidos como entrega actual](https://github.com/miquelfuster/Fantasy/tree/8fd41c421d974cebe5625cdff767557d7bbd988f/docs).

El historial anterior no se ha reescrito. Los borradores de memoria y presentación describían una aplicación de datos sintéticos y deben actualizarse para la entrega de V4. No son entregables definitivos.
