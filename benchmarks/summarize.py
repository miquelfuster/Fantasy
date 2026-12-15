"""Resume experimentos guardados sin confundir timeouts con soluciones óptimas."""
import argparse
from collections import defaultdict, Counter
import csv
from pathlib import Path
from statistics import median


def summarize(path):
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    # Óptimo demostrado en la misma instancia; las repeticiones son equivalentes.
    def key(row):
        return tuple(row[k] for k in ("n", "seed", "budget", "formation"))

    optimum = {}
    for row in rows:
        if row["status"] == "optimal":
            score = int(row["total_points"])
            if key(row) in optimum and optimum[key(row)] != score:
                raise ValueError("Los métodos exactos discrepan.")
            optimum[key(row)] = score
    groups = defaultdict(list)
    for row in rows:
        bound = row.get("upper_bound")
        if bound not in (None, ""):
            if row["total_points"] and int(row["total_points"]) > int(bound):
                raise ValueError("Puntuación superior a su cota certificada.")
            if key(row) in optimum and optimum[key(row)] > int(bound):
                raise ValueError("Cota inferior al óptimo demostrado.")
        groups[(int(row["n"]), row["algorithm"])].append(row)

    lines = ["| n | Método | Estados | Mediana ms (terminados) | Brecha mediana % (óptimo conocido) |",
             "|---:|---|---|---:|---:|"]
    for (n, method), group in sorted(groups.items()):
        states = Counter(row["status"] for row in group)
        timings = [float(r["elapsed_ms"]) for r in group
                   if r["status"] in ("optimal", "feasible", "infeasible")]
        gaps = []
        for r in group:
            if key(r) in optimum and r["total_points"]:
                target = optimum[key(r)]
                score = int(r["total_points"])
                if score > target:
                    raise ValueError("Puntuación superior al óptimo demostrado.")
                gaps.append(100 * (target - score) / target if target else 0.0)
        t = f"{median(timings):.3f}" if timings else "N/D"
        g = f"{median(gaps):.2f}" if gaps else "N/D"
        statuses = ", ".join(f"{s}: {v}" for s, v in sorted(states.items()))
        lines.append(f"| {n} | {method} | {statuses} | {t} | {g} |")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path,
                        default=Path(__file__).with_name("results.csv"))
    args = parser.parse_args()
    print(summarize(args.path))
