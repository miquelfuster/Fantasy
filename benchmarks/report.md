# Estudio de eficiencia reproducible

**Fuente:** [GitHub Actions, ejecución 49641274357](https://github.com/miquelfuster/Fantasy/actions/runs/49641274357). Código medido: `757f1e6439712b765caae08bfd433c0344eec406`.

Se analizaron 5 tamaños (20, 40, 80, 120 y 200 candidatos), 3 semillas (42, 43 y 44), 3 presupuestos factibles por instancia, 3 repeticiones y 4 métodos. Formación 4-3-3. Se utilizó un límite cooperativo de **0,5 s por método** en lugar de los 5 s del protocolo original, para realizar un estudio acotado y reproducible. Las cifras no son simuladas.

Se registraron **540 filas**, de las cuales **432 son ejecuciones efectivas** y 108 omisiones de fuerza bruta al superar un millón de combinaciones. Resultados: 141 óptimos demostrados, 135 resultados factibles no certificados como óptimos, 156 timeouts y 108 omisiones.

## Medianas por tamaño

| n | Método | Estados | Mediana ms (terminados) | Brecha mediana % (óptimo conocido) |
| 20 | backtracking | optimal: 27 | 2.877 | 0.00 |
| 20 | branch_and_bound | optimal: 27 | 1.467 | 0.00 |
| 20 | brute_force | optimal: 27 | 220.827 | 0.00 |
| 20 | greedy | feasible: 27 | 0.125 | 0.00 |
| 40 | backtracking | optimal: 18, timeout: 9 | 55.387 | 0.00 |
| 40 | branch_and_bound | optimal: 27 | 47.364 | 0.00 |
| 40 | brute_force | skipped: 27 | N/D | N/D |
| 40 | greedy | feasible: 27 | 0.231 | 0.00 |
| 80 | backtracking | timeout: 27 | N/D | 4.63 |
| 80 | branch_and_bound | optimal: 9, timeout: 18 | 99.081 | 0.00 |
| 80 | brute_force | skipped: 27 | N/D | N/D |
| 80 | greedy | feasible: 27 | 0.473 | 63.00 |
| 120 | backtracking | timeout: 27 | N/D | 5.66 |
| 120 | branch_and_bound | optimal: 6, timeout: 21 | 102.701 | 0.00 |
| 120 | brute_force | skipped: 27 | N/D | N/D |
| 120 | greedy | feasible: 27 | 0.720 | 65.28 |
| 200 | backtracking | timeout: 27 | N/D | N/D |
| 200 | branch_and_bound | timeout: 27 | N/D | N/D |
| 200 | brute_force | skipped: 27 | N/D | N/D |
| 200 | greedy | feasible: 27 | 1.256 | N/D |

Medianas de tiempo calculadas exclusivamente sobre estados optimal, feasible e infeasible. N/D significa que no hay datos aplicables. La brecha se calcula solo cuando otro método exacto ha demostrado el óptimo en la misma instancia; puede incluir un resultado factible obtenido durante un timeout. Los datos se agrupan por tamaño y no deben interpretarse como tiempos comparables si las tasas de finalización difieren.

## Interpretación

- Con 20 candidatos, los tres métodos exactos demostraron el óptimo en las 27 ejecuciones por método. Branch and Bound tardó 1,467 ms de mediana, frente a 2,877 ms de Backtracking y 220,827 ms de fuerza bruta.
- Con 40 candidatos, Branch and Bound certificó el óptimo 27/27 veces y Backtracking 18/27. A 80 y 120 candidatos, Branch and Bound aún obtuvo 9 y 6 certificados, respectivamente, bajo el límite de 0,5 s, mientras Backtracking no certificó ninguno.
- Greedy devolvió una plantilla factible en todas las 135 ejecuciones; su rapidez no equivale a optimalidad. La brecha mediana fue 63,00 % con 80 candidatos y 65,28 % con 120 en el subconjunto de instancias con óptimo certificado.
- Con 200 candidatos, los métodos exactos ejecutados alcanzaron el límite en todos los ensayos. No se conoce el óptimo de esas instancias. La fuerza bruta fue omitida a partir de 40 candidatos.
- Las podas no eliminan la complejidad combinatoria de peor caso. Se debe distinguir el tiempo de encontrar un equipo del tiempo de certificar que es óptimo.

## Reproducción

```bash
python -m benchmarks.run_benchmarks --full --time-limit 0.5 --output benchmarks/study.csv
python -m benchmarks.summarize benchmarks/study.csv
```

El CSV original y sus metadatos están guardados en el repositorio. Los tiempos variarán según el equipo y las condiciones de ejecución; el estudio no establece una garantía de tiempo en otras máquinas. Para el protocolo original de 5 s usar `--full` sin sobrescribir este conjunto histórico.

