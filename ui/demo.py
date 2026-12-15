"""Catálogos y alineaciones ficticias para la demostración de la interfaz."""

from algorithms.common import build_result, validate_time_limit
from models import Player, Problem, Result, validate_solution

ALGORITHMS = ("Greedy", "Fuerza bruta", "Backtracking", "Branch and Bound")

_PLAYERS = (
    Player(1, "Lucas Vidal", "POR", "Valle FC", 76, 72),
    Player(2, "Leo Molina", "POR", "Atlético Faro", 62, 61),
    Player(3, "Iker Ruiz", "POR", "Unión Norte", 57, 53),
    Player(4, "Bruno Costa", "DEF", "Costa Sur", 86, 83),
    Player(5, "Hugo Serra", "DEF", "Valle FC", 73, 71),
    Player(6, "Nico Torres", "DEF", "Unión Norte", 67, 64),
    Player(7, "Marc Álvarez", "DEF", "Atlético Faro", 69, 70),
    Player(8, "Dani Soto", "DEF", "Real Prado", 55, 58),
    Player(9, "Iván Roca", "DEF", "Costa Sur", 61, 66),
    Player(10, "Álex Vega", "MED", "Unión Norte", 112, 112),
    Player(11, "Martín Soler", "MED", "Atlético Faro", 99, 104),
    Player(12, "Pablo Mora", "MED", "Real Prado", 83, 92),
    Player(13, "Adrián Cruz", "MED", "Valle FC", 77, 84),
    Player(14, "Joel Ríos", "MED", "Costa Sur", 69, 77),
    Player(15, "Héctor Rey", "MED", "Valle FC", 71, 79),
    Player(16, "Mateo León", "DEL", "Atlético Faro", 123, 126),
    Player(17, "Enzo Silva", "DEL", "Unión Norte", 112, 119),
    Player(18, "Gael Navarro", "DEL", "Costa Sur", 89, 96),
    Player(19, "Luca Santos", "DEL", "Real Prado", 78, 87),
    Player(20, "Saúl Arias", "DEL", "Valle FC", 70, 76),
    Player(21, "Nil Pastor", "POR", "Puerto FC", 64, 63),
    Player(22, "Óscar Valle", "DEF", "Puerto FC", 64, 65),
    Player(23, "Erik Nieto", "DEF", "Real Prado", 65, 66),
    Player(24, "Eric Cano", "MED", "Puerto FC", 73, 78),
    Player(25, "Alan Paz", "MED", "Real Prado", 72, 81),
    Player(26, "Noah Vidal", "MED", "Costa Sur", 80, 85),
    Player(27, "Joel Montes", "DEL", "Puerto FC", 74, 80),
    Player(28, "Sergio Marín", "DEL", "Unión Norte", 86, 93),
)

CATALOGS = {
    "Demo pequeña (20)": _PLAYERS[:20],
    "Demo ampliada (28)": _PLAYERS,
}

_GREEDY_LINEUPS = {
    "4-3-3": (1, 4, 5, 7, 9, 10, 12, 13, 16, 18, 19),
    "4-4-2": (1, 4, 5, 7, 9, 10, 12, 13, 15, 16, 18),
    "3-5-2": (1, 4, 5, 7, 10, 12, 13, 14, 15, 16, 18),
}
_EXACT_LINEUPS = {
    "4-3-3": (1, 4, 5, 6, 7, 10, 11, 12, 16, 17, 18),
    "4-4-2": (1, 4, 5, 6, 7, 10, 11, 12, 13, 16, 17),
    "3-5-2": (1, 4, 5, 7, 10, 11, 12, 13, 15, 16, 17),
}
_SIMULATED_MS = {
    "Greedy": 0.8,
    "Fuerza bruta": 24.9,
    "Backtracking": 6.7,
    "Branch and Bound": 2.4,
}


def demo_result(
    problem: Problem, formation: str, method: str, time_limit: float = 5.0
) -> Result | None:
    """Carga un ejemplo sujeto al presupuesto y al límite temporal simulado."""
    validate_time_limit(time_limit)
    elapsed = _SIMULATED_MS[method] / 1000
    if elapsed > time_limit:
        return build_result(problem, "timeout", None, time_limit)

    examples = _GREEDY_LINEUPS if method == "Greedy" else _EXACT_LINEUPS
    by_id = {player.id: player for player in problem.players}
    team = [by_id[player_id] for player_id in examples[formation]]
    if not validate_solution(problem, team):
        return None
    return build_result(problem, "feasible", team, elapsed)
