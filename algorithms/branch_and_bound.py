"""Búsqueda con podas de factibilidad y cotas de puntuación."""
from algorithms._search import search
from models import Problem, Result


def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    return search(problem, time_limit, use_bound=True)
