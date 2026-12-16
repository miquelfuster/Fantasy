# Fantasy Optimizer

**Optimización matemática de un once de fútbol con presupuesto limitado**

Proyecto grupal de Estructura de Datos y Algoritmos II · Grado en Ingeniería Matemática · UAX · Curso 2026/27

> **Versión 4.0 · Fantasy Optimizer.** Cuatro espacios: Mi equipo, Optimizador, Mercado y Análisis algorítmico. Catálogo real de LaLiga Fantasy, sin datos ficticios en la aplicación.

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

El antiguo programa se conserva como `academic_app.py` para pruebas internas y reproducción de experimentos históricos, pero no se enlaza desde la web principal. **Análisis algorítmico** usa muestras del catálogo real. El resto de este README documenta la arquitectura y los experimentos originales del laboratorio.

## Novedades v3.0

- **Mi equipo:** límite de ventas, suplentes protegidos fuera del once, precios personalizados positivos de compra y venta, importación/exportación JSON de la plantilla y guardado automático local opcional. En instalaciones compartidas no activar el guardado local: el archivo está en el servidor, no en el navegador. Se puede recuperar la copia local desde el menú.
- El precio de oportunidad de conservar un titular es el ingreso que se renuncia a obtener al venderlo. El presupuesto equivalente es el saldo más los ingresos de venta potenciales de los jugadores no protegidos como suplentes. El saldo final se comprueba con los precios personalizados, nunca con el valor de mercado si se ha introducido una oferta distinta.
- El máximo de ventas impone una cuota mínima de jugadores iniciales que deben permanecer como titulares. Si el resultado de la búsqueda ordinaria no satisface esta cuota, se aplica una programación dinámica de fronteras de Pareto que distingue posición, cuota y número de jugadores conservados. Las fronteras se podan únicamente dentro de clases equivalentes. En caso de interrupción, se devuelve una solución factible con una cota superior si está disponible.
- El usuario puede comparar los campos antes y después, distinguir fichajes, consultar el saldo y calcular una alternativa excluyendo un fichaje que no pueda realizar.
- **Fuerza bruta:** ahora enumera el producto de las combinaciones de cada posición. No explora equipos con cuotas inválidas; el límite de un millón de candidatos se aplica a ese producto. Sigue siendo exhaustiva y combinatoria. Los resultados experimentales históricos no corresponden a esta nueva implementación.
- **Análisis:** comparación de cinco métodos y escalabilidad sobre muestras reproducibles del catálogo real, con estados, tiempos, nodos y podas (si el método las contabiliza).
- **Estimaciones:** mantiene el modelo 60/40 y añade una forma reciente ponderada. La validación temporal compara tres predictores de historial reciente utilizando exclusivamente jornadas anteriores; no valida el modelo de temporada completo ni permite inferir probabilidad de titularidad. No inventa datos ausentes.
- No se realizan compras ni ventas reales. Los precios introducidos son escenarios; no se garantiza que una operación pueda ejecutarse a esos importes.

## Matchday Studio (v3.1)

- **Mi equipo:** el botón Generar equipo aleatorio selecciona un once de la base de datos real con posiciones válidas y saldo simulado uniforme entre 5 y 35 M€. Muestra la semilla para reproducir el escenario. No modifica la cuenta Fantasy y suspende el guardado local; Volver a mi plantilla anterior restaura jugadores, saldo y registros pendientes. La plantilla de práctica no es una plantilla real del usuario.
- **Mercado:** reúne el antiguo catálogo de Jugadores y la búsqueda de fichajes; permite consultar todos los registros, ordenar por puntos, precio o rentabilidad, filtrar y comparar jugadores.
- **Análisis algorítmico:** muestra un marcador con puntuación, estado y tiempo total por método. El presupuesto automático es el punto medio entre el once más barato y el de mayor puntuación sin límite. La muestra por posiciones es reproducible (semilla 42) y el número de combinaciones se calcula como producto de coeficientes binomiales. Las cotas cruzadas permiten comprobar los certificados de optimalidad. Los detalles técnicos y CSV permanecen disponibles.
- **Identidad visual:** estética de dossier deportivo, pizarra táctica y marcador, con azul pizarra, dorado y tipografía de datos. No utiliza fotografías de terceros.
- Los resultados de prueba varían con los datos, el escenario y el equipo donde se ejecutan. Los límites temporales siguen siendo necesarios para búsquedas combinatorias.

## Índice

