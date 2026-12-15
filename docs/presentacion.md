# Guion de presentación (5 minutos)

1. **0:00–0:45 · Problema.** Elegir 11 jugadores maximizando puntos, con presupuesto y cuotas. Datos sintéticos.
2. **0:45–1:30 · Formulación.** Variables binarias, presupuesto, cuotas de formación. La factibilidad se comprueba con los jugadores más baratos por posición.
3. **1:30–2:30 · Algoritmos.** Fuerza bruta como referencia, Greedy como heurística, Backtracking como poda de factibilidad y B&B como poda por cota superior. Caso A: 15 puntos frente a 16.
4. **2:30–3:35 · Demostración.** Abrir Streamlit, elegir 20 candidatos, 4-3-3 y 100 M€, optimizar y comparar. Mostrar puntos, coste, tiempo, estados y podas.
5. **3:35–5:00 · Resultados.** 171 pruebas superadas; 540 registros, 432 ejecuciones. Medianas para n=20: Greedy 0,125 ms, fuerza bruta 220,827 ms, Backtracking 2,877 ms, B&B 1,467 ms. Para n=40 B&B obtuvo 27/27 certificados frente a 18/27 de Backtracking. Con n=200 no se certificaron óptimos dentro de 0,5 s. Explicar que un timeout no demuestra optimalidad.

## Preguntas de defensa

- ¿Por qué la cota es válida? Ignorar el presupuesto solo amplía el conjunto de soluciones posibles, por lo que la mejor puntuación de esa relajación es una cota superior.
- ¿Por qué Greedy completa el equipo? Antes de aceptar una elección comprueba si existe una extensión de coste mínimo factible con los candidatos restantes.
- ¿Por qué puede no ser óptimo? Una decisión local por ratio puede excluir una combinación de mayor puntuación.
- ¿Qué significa timeout? Se interrumpe la búsqueda de forma cooperativa; la incumbente, si existe, es factible pero no necesariamente óptima.
- ¿Por qué no comparar nodos de fuerza bruta y DFS directamente? Una cuenta combinaciones completas y el otro estados parciales y completos.
- ¿Qué limitaciones hay? Datos sintéticos, modelo simplificado, tiempo de búsqueda y ausencia de garantía de escalabilidad.

Fuente: [informe experimental](../benchmarks/report.md).
