"""Búsqueda exhaustiva de referencia."""
from itertools import combinations

from algorithms._runtime import Runtime
from models import POSITIONS, Problem, Result


def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    run = Runtime(problem, time_limit)
    status = run.precheck()
    if status:
        return run.result(status, run.feasible_team, nodes_explored=0)
    k = sum(problem.quotas.values())
    best = tuple(run.feasible_team)
    best_points = sum(p.points for p in best)
    explored = 0
    for team in combinations(sorted(problem.players, key=lambda p: p.id), k):
        if run.expired():
            return run.result("timeout", best, nodes_explored=explored)
        explored += 1
        counts = dict.fromkeys(POSITIONS, 0)
        cost = points = 0
        for p in team:
            counts[p.position] += 1
            cost += p.price_units
            points += p.points
        if cost <= problem.budget and counts == problem.quotas and points > best_points:
            best, best_points = team, points
    return run.result("optimal" if best is not None else "infeasible",
                      best, nodes_explored=explored)