1. [Qué vamos a construir](#1-qué-vamos-a-construir)
2. [Reglas y alcance](#2-reglas-y-alcance)
3. [Modelo matemático](#3-modelo-matemático)
4. [Algoritmos](#4-algoritmos)
5. [Datos y generación de escenarios](#5-datos-y-generación-de-escenarios)
6. [Arquitectura y contratos compartidos](#6-arquitectura-y-contratos-compartidos)
7. [Interfaz de usuario](#7-interfaz-de-usuario)
8. [Instalación y ejecución](#8-instalación-y-ejecución)
9. [Pruebas de corrección](#9-pruebas-de-corrección)
10. [Experimentos y análisis de eficiencia](#10-experimentos-y-análisis-de-eficiencia)
11. [Reparto de trabajo y orden de implementación](#11-reparto-de-trabajo-y-orden-de-implementación)
12. [Colaboración en GitHub](#12-colaboración-en-github)
13. [Entrega y presentación](#13-entrega-y-presentación)
14. [Criterios de finalización](#14-criterios-de-finalización)

## 1. Qué vamos a construir

Fantasy Optimizer será una aplicación interactiva en Python que permita construir automáticamente el mejor once de fútbol posible a partir de un catálogo de jugadores, un presupuesto y una formación táctica.

Cada jugador tendrá un precio, una posición y una puntuación esperada. El sistema selecciona una combinación que respete las restricciones y trate de maximizar la puntuación conjunta. El problema no consiste en escoger simplemente los once jugadores con más puntos: puede que sean demasiado caros o que no ocupen las posiciones adecuadas.

El usuario puede:

- Elegir el presupuesto y la formación.
- Consultar el catálogo y seleccionar el método de optimización.
- Generar un once y visualizarlo sobre un campo de fútbol.
- Consultar el coste total, presupuesto restante, puntos, tiempo de ejecución y estado del resultado.
- Comparar Greedy, fuerza bruta, Backtracking y Branch and Bound sobre la misma instancia.
- Observar cómo cambia la calidad de la solución y el esfuerzo computacional al aumentar el número de candidatos.

**Pregunta de investigación:** ¿cuánto trabajo de búsqueda podemos evitar mediante podas de factibilidad y cotas de optimalidad, y qué sacrificio de calidad supone elegir una heurística rápida?

La prioridad académica es implementar, entender, justificar y evaluar los algoritmos vistos en clase. La interfaz sirve para mostrar sus resultados; no debe sustituir el análisis matemático.

## 2. Reglas y alcance

### Versión mínima obligatoria (MVP)

| Parámetro | Regla |
| --- | --- |
| Presupuesto | 100 M€ por defecto; configurable |
| Jugadores | Exactamente 11 distintos, sin suplentes |
| Posiciones | POR, DEF, MED, DEL; una única posición por jugador |
| Formación 4-3-3 | 1 POR, 4 DEF, 3 MED, 3 DEL |
| Formación 4-4-2 | 1 POR, 4 DEF, 4 MED, 2 DEL |
| Formación 3-5-2 | 1 POR, 3 DEF, 5 MED, 2 DEL |
| Precio | Entero positivo en unidades de 0,1 M€ |
| Puntos | Entero no negativo; puntuación sintética |
| Club | Campo informativo; sin límite de jugadores por club |
| Datos | Sintéticos, reproducibles y sin dependencia de APIs |
| Objetivo | Maximizar la suma de puntos, sin exceder el presupuesto |

No hay obligación de gastar todo el presupuesto. Si dos equipos tienen la misma puntuación máxima, cualquiera es óptimo; no se exige minimizar el coste como segundo objetivo. Cada algoritmo utilizará desempates deterministas en sus ordenaciones.

El núcleo también admitirá cuotas pequeñas que no sumen once, para poder probar casos a mano. Solo la interfaz de fútbol exigirá once jugadores.

**Fuera del MVP:** fichajes en tiempo real, predicción de puntos, lesiones, capitanes, suplentes, usuarios, bases de datos remotas, ligas privadas, límites por club y despliegue web. Si sobra tiempo se pueden estudiar, pero no se incorporarán antes de que el núcleo y las pruebas funcionen. Una nueva restricción obliga a revisar todos los algoritmos, especialmente la comprobación de factibilidad de Greedy.

El catálogo principal contiene 500 candidatos; los experimentos utilizan tamaños entre 20 y 200 (500 es una extensión opcional). Esto no significa que los algoritmos exactos tengan que demostrar el óptimo en cinco segundos para todas las entradas. El programa debe informar con honestidad cuando la búsqueda se interrumpe.

## 3. Modelo matemático

Para cada jugador i:

- c_i: precio positivo.
- p_i: puntos esperados no negativos.
- x_i: variable binaria; vale 1 si se selecciona y 0 en otro caso.
- B: presupuesto.
- I_r: conjunto de jugadores de la posición r.
- k_r: número de plazas exigidas para esa posición.

Función objetivo:

$$
\max \sum_{i=1}^{n} p_i x_i
$$

Restricciones:

$$
\sum_{i=1}^{n} c_i x_i \le B
$$

$$
\sum_{i\in I_r} x_i = k_r \quad \forall r\in\{POR,DEF,MED,DEL\}
$$

$$
x_i\in\{0,1\}
$$

Las cuotas implican que la suma de jugadores seleccionados sea 11 cuando se usa una formación de fútbol. Es una variante de mochila 0/1 con cuotas exactas por posición. Si permitimos variar el tamaño del equipo, el problema general incluye la mochila de cardinalidad fija y es combinatorio; no debemos afirmar que el caso de exactamente once jugadores sea NP-difícil sin justificarlo.

### Comprobación inicial de factibilidad

Para cada posición, seleccionar los k_r jugadores más baratos. Si faltan jugadores en alguna posición, no existe solución. Si la suma de esos precios mínimos supera B, tampoco existe solución. En cualquier otro caso, esa plantilla mínima ya es una solución factible. Esta comprobación es necesaria y suficiente bajo las reglas del MVP y se compartirá entre los cuatro métodos.

### Por qué no basta la fuerza bruta

Antes de imponer cuotas o presupuesto, elegir 11 jugadores de n candidatos implica evaluar hasta C(n,11) combinaciones. Para n = 100 existen 141.629.804.643.600 combinaciones. Las cuotas reducen el número de combinaciones válidas, pero explorar todas puede seguir siendo impracticable. Por ello compararemos métodos de búsqueda y poda.

## 4. Algoritmos

### 4.0 Reglas comunes

Los cuatro métodos deben resolver exactamente el modelo anterior. Reciben el mismo objeto Problem, no modifican la entrada y devuelven un Result común. No pueden importar Streamlit ni cargar archivos por su cuenta. La lógica de selección se implementará en Python; no se utilizará un solver externo para sustituir los algoritmos que debemos estudiar. Se permiten estructuras y herramientas estándar como itertools y dataclasses.

Los métodos tienen un límite de tiempo cooperativo. Deben comprobarlo durante la búsqueda y el preprocesamiento; una pequeña operación indivisible puede terminar después del límite. El tiempo incluye la preparación propia del algoritmo, incluida la solución inicial de B&B, pero no la lectura del CSV ni el dibujo de la interfaz.

### 4.1 Fuerza bruta — referencia exacta

**Archivo:** `algorithms/brute_force.py`

Enumerar todas las combinaciones de tamaño k (k = suma de cuotas), comprobar si cumplen presupuesto y posiciones, y guardar la de mayor puntuación.

```text
mejor = ninguna
para cada combinación de k jugadores:
    comprobar límite temporal
    si cumple todas las restricciones:
        si mejora los puntos de mejor:
            mejor = combinación
si terminó la enumeración:
    devolver óptimo o inviabilidad
si se interrumpió:
    devolver timeout y mejor equipo encontrado, si existe
```

Usar itertools.combinations sin materializar todas las combinaciones. No detenerse en la primera solución factible. La finalidad es obtener una referencia fiable en casos pequeños y evidenciar el crecimiento del coste.

### 4.2 Greedy — heurística de referencia

**Archivo:** `algorithms/greedy.py`

Ordenar los jugadores por puntos/precio descendente, con desempate por ID ascendente. Para evitar errores en empates se puede comparar razones mediante productos cruzados o Fraction de la biblioteca estándar.

Una versión ingenua que selecciona a cualquiera que quepa en el presupuesto puede quedarse sin dinero para completar el equipo. La versión obligatoria añade una comprobación de completitud:

1. Comprobar la factibilidad inicial.
2. Recorrer la lista ordenada.
3. Si no queda plaza de la posición o el jugador supera el saldo, descartarlo.
4. Si encaja, calcular el coste mínimo para cubrir las plazas restantes usando solo los candidatos que todavía no se han procesado.
5. Aceptar únicamente si las plazas restantes se pueden cubrir con el saldo que quedaría después de aceptarlo; si no, descartar.
6. Finalizar cuando todas las plazas estén cubiertas.

La comprobación mantiene el invariante de que existe una extensión factible entre los candidatos restantes. Si incluir al jugador no admite extensión, cualquier extensión factible que existiera antes necesariamente lo excluye. Así Greedy encuentra una plantilla factible cuando existe y termina sin interrupciones, pero **no garantiza maximizar los puntos**.

La comprobación de completitud consulta una tabla de coste mínimo por sufijo, posición y cuota. Precalcularla cuesta O(nk), donde k es el tamaño de la plantilla; cada candidato se evalúa en O(1) al haber cuatro posiciones. Se conserva exactamente el criterio de selección por ratio.

Un Greedy que termina con equipo devolverá feasible, no optimal, aunque por casualidad coincida con el resultado exacto.

### 4.3 Backtracking — poda de factibilidad

**Archivo:** `algorithms/backtracking.py`

Ordenar por puntos descendentes e ID ascendente. Recorrer un árbol de decisiones binarias: incluir o excluir al siguiente jugador. Mantener el índice, el equipo parcial, el coste, los puntos y las cuotas pendientes.

Podar en cuanto:

- El coste supera el presupuesto.
- Una posición queda sobreocupada.
- No hay suficientes candidatos restantes de alguna posición.
- El coste mínimo de completar las cuotas supera el saldo (tabla por sufijo, posición y cuota, compartida con B&B).

Se precalcula el coste mínimo para seleccionar cada número de plazas pendientes por posición y sufijo; una cuota imposible se representa mediante None. Consultar las cuatro posiciones por nodo cuesta O(1).

Al encontrar una plantilla completa, actualizar la mejor conocida y seguir buscando. No añadir una cota sobre los puntos en este método: esa es la diferencia principal con B&B.

```text
explorar(i, equipo, coste, puntos, cuotas_pendientes):
    comprobar tiempo y contar nodo
    si no se puede completar el estado: podar y retornar
    si todas las cuotas están cubiertas:
        actualizar mejor si corresponde
        retornar
    si quedan candidatos:
        explorar incluyendo jugador i
        deshacer inclusión
        explorar excluyendo jugador i
```

La implementación utiliza una pila DFS explícita de estados y tuplas inmutables de jugadores seleccionados (máximo k), evitando el límite de recursión de Python. No se copia el catálogo. Las ramas de inclusión con cuota llena no se generan; las podas contabilizadas corresponden a estados efectivamente explorados.

### 4.4 Branch and Bound — algoritmo principal

**Archivo:** `algorithms/branch_and_bound.py`

Comparte las podas de factibilidad de Backtracking; además utiliza cotas superiores, un orden de candidatos basado en la relajación del presupuesto y dominancia entre estados. Se compara el rendimiento de las implementaciones completas, no únicamente el efecto aislado de una poda.

**Incumbente:** comienza con la plantilla de coste mínimo factible. Se intenta mejorar con Greedy, con los equipos de la relajación y mediante intercambios locales dentro de una posición. Todas estas operaciones consumen el mismo límite de tiempo del método.

**Cota obligatoria U_pos:** sumar los puntos ya seleccionados y, para cada posición, los mejores puntos de los jugadores restantes hasta cubrir sus plazas pendientes, ignorando el presupuesto.

$$
U_{pos}=P_{actual}+\sum_r \operatorname{TopSum}_{q_r}(I_r\cap R)
$$

Aquí q_r son las plazas pendientes y R los jugadores no procesados. Dado que la cota ignora una restricción (presupuesto), cualquier solución factible de esa rama tendrá como máximo esos puntos. Esta cota corresponde al multiplicador cero de la tabla de sufijos descrita a continuación.

Ejemplo: el equipo parcial tiene 60 puntos, falta un portero y dos defensas. Los mejores puntos restantes son 12 para porteros y 20, 17 para defensas. La cota es 60 + 12 + 20 + 17 = 109. Si la mejor plantilla encontrada ya tiene 112 puntos, podemos descartar esa rama sin perder una solución mejor.

```mermaid
flowchart TD
    A["Estado parcial"] --> B{"¿Factible y completable?"}
    B -->|No| C["Poda de factibilidad"]
    B -->|Sí| D{"¿Equipo completo?"}
    D -->|Sí| E["Actualizar incumbente si mejora"]
    D -->|No| F["Calcular cota superior"]
    F --> G{"¿Cota <= mejor puntuación?"}
    G -->|Sí| H["Poda por cota"]
    G -->|No| I["Explorar inclusión y exclusión"]
    I --> A
```

La poda por cota solo se aplica cuando existe una incumbente factible. Si la cota es igual a su puntuación, también podemos podar porque no buscamos todos los empates. Si termina la búsqueda, la incumbente es óptima. Si hay timeout, es únicamente la mejor solución conocida, no un óptimo demostrado.

**Cota que incorpora el presupuesto (relajación lagrangiana):** para cada multiplicador no negativo m/S, con S = 10^9, cualquier extensión factible con saldo B_r cumple

$$
P_{final} \le P_{actual}+\left\lfloor\frac{m B_r+\sum_r \operatorname{TopSum}_{q_r}(S p_i-m c_i)}{S}\right\rfloor.
$$

La suma selecciona los mejores valores ajustados por posición entre los jugadores restantes, sin exigir presupuesto en esa selección. La desigualdad es válida porque el coste de una extensión factible es como máximo B_r y m es no negativo. Los puntos son enteros, por lo que redondear hacia abajo es seguro; no se usan flotantes en las cotas.

Se eligen hasta siete multiplicadores mediante una búsqueda acotada en la raíz y se precalculan las mejores sumas por sufijo, posición y cuota mediante la recurrencia 0/1 de programación dinámica. En cada nodo se toma el mínimo de las cotas. Si el mismo sufijo, coste y cuotas ya se alcanzaron con igual o mayor puntuación, se descarta el estado dominado. El mapa de dominancia tiene un máximo de 100.000 entradas para acotar la memoria.

La cota de los estados abiertos y la incumbente permiten devolver un intervalo certificado incluso durante un timeout. Si ambas coinciden, la solución es óptima. Una cota no es una puntuación alcanzada: nunca debe presentarse como tal.

### 4.5 Complejidad esperada

Sea n el número de candidatos y k la suma de cuotas. El análisis corresponde a la implementación actual; L representa el número de multiplicadores (máximo 7) y D el límite del mapa de dominancia (100.000).

| Método | Tiempo, cota superior de peor caso | Espacio auxiliar | Garantía si termina |
| --- | --- | --- | --- |
| Fuerza bruta | O(k · C(n,k) + n log n) | O(n+k) | Óptimo |
| Greedy con completitud | O(nk + n log n) | O(nk+n) | Factible, no necesariamente óptimo |
| Backtracking | O(k · 2^n + nk + n log n) | O(nk+n) | Óptimo |
| Branch and Bound | O((k+L) · 2^n + Lnk + n log n), con operaciones aritméticas de coste unitario | O(Lnk + nk + D) | Óptimo |

Las cotas incluyen las tablas de sufijos, la inicialización Greedy O(nk + n log n) y las mejoras locales de número acotado de iteraciones. El orden de candidatos de B&B usa los valores ajustados por el multiplicador elegido. Para k y L fijos, y con el límite fijo del mapa de dominancia, el espacio auxiliar crece linealmente con n. El árbol binario es una cota general y puede ser muy holgada cuando k está fijado en once y se poda al completar cuotas. La fuerza bruta con k fijo tiene crecimiento polinómico de grado k en n, pero cuando k varía puede ser exponencial. Las podas no garantizan por sí solas un cambio de clase de complejidad: su ventaja se medirá experimentalmente.

## 5. Datos y generación de escenarios

**Archivos:** `data/players.csv`, `data/demo_small.csv`, `data/generate_players.py`.

Formato CSV UTF-8, separador coma y cabecera obligatoria:

```csv
id,name,position,club,price_units,points
1,Portero A,POR,Club Azul,80,120
2,Defensa A,DEF,Club Rojo,70,105
3,Centrocampista A,MED,Club Azul,125,155
4,Delantero A,DEL,Club Verde,180,210
```

Los cuatro registros anteriores solo ilustran el formato, no permiten construir un once.

| Campo | Tipo y validación |
| --- | --- |
| id | entero positivo y único |
| name | texto no vacío |
| position | POR, DEF, MED o DEL |
| club | texto no vacío |
| price_units | entero estrictamente positivo; 10 unidades = 1 M€ |
| points | entero >= 0 |

El presupuesto interno usa esas mismas unidades: 100 M€ = 1000. No usar float para comprobar restricciones monetarias. La interfaz mostrará los importes en M€ con un decimal. No se modificarán los precios o puntos durante una comparación.

### Generador reproducible

Implementar `generate_players(n: int, seed: int) -> list[Player]`, con random.Random(seed), IDs únicos y cuatro posiciones. Para n >= 18, asegurar al menos 1 POR, 4 DEF, 5 MED y 3 DEL (suficiente para las tres formaciones; las otras plazas se distribuyen entre posiciones). Rellenar el resto aproximadamente con proporciones 15%, 30%, 30%, 25%. Para n menor, repartir de manera determinista sin garantizar las tres formaciones. Evitar depender del estado global de random.

Datos sintéticos implementados por el equipo:

- Precio según posición y categoría: POR 0,5–9,5 M€, DEF 0,5–14,5 M€, MED 0,6–21,5 M€, DEL 0,7–25,0 M€.
- Puntos enteros entre 0 y 230, con correlación y perfiles de revelación o bajo rendimiento.
- Nombres y clubes ficticios (Club Azul, Club Rojo, Club Verde).
- Catálogo principal publicado: 500 jugadores (instantánea conservada de la aportación original). El generador usa semilla 42 al regenerarlo en adelante; esa semilla no reconstruye necesariamente la instantánea original, creada sin semilla fija.
- Catálogo pequeño: 20 jugadores, semilla 42. Para benchmarks se generan instancias separadas con semillas explícitas.

Ambos CSV publicados contienen suficientes jugadores y permiten las tres formaciones con 100 M€. El generador no representa una temporada real ni predice resultados deportivos.

## 6. Arquitectura y contratos compartidos

### 6.1 Estructura prevista

```text
Fantasy/
├── README.md
├── .gitignore
├── requirements.txt
├── app.py
├── models.py
├── data_loader.py
├── algorithms/
│   ├── __init__.py
│   ├── common.py
│   ├── brute_force.py
│   ├── greedy.py
│   ├── backtracking.py
│   └── branch_and_bound.py
├── data/
│   ├── __init__.py
│   ├── players.csv
│   ├── demo_small.csv
│   └── generate_players.py
├── tests/
│   ├── test_models.py
│   ├── test_algorithms.py
│   └── test_data.py
├── benchmarks/
│   ├── __init__.py
│   ├── run_benchmarks.py
│   └── results.csv
└── docs/
    ├── memoria.md              # borrador, pendiente de resultados definitivos
    └── .gitkeep
```

La estructura base incluye también ui/styles.css, .streamlit/config.toml, algorithms/_runtime.py, algorithms/_search.py y tests/test_ui.py. Los archivos finales de docs/ se completan tras validar los resultados. No crear un segundo directorio Fantasy dentro del repositorio local.

### 6.2 Dependencias entre módulos

```mermaid
flowchart TD
    M["models.py"] --> D["data_loader.py / generador"]
    M --> C["algorithms/common.py"]
    C --> G["Greedy"]
    C --> F["Fuerza bruta"]
    C --> T["Backtracking"]
    C --> B["Branch and Bound"]
    G --> B
    D --> A["app.py"]
    G --> A
    F --> A
    T --> A
    B --> A
    A -. "sin dependencia inversa" .-> M
    G --> E["Tests y benchmarks"]
    F --> E
    T --> E
    B --> E
```

Las flechas representan disponibilidad de datos o funciones para el módulo consumidor. Los algoritmos nunca importarán app.py. Los benchmarks y tests llamarán directamente al núcleo sin abrir la aplicación.

### 6.3 Modelos en Python

El responsable de arquitectura creará primero `models.py`. Este contrato es la referencia común; cualquier modificación se acuerda mediante una Pull Request antes de que los demás dependan de ella.

```python
from dataclasses import dataclass

POSITIONS = ("POR", "DEF", "MED", "DEL")

FORMATIONS = {
    "4-3-3": {"POR": 1, "DEF": 4, "MED": 3, "DEL": 3},
    "4-4-2": {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
    "3-5-2": {"POR": 1, "DEF": 3, "MED": 5, "DEL": 2},
}

@dataclass(frozen=True)
class Player:
    id: int
    name: str
    position: str
    club: str
    price_units: int
    points: int

@dataclass
class Problem:
    players: list[Player]
    budget: int
    quotas: dict[str, int]

@dataclass
class Result:
    status: str
    players: list[Player] | None
    total_cost: int | None
    total_points: int | None
    elapsed_seconds: float
    nodes_explored: int | None = None
    nodes_pruned: int | None = None
    pruned_feasibility: int | None = None
    pruned_bound: int | None = None
    upper_bound: int | None = None  # cota superior certificada (B&B)
```

Los algoritmos tratarán Problem y sus listas/diccionarios como solo lectura, aunque Python no impida mutarlos. La interfaz copiará las cuotas al crear cada instancia.

### 6.4 Firma obligatoria de los cuatro algoritmos

```python
from models import Problem, Result

def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    ...
```

| status | Significado |
| --- | --- |
| optimal | Existe equipo y se ha demostrado que maximiza los puntos |
| feasible | Existe equipo válido, pero el método no garantiza que sea óptimo |
| infeasible | Se ha demostrado que no existe ninguna plantilla válida |
| timeout | Se interrumpió la búsqueda; puede existir o no un equipo válido encontrado |

Si no existe equipo devuelto, players, total_cost y total_points serán None. Si hay equipo, el resultado contendrá los jugadores originales (ordenados por ID ascendente), coste y puntos calculados de esa misma lista. El resultado timeout con equipo no es equivalente a optimal. Un timeout sin equipo tampoco es prueba de inviabilidad. upper_bound es opcional: cuando existe, garantiza que el óptimo no supera ese valor; para un óptimo certificado de B&B coincide con los puntos.

Contadores:

- Fuerza bruta: nodes_explored es el número de combinaciones completas evaluadas; contadores de poda None.
- Greedy: todos los contadores de nodos y podas son None.
- Backtracking y B&B: nodes_explored cuenta cada entrada al procedimiento de búsqueda, incluida la raíz y los estados que se podan; si se detecta timeout antes de procesar un estado, no se cuenta. nodes_pruned cuenta los estados descartados por una condición de poda; nodes_pruned = pruned_feasibility + pruned_bound. Backtracking tendrá pruned_bound = 0. No sumar los pasos de preprocesamiento ni de mejora de incumbente a estos contadores, pero sí su tiempo. pruned_bound incluye la dominancia en B&B.
- Si la factibilidad inicial demuestra inviabilidad antes de la búsqueda, los contadores aplicables valen 0.

### 6.5 Funciones auxiliares acordadas

| Módulo | Firma | Responsabilidad |
| --- | --- | --- |
| models.py | validate_problem(problem) -> None | Validar tipos, IDs, precios, puntos, posiciones, cuotas y presupuesto |
| models.py | validate_solution(problem, players) -> bool | Comprobar pertenencia al catálogo, identidad, unicidad, cuotas y presupuesto |
| algorithms/common.py | minimum_cost_team(problem) -> list[Player] or None | Construir el equipo mínimo por precio o devolver None si es imposible |
| algorithms/common.py | build_result(problem, status, players, elapsed_seconds, ...) -> Result | Construir métricas y resultado coherente |
| data_loader.py | load_players(path) -> list[Player] | Leer y validar el CSV; lanzar ValueError ante filas inválidas |
| data/generate_players.py | generate_players(n, seed) -> list[Player] | Crear datos sintéticos reproducibles |

validate_problem debe aceptar un catálogo vacío, un presupuesto cero o cuotas con jugadores insuficientes como problemas bien formados pero potencialmente inviables. Rechazará datos estructuralmente inválidos con ValueError: cuotas incompletas o con claves desconocidas, cuotas negativas o no enteras, presupuesto negativo o no entero, IDs duplicados, posiciones inválidas, precio no positivo y puntos negativos. Rechazar bool como entero de entrada. Exigir suma de cuotas positiva. El time_limit debe ser finito y no negativo; 0 solicita interrupción inmediata tras la validación. Estas reglas se aplican de forma idéntica a todos los métodos.

minimum_cost_team ordena por (precio, ID) dentro de cada posición, selecciona las cuotas y comprueba el coste global. Devuelve jugadores originales o None. No confundir None con errores de entrada: estos últimos son ValueError.

build_result calculará el coste y puntos a partir de la lista, y podrá verificar su validez. El responsable de arquitectura fijará los argumentos keyword de los contadores conforme a Result. El tiempo se mide con time.perf_counter(), usando una fecha límite monotónica.

## 7. Interfaz de usuario

Tecnología propuesta: **Streamlit**, con Matplotlib para dibujar el campo y gráficos si es necesario. Debe ejecutarse localmente desde Python, sin servidor externo ni cuentas.

### Pantalla principal

- Selector de catálogo de 20, 50, 100, 200 o 500 jugadores; los intermedios se generan con semilla 42. También se puede subir un CSV propio (UTF-8, hasta 2 MB y 2.000 jugadores; números hasta 10^12, nombres y clubes hasta 120 caracteres). No se escribe al repositorio ni se utiliza una API externa.
- Presupuesto en M€ con paso 0,1; formación táctica y algoritmo.
- Botón Optimizar: ejecutar solo al pulsarlo, no con cada modificación de un control.
- Campo con los jugadores distribuidos en filas de acuerdo con su posición. Mostrar nombre, precio y puntos; no confundir la posición con una predicción de alineación real.
- Métricas: puntos totales, coste, saldo, tiempo en ms y estado.
- Tabla de jugadores seleccionados con su club, exportación CSV, filtros de catálogo y diagnóstico de búsqueda. Branch and Bound es el método predeterminado.
- Coste mínimo factible, aviso de presupuesto insuficiente y cota superior certificada cuando está disponible.
- Exploración de las tres formaciones: identifica la mejor encontrada y solo la declara certificada si todas las demás están acotadas por su puntuación.

### Comparador

Un botón separado ejecutará los métodos sobre la misma instancia. Por defecto usar un catálogo pequeño. Mostrar una tabla con método, estado, coste, puntos, tiempo y nodos/podas cuando proceda. Los métodos exactos tendrán un límite configurable (5 segundos por método por defecto); no bloquear indefinidamente la aplicación. Avisar antes de ejecutar una fuerza bruta grande u omitirla con indicación explícita de que no se ejecutó. No presentar esa omisión como un timeout medido.

Mostrar gráficas de puntuación y tiempo con los datos obtenidos. La sección de análisis de presupuesto ejecuta hasta cinco instancias con la misma formación y catálogo, mostrando estados, puntuaciones y cotas. Las exportaciones de comparaciones incluyen el contexto del escenario para poder interpretarlas posteriormente. Una brecha respecto al óptimo solo se mostrará cuando un método exacto lo haya demostrado en esa misma instancia. Si no hay solución o hay timeout, ofrecer un mensaje comprensible y conservar la configuración. No almacenar una solución antigua como si fuera el resultado de una entrada distinta.

## 8. Instalación y ejecución

### Requisitos

- Python 3.11 o 3.12 como base común.
- Git y un editor (VS Code recomendado).
- Cuenta de GitHub con invitación de colaborador aceptada para subir ramas.

Repositorio público: https://github.com/miquelfuster/Fantasy

Si todavía no tienes copia local:

```bash
git clone https://github.com/miquelfuster/Fantasy.git
cd Fantasy
```

Si ya tienes una carpeta vacía llamada fantasy, abre una terminal dentro de ella y ejecuta en su lugar:

```bash
git clone https://github.com/miquelfuster/Fantasy.git .
```

El punto final es importante: clona en la carpeta actual, no crea otra dentro. Si ya hay un repositorio Git local, comprobar primero git status y git remote -v; no volver a clonar encima. No borrar archivos ni la carpeta .git para resolver un conflicto sin revisarlo.

Crear el entorno virtual desde la raíz:

```bash
python -m venv .venv
```

Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Si PowerShell impide activar scripts, usar directamente .\.venv\Scripts\python.exe en los comandos Python sin cambiar las políticas del sistema.

Una vez implementados requirements.txt y los módulos correspondientes:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
python -m pytest -q
python -m benchmarks.run_benchmarks
```

requirements.txt incluirá Streamlit, Matplotlib (si se usa) y pytest, con versiones probadas por el grupo. El núcleo solo requiere biblioteca estándar. No subir .venv, __pycache__, .pytest_cache, archivos .env ni credenciales.

Los comandos anteriores corresponden a la implementación actual. El benchmark por defecto ejecuta un conjunto reducido; para el protocolo completo usar python -m benchmarks.run_benchmarks --full. Cada ejecución registra datos reales y genera un CSV, no resultados simulados.

## 9. Pruebas de corrección

Usar pytest. Las pruebas deben llamar a los algoritmos, no a Streamlit. Cada integrante debe añadir pruebas a su módulo y el responsable de evaluación hará pruebas cruzadas.

### Caso A: Greedy no es óptimo

Cuotas de prueba: POR=1, DEF=0, MED=0, DEL=1. Presupuesto = 8 unidades.

| ID | Jugador | Posición | Precio | Puntos | Puntos/precio |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | A | POR | 2 | 6 | 3 |
| 2 | B | POR | 6 | 14 | 2,333... |
| 3 | C | DEL | 2 | 2 | 1 |
| 4 | D | DEL | 6 | 9 | 1,5 |

Combinaciones válidas: A+C (coste 4, puntos 8), A+D (coste 8, puntos 15), B+C (coste 8, puntos 16). B+D cuesta 12 y es inválida.

Resultado esperado:

| Método | Selección | Coste | Puntos | Estado |
| --- | --- | ---: | ---: | --- |
| Greedy | A+D | 8 | 15 | feasible |
| Fuerza bruta | B+C | 8 | 16 | optimal |
| Backtracking | B+C | 8 | 16 | optimal |
| Branch and Bound | B+C | 8 | 16 | optimal |

Brecha de Greedy = 100 × (16−15)/16 = 6,25%. Este caso debe formar parte de los tests y de la demostración académica.

### Caso B: un Greedy ingenuo no logra completar

Cuotas POR=1, DEF=0, MED=0, DEL=1; presupuesto 8. Portero A: coste 7, puntos 70; portero B: coste 3, puntos 9; delantero C: coste 5, puntos 10.

A es el primero por ratio, pero comprarlo dejaría solo una unidad, insuficiente para C. El Greedy con comprobación debe descartarlo y devolver B+C, coste 8, puntos 19.

### Casos adicionales obligatorios

| Caso | Resultado esperado |
| --- | --- |
| Catálogo sin candidatos suficientes de una posición | infeasible |
| Presupuesto inferior al coste mínimo | infeasible |
| Presupuesto exactamente igual al coste del equipo | Válido |
| Todos los puntos iguales a cero | Exactos optimal con puntos 0 |
| Dos equipos óptimos empatados | Cualquiera de los óptimos, sin exigir IDs concretos |
| ID duplicado, precio inválido, posición desconocida | ValueError |
| Cuotas negativas, incompletas o presupuesto negativo | ValueError |
| Catálogo vacío con cuotas positivas | infeasible |
| Límite temporal cero en problema válido | timeout sin equipo |
| Resultado con jugadores duplicados o ajenos al catálogo | validate_solution devuelve False |
| Dos llamadas consecutivas sobre la misma entrada | Entrada sin modificaciones y misma solución si ambas terminan |
| CSV con cabecera errónea o dato no convertible | ValueError |
| Generador con misma semilla y tamaño | Mismos datos |

Añadir pruebas cruzadas en al menos 20 instancias pequeñas reproducibles: si la fuerza bruta termina y demuestra un óptimo, Backtracking y B&B deben obtener los mismos puntos. Greedy debe devolver un equipo válido o identificar inviabilidad, y nunca superar un óptimo demostrado. Comprobar también consistencia de totales y contadores. No exigir que todos los métodos devuelvan los mismos IDs cuando haya empate.

## 10. Experimentos y análisis de eficiencia

**Verificación histórica v0.3 (antes de acelerar Greedy):** [resultados anteriores](benchmarks/baseline-v02.csv) y [resultados optimizados](benchmarks/optimized.csv), [metadatos](benchmarks/optimized.metadata.txt). Ambos se ejecutaron en el mismo runner, con idénticos escenarios (20, 80, 200 y 500 jugadores, dos semillas, tres presupuestos y límite de 0,5 s). Cada versión tiene 96 registros, incluidos los casos de fuerza bruta omitidos. Branch and Bound en v0.3 certificó el óptimo en los 24 escenarios; para 500 jugadores, la mediana de ejecución fue de 10,530 ms. Los tiempos dependen de la máquina y de los datos. El registro corresponde al código `ddd5991`.


**Estudio histórico (v0.2, anterior a las cotas mejoradas):** [informe y conclusiones](benchmarks/report.md), [CSV histórico](benchmarks/study.csv) y [metadatos](benchmarks/study.metadata.txt). El estudio usa cinco tamaños, tres semillas, tres repeticiones y un límite de 0,5 s por método; el protocolo original de 5 s sigue disponible. El CSV results.csv es la salida de nuevas ejecuciones locales.

El trabajo académico debe comparar resultados reales, no solo mostrar una interfaz.

### Protocolo

1. Usar los mismos catálogos y presupuestos para todos los métodos en cada escenario.
2. Protocolo completo: 20, 40, 80, 120, 200 candidatos. Semillas: 42, 43 y 44. El modo rápido usa 20 y 40, semilla 42, una repetición y 0,5 s por método; permite comprobar el flujo sin una espera larga.
3. Formación principal 4-3-3. Incluir presupuestos ajustado, medio y holgado. Para cada entrada, calcular C_min (coste mínimo factible) y probar C_min, C_min + 20% de C_min redondeado hacia arriba, y max(C_min, 1000) como escenario adicional; si coinciden, deduplicar. Etiquetar presupuestos reales en unidades.
4. Tres repeticiones por instancia y método, en la misma máquina, misma versión de Python y sin incluir carga de CSV ni dibujo. Alternar el orden de ejecución si es posible.
5. Límite de tiempo inicial de 5 s por ejecución. Permitir ajustar en benchmarks, documentando el valor. No lanzar fuerza bruta si C(n,k) supera un umbral de 1.000.000 combinaciones; registrar skipped y no inventar tiempo.
6. Guardar observaciones individuales, calcular medianas y separar resultados completados de timeouts. Para cada conjunto de pruebas, informar de proporción de instancias resueltas y de óptimos demostrados.
7. Backtracking y B&B comparten las podas de factibilidad; la implementación mejorada de B&B también cambia el orden de búsqueda, añade dominancia y mejora su incumbente. Los tiempos incluyen toda la preparación. No atribuir todas las diferencias únicamente a las cotas.
8. Registrar sistema operativo, CPU, versión de Python, semilla, parámetros y commit usado.

Si el conjunto completo es demasiado costoso, ejecutar primero tamaños pequeños y ampliar según disponibilidad. Documentar cualquier reducción del protocolo, sin inventar mediciones.

### Métricas

- Calidad: puntos totales y coste de la plantilla.
- Tiempo de ejecución en milisegundos (perf_counter).
- Nodos explorados y podas, distinguiendo factibilidad y cota. No comparar directamente nodos de fuerza bruta con nodos recursivos, pues cuentan objetos distintos.
- Número y porcentaje de timeouts, resultados factibles y óptimos demostrados.
- Brecha de calidad respecto al óptimo probado:
  
  gap (%) = 100 × (puntos óptimos − puntos obtenidos) / puntos óptimos.

  Si el óptimo es 0 y los puntos son 0, la brecha es 0%. Si no se conoce el óptimo o no hay equipo, indicar N/D. La mejor solución observada no equivale automáticamente a un óptimo.
- Si se dispone de tiempo, medir memoria auxiliar mediante tracemalloc en una ejecución aparte, sin mezclar esa instrumentación con la medición principal de tiempo.

### Archivo de resultados

`benchmarks/results.csv`, una fila por ejecución:

```csv
n,seed,repetition,budget,formation,algorithm,time_limit_s,status,total_cost,total_points,elapsed_ms,nodes_explored,nodes_pruned,pruned_feasibility,pruned_bound
```

Dejar vacíos los campos no aplicables. skipped es un estado exclusivo del archivo de experimentos, no del Result de un algoritmo.

Gráficas previstas: tiempo frente a n (escala logarítmica si conviene), puntos o brecha por método y nodos de Backtracking frente a B&B. Indicar los timeouts de manera explícita; no representarlos como tiempos de solución completada. Conclusiones que debemos responder:

- ¿Cuándo compensa usar Greedy?
- ¿Cuánto reduce B&B la búsqueda frente a Backtracking?
- ¿En qué entradas cuesta más calcular la cota que el ahorro que proporciona?
- ¿Qué límites presenta el prototipo?

## 11. Reparto de trabajo y orden de implementación

Propuesta para tres integrantes. Los nombres y responsables concretos se acuerdan en el grupo. Cada responsable abre una rama y entrega código, pruebas y una explicación breve de su parte. Todos deben comprender los cuatro algoritmos para la defensa.

| Bloque | Responsable propuesto | Entregables |
| --- | --- | --- |
| A. Arquitectura e interfaz | Miquel | models.py, common.py, requirements.txt, .gitignore, app.py, integración y visualización |
| B. Algoritmos | Integrante 2 | brute_force.py, greedy.py, backtracking.py, branch_and_bound.py, explicación de complejidad y pruebas unitarias |
| C. Datos y evaluación | Integrante 3 | data_loader.py, generador y CSV, pruebas cruzadas, benchmarks, resultados y gráficos |

Si B tiene demasiado trabajo, dividirlo: A puede implementar fuerza bruta y C Greedy, mientras B se centra en Backtracking y B&B. La asignación final se registra como issues, no como una obligación unilateral.

### Fase 0 — Base compartida

- [x] Definir tema y objetivo.
- [x] Definir reglas, contratos, plan de pruebas y arquitectura inicial.
- [x] Publicar README en el repositorio.
- [ ] Invitar al equipo, acordar responsables y crear issues.
- [x] Implementar y revisar models.py, common.py y validaciones.
- [x] Crear .gitignore y requirements.txt.

### Fase 1 — Desarrollo en paralelo

- [x] A: prototipo de interfaz, usando resultados de prueba claramente etiquetados mientras el núcleo esté pendiente.
- [x] B: fuerza bruta y Greedy, después Backtracking y B&B.
- [x] C: cargar CSV, generar escenarios y crear tests independientes.
- [x] Revisar que todos usan las mismas firmas antes de integrar.

### Fase 2 — Integración

- [x] Comparar los algoritmos en el caso manual A y B.
- [x] Ejecutar pruebas cruzadas en casos aleatorios pequeños.
- [x] Conectar la interfaz al núcleo real y retirar resultados de prueba.
- [x] Ejecutar benchmarks y guardar resultados reproducibles.
- [x] Probar desde una copia limpia del repositorio.

### Fase 3 — Entrega

- [ ] Elaborar memoria, gráficas y presentación con resultados reales.
- [ ] Ensayar los cinco minutos y preparar preguntas.
- [ ] Generar ZIP final y comprobar acceso público al repositorio.

No esperar a que esté terminada la interfaz para comenzar los algoritmos. Los contratos anteriores permiten trabajar de forma independiente, y los tests son la herramienta de integración.

## 12. Colaboración en GitHub

Repositorio: https://github.com/miquelfuster/Fantasy

El propietario debe invitar a los integrantes desde Settings → Collaborators → Add people. Aceptar la invitación antes de intentar subir cambios. Un repositorio público permite leer el código, pero no concede permisos de escritura automáticamente.

### Ramas

- main: versión integrada y estable.
- feature/models: modelos y contratos.
- feature/algorithms: implementación algorítmica (o una rama por algoritmo).
- feature/data-tests: datos y pruebas.
- feature/ui: interfaz.
- feature/benchmarks: evaluación.

Crear ramas a partir de main actualizada; no trabajar todos en la misma rama. Los archivos comunes solo se cambian coordinadamente.

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/algorithms
```

Después de hacer cambios:

```bash
git status
git add algorithms/ tests/
git diff --cached
git commit -m "Implement greedy with feasibility checks"
git push -u origin feature/algorithms
```

Adaptar rama, rutas y mensaje a cada tarea. Si un directorio aún no existe, añadir únicamente los archivos realmente creados.

En GitHub abrir una Pull Request de la rama hacia main. Incluir:

- Qué resuelve el cambio y qué archivos afecta.
- Cómo probarlo y qué pruebas se ejecutaron.
- Limitaciones, decisiones o tareas pendientes.
- Capturas solo si afectan a la interfaz.

Otro integrante revisará los cambios y las pruebas antes de fusionar. Después actualizar main local con git pull --ff-only origin main. Para incorporar cambios de main a una rama existente, usar git merge origin/main tras git fetch, resolver conflictos cuidadosamente y volver a ejecutar tests. No usar push --force ni modificar directamente main salvo acuerdo expreso.

**Issues sugeridas:** implementar modelos y validaciones; fuerza bruta; Greedy; Backtracking; B&B; generador y CSV; pruebas cruzadas; interfaz; benchmarks; memoria y presentación. Cada issue debe tener responsable y criterio de aceptación.

### Convenciones

- Nombres de funciones y variables en inglés, documentación y comentarios explicativos en español.
- PEP 8, anotaciones de tipos y funciones pequeñas.
- Un commit por cambio lógico; mensajes descriptivos.
- No incorporar dependencias innecesarias.
- No subir contraseñas, tokens, datos personales, apuntes privados del profesor o archivos ajenos sin permiso: el repositorio es público.
- Antes de modificar un contrato común, avisar al grupo y actualizar código, tests y README en la misma PR.

## 13. Entrega y presentación

### Requisitos del enunciado

| Entregable | Contenido |
| --- | --- |
| Repositorio GitHub funcional | Público, código, datos, README, pruebas e instrucciones |
| Archivo ZIP | Todos los archivos necesarios del proyecto; excluir .git, entorno virtual, cachés y secretos |
| Documento explicativo | 1–3 páginas: proyecto, algoritmos, justificación y eficiencia |
| Presentación oral | Máximo 5 minutos + 5 minutos de preguntas |

La memoria no es este README: consulta [la memoria académica en Markdown](docs/memoria.md) y [el guion de la presentación](docs/presentacion.md). Completar los nombres del equipo y revisar los entregables antes de entregar.

### Guion propuesto de 5 minutos

| Tiempo | Contenido |
| --- | --- |
| 0:00–0:40 | Problema Fantasy y restricciones |
| 0:40–1:30 | Modelo matemático y estrategias comparadas |
| 1:30–2:30 | Explicar B&B, incumbente y ejemplo de poda |
| 2:30–3:35 | Demo: seleccionar formación, presupuesto y comparar resultados |
| 3:35–4:35 | Gráficas de eficiencia y calidad |
| 4:35–5:00 | Conclusión y límites |

Preparar una captura o resultados de respaldo por si falla la demo. Usar una instancia pequeña cuyo resultado exacto se haya verificado. Preguntas previsibles: ¿por qué Greedy puede fallar?, ¿cómo sabemos que la cota es válida?, ¿qué diferencia Backtracking y B&B?, ¿qué significa timeout?, ¿cuál es la complejidad?, ¿qué ocurre si el presupuesto no basta?

Referencias académicas de partida (consultar en el material de la asignatura, no publicar sus PDFs sin autorización): sesión 15, Backtracking; sesión 16, Branch and Bound; cuaderno EDA II de ejercicios autoresolubles, bloques de voraces, Backtracking y ramificación y poda; sesiones de análisis de algoritmos para Big-O y mediciones.

## 14. Criterios de finalización

El proyecto estará listo cuando:

- [ ] Una persona externa pueda clonar el repositorio, instalar dependencias y lanzar la app siguiendo el README.
- [x] Los cuatro algoritmos sean implementaciones propias y compartan contrato.
- [x] Toda plantilla devuelta cumpla cuotas, unicidad y presupuesto.
- [x] Los métodos exactos coincidan en los casos pequeños y Greedy muestre al menos un contraejemplo.
- [x] Los límites temporales se respeten de forma cooperativa y los estados sean honestos.
- [x] Las pruebas automatizadas pasen desde una copia limpia.
- [ ] La interfaz muestre correctamente el equipo y las métricas.
- [x] Los experimentos sean reproducibles y estén registrados sin cifras inventadas.
- [ ] La memoria de 1–3 páginas y el ZIP estén listos y el grupo pueda defender el trabajo en 5 minutos.
- [ ] Todos los integrantes hayan revisado y comprendido el código, las decisiones y las conclusiones.

**Siguiente paso del equipo:** revisar los resultados, comprobar la aplicación visualmente en los ordenadores del grupo, completar la autoría de los documentos y ensayar la defensa.

