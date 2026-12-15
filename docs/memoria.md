# Fantasy Optimizer · Memoria académica

**EDA II — Ingeniería Matemática, UAX · 2026/27**  
Autores: completar por el grupo.

## 1. Problema y modelo matemático

Fantasy Optimizer selecciona un once de fútbol con puntuación sintética máxima, sujeto a un presupuesto y a cuotas de posición fijadas por una formación. Para cada candidato i se conocen su precio c_i y sus puntos p_i. Se define x_i binaria, se maximiza la suma de p_i x_i y se exige que la suma de c_i x_i no supere B y que la suma de x_i por posición coincida con su cuota. Los precios se almacenan en décimas de millón de euros para evitar errores de redondeo. La aplicación trabaja con jugadores ficticios; no predice el rendimiento deportivo.

## 2. Algoritmos y justificación

La fuerza bruta enumera combinaciones de tamaño k y constituye una referencia exacta para instancias pequeñas. Greedy ordena por puntos/precio y comprueba que las plazas pendientes se pueden completar con el presupuesto restante; obtiene una solución factible cuando existe, pero no garantiza el óptimo. Backtracking explora inclusiones y exclusiones con podas por presupuesto y plazas disponibles. Branch and Bound utiliza las mismas podas y una cota superior: los puntos acumulados más los mejores puntos por posición entre los jugadores aún disponibles, ignorando el presupuesto. Si la cota no supera la incumbente, ningún descendiente puede mejorarla. Los métodos exactos garantizan optimalidad si completan la búsqueda.

| Método | Cota temporal superior | Espacio auxiliar |
|---|---|---|
| Fuerza bruta | O(k·C(n,k)+n log n) | O(n+k) |
| Greedy | O(n²+n log n) | O(n) |
| Backtracking | O(k·2ⁿ+n log n) | O(nk+n) |
| Branch and Bound | O(n·2ⁿ+n²) | O(nk+n) |

Las cotas son superiores generales, con k fijo en once para la aplicación. La pila DFS utiliza tuplas de hasta k jugadores; las podas no garantizan una mejora asintótica de peor caso. Se usa un límite cooperativo de tiempo para evitar ejecuciones indefinidas.

## 3. Evaluación y conclusiones

El protocolo compara métodos sobre las mismas instancias, presupuestos y semillas, registra tiempos, estados, puntuaciones y podas. La fuerza bruta se omite si supera un millón de combinaciones. Un timeout con equipo no certifica el óptimo; los tiempos de búsqueda interrumpida deben analizarse aparte. La brecha se calcula solo cuando existe un óptimo demostrado.

Caso manual verificable: presupuesto 8, un portero y un delantero. Greedy logra 15 puntos frente al óptimo de 16 (6,25 % de brecha). Este resultado se deriva de las cuatro combinaciones del caso A del README; no es una medición de rendimiento.

Estudio realizado en GitHub Actions: cinco tamaños de 20 a 200, tres semillas (42–44), tres presupuestos y tres repeticiones por instancia, con límite de 0,5 s. Se registraron 540 filas (432 ejecuciones y 108 omisiones). 171 pruebas automatizadas pasaron.

| Método | n=20: mediana ms | n=40: estado | n=40: mediana ms |
| --- | ---: | --- | ---: |
| Fuerza bruta | 220,827 | 27 omitidas | N/D |
| Greedy | 0,125 | 27 factibles | 0,231 |
| Backtracking | 2,877 | 18 óptimas, 9 timeouts | 55,387 |
| Branch and Bound | 1,467 | 27 óptimas | 47,364 |

Con 80 y 120 candidatos B&B aún certificó 9 y 6 óptimos, respectivamente; con 200 ningún método exacto ejecutado terminó dentro del límite. Greedy fue rápido y factible en los 135 ensayos, pero en algunas instancias obtuvo una puntuación muy inferior al óptimo. La mejora observada depende del presupuesto, la distribución de los datos y la cota. Los tiempos son medianas de ejecuciones terminadas, no de timeouts. El límite de 0,5 s es una decisión experimental distinta del protocolo de 5 s; no permite afirmar que las instancias grandes sean irresolubles.

Fuente: [resultados originales y metadatos](../benchmarks/report.md); código medido `757f1e6`, Python 3.12.16, Linux x86_64. Completar nombres de los autores antes de entregar.
