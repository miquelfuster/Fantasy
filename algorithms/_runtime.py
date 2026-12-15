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
        return build_result(
            self.problem, status, players, perf_counter() - self.start, **counters
        )

    def precheck(self):
        """El estado vacío indica que podemos comenzar la búsqueda."""
        if self.expired():
            return "timeout"
        team = minimum_cost_team(self.problem)
        if self.expired():
            return "timeout"
        self.feasible_team = team
        return "infeasible" if team is None else None
