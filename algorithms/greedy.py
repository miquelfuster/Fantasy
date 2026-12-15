"""Heurística voraz con comprobación de completitud en tiempo O(nk + n log n)."""
from fractions import Fraction

from algorithms._bounds import Interrupted, suffix_tables
from algorithms._runtime import Runtime
from models import POSITIONS, Problem, Result


def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    run = Runtime(problem, time_limit)
    status = run.precheck()
    if status:
        return run.result(status, run.feasible_team)
    ordered = sorted(problem.players, key=lambda p: (-Fraction(p.points, p.price_units), p.id))
    pending = tuple(problem.quotas[pos] for pos in POSITIONS)
    # La tabla de coste mínimo por sufijo permite decidir en O(1) si
    # todavía existe una extensión de la elección voraz con las cuatro cuotas.
    try:
        positions, minimum, _ = suffix_tables(ordered, pending, (), run)
    except Interrupted:
        return run.result("timeout", run.feasible_team)
    balance = problem.budget
    team = []
    for i, p in enumerate(ordered):
        if run.expired():
            return run.result("timeout", run.feasible_team)
        pos = positions[i]
        if pending[pos] == 0 or p.price_units > balance:
            continue
        remaining = list(pending)
        remaining[pos] -= 1
        costs = [minimum[i+1][j][q] for j, q in enumerate(remaining)]
        if any(c is None for c in costs) or sum(costs) + p.price_units > balance:
            continue
        team.append(p)
        balance -= p.price_units
        pending = tuple(remaining)
        if not any(pending):
            return run.result("feasible", team)
    raise RuntimeError("Greedy no pudo completar una instancia factible.")
