"""Control temporal y preparación común de los métodos de optimización."""

from time import perf_counter

from algorithms.common import build_result, minimum_cost_team, validate_time_limit
from models import Problem, validate_problem


class Runtime:
    def __init__(self, problem: Problem, time_limit: float):
        self.start = perf_counter()
        validate_problem(problem)
        validate_time_limit(time_limit)
        self.problem = problem
        self.deadline = self.start + time_limit
        self.feasible_team = None

    def expired(self) -> bool:
        return perf_counter() >= self.deadline

    def remaining(self) -> float:
        return max(0.0, self.deadline - perf_counter())

    def result(self, status, players=None, **counters):
        result = build_result(
            self.problem, status, players, perf_counter() - self.start, **counters
        )
        # Incluir la validación y construcción del resultado en la medición.
        result.elapsed_seconds = perf_counter() - self.start
        return result

    def precheck(self):
        """El estado vacío indica que podemos comenzar la búsqueda."""
        if self.expired():
            return "timeout"
        team = minimum_cost_team(self.problem)
        self.feasible_team = team
        if team is None:
            return "infeasible"  # La inviabilidad ya está demostrada.
        return "timeout" if self.expired() else None
