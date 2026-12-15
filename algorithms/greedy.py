"""Heurística voraz con comprobación de completitud."""
from fractions import Fraction

from algorithms._runtime import Runtime
from models import POSITIONS, Problem, Result


def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    run = Runtime(problem, time_limit)
    status = run.precheck()
    if status:
        return run.result(status)
    ordered = sorted(problem.players, key=lambda p: (-Fraction(p.points, p.price_units), p.id))
    rank = {p.id: i for i, p in enumerate(ordered)}
    cheap = {pos: [] for pos in POSITIONS}
    for p in sorted(ordered, key=lambda p: (p.price_units, p.id)):
        if run.expired():
            return run.result("timeout", run.feasible_team)
        cheap[p.position].append(p)
    pending = problem.quotas.copy()
    balance = problem.budget
    team = []
    for i, p in enumerate(ordered):
        if run.expired():
            return run.result("timeout", run.feasible_team)
        if pending[p.position] == 0 or p.price_units > balance:
            continue
        pending[p.position] -= 1
        # Calcular la extensión más barata con candidatos aún no procesados.
        left = balance - p.price_units
        possible = True
        for pos in POSITIONS:
            need = pending[pos]
            for candidate in cheap[pos]:
                if run.expired():
                    return run.result("timeout", run.feasible_team)
                if need == 0:
                    break
                if rank[candidate.id] > i:
                    left -= candidate.price_units
                    need -= 1
                    if left < 0:
                        break
            if need or left < 0:
                possible = False
                break
        if possible:
            team.append(p)
            balance -= p.price_units
            if not any(pending.values()):
                return run.result("feasible", team)
        else:
            pending[p.position] += 1
    # La comprobación de extensión garantiza que este caso no es alcanzable.
    raise RuntimeError("Greedy no pudo completar una instancia factible.")
