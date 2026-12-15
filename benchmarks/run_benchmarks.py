"""Experimentos reproducibles de calidad y tiempo: python -m benchmarks.run_benchmarks."""
import argparse
import csv
from math import comb
from pathlib import Path
import platform
import subprocess
import sys

from algorithms import brute_force, greedy, backtracking, branch_and_bound
from algorithms.common import minimum_cost_team
from data.generate_players import generate_players
from models import FORMATIONS, Problem

METHODS = {"greedy": greedy.solve, "brute_force": brute_force.solve,
           "backtracking": backtracking.solve, "branch_and_bound": branch_and_bound.solve}
FIELDS = ("n", "seed", "repetition", "budget", "formation", "algorithm",
          "time_limit_s", "status", "total_cost", "total_points", "elapsed_ms",
          "nodes_explored", "nodes_pruned", "pruned_feasibility", "pruned_bound", "upper_bound")
ROOT = Path(__file__).resolve().parents[1]


def scenarios(sizes, seeds, repetitions, formation):
    quotas = FORMATIONS[formation]
    for n in sizes:
        for seed in seeds:
            players = generate_players(n, seed)
            upper = sum(p.price_units for p in players)
            cheapest = minimum_cost_team(Problem(players, upper, quotas.copy()))
            if cheapest is None:
                raise ValueError(f"No hay suficientes posiciones en n={n}, seed={seed}")
            minimum = sum(p.price_units for p in cheapest)
            budgets = sorted({minimum, (6 * minimum + 4) // 5, max(minimum, 1000)})
            for budget in budgets:
                for rep in range(1, repetitions + 1):
                    yield n, seed, rep, Problem(players, budget, quotas.copy())


def run(output, sizes, seeds, repetitions, formation, limit):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for n, seed, rep, problem in scenarios(sizes, seeds, repetitions, formation):
            order = list(METHODS)
            offset = (rep - 1) % len(order)
            for name in order[offset:] + order[:offset]:
                row = dict(n=n, seed=seed, repetition=rep, budget=problem.budget,
                           formation=formation, algorithm=name, time_limit_s=limit)
                if name == "brute_force" and brute_force.combination_count(problem) > 1_000_000:
                    row["status"] = "skipped"
                else:
                    result = METHODS[name](problem, limit)
                    row.update(status=result.status, total_cost=result.total_cost,
                               total_points=result.total_points,
                               elapsed_ms=round(result.elapsed_seconds * 1000, 6),
                               nodes_explored=result.nodes_explored, nodes_pruned=result.nodes_pruned,
                               pruned_feasibility=result.pruned_feasibility, pruned_bound=result.pruned_bound,
                               upper_bound=result.upper_bound)
                writer.writerow(row)
                file.flush()
                total += 1
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        commit = "desconocido"
    output.with_suffix(".metadata.txt").write_text(
        f"commit={commit}\npython={sys.version}\nplatform={platform.platform()}\n"
        f"cpu={platform.processor() or platform.machine()}\n"
        f"sizes={sizes}\nseeds={seeds}\nrepetitions={repetitions}\n"
        f"formation={formation}\ntime_limit_s={limit}\nrows={total}\n",
        encoding="utf-8")
    print(f"{total} ejecuciones registradas en {output}")
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--sizes", nargs="+", type=int)
    parser.add_argument("--seeds", nargs="+", type=int)
    parser.add_argument("--repetitions", type=int)
    parser.add_argument("--time-limit", type=float)
    parser.add_argument("--formation", choices=FORMATIONS, default="4-3-3")
    parser.add_argument("--output", type=Path, default=ROOT / "benchmarks" / "results.csv")
    args = parser.parse_args()
    sizes = args.sizes or ([20, 40, 80, 120, 200] if args.full else [20, 40])
    seeds = args.seeds or ([42, 43, 44] if args.full else [42])
    repetitions = args.repetitions if args.repetitions is not None else (3 if args.full else 1)
    limit = args.time_limit if args.time_limit is not None else (5.0 if args.full else 0.5)
    from algorithms.common import validate_time_limit
    validate_time_limit(limit)
    if min(sizes) < 18 or repetitions < 1:
        parser.error("Se requiere n >= 18 y al menos una repetición.")
    run(args.output, sizes, seeds, repetitions, args.formation, limit)


if __name__ == "__main__":
    main()
