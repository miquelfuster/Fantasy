"""Modelos y validaciones compartidos del problema y sus resultados."""

from collections.abc import Sequence
from dataclasses import dataclass

POSITIONS = ("POR", "DEF", "MED", "DEL")
FORMATIONS = {
    "4-3-3": {"POR": 1, "DEF": 4, "MED": 3, "DEL": 3},
    "4-4-2": {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
    "3-5-2": {"POR": 1, "DEF": 3, "MED": 5, "DEL": 2},
}


@dataclass(frozen=True)
class Player:
    id: int
    name: str
    position: str
    club: str
    price_units: int
    points: int


@dataclass
class Problem:
    players: list[Player]
    budget: int
    quotas: dict[str, int]


@dataclass
class Result:
    status: str
    players: list[Player] | None
    total_cost: int | None
    total_points: int | None
    elapsed_seconds: float
    nodes_explored: int | None = None
    nodes_pruned: int | None = None
    pruned_feasibility: int | None = None
    pruned_bound: int | None = None
    upper_bound: int | None = None  # Cota certificada de la puntuación máxima.


def _is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_problem(problem: Problem) -> None:
    """Lanza ValueError si el problema está mal formado."""
    if not isinstance(problem, Problem):
        raise ValueError("Se esperaba un objeto Problem.")
    if not _is_integer(problem.budget) or problem.budget < 0:
        raise ValueError("El presupuesto debe ser un entero no negativo.")
    if not isinstance(problem.quotas, dict) or (
        problem.quotas.keys() != set(POSITIONS)
    ):
        raise ValueError("Indica las cuatro cuotas POR, DEF, MED y DEL.")
    if any(
        not _is_integer(quota) or quota < 0 for quota in problem.quotas.values()
    ):
        raise ValueError("Las cuotas deben ser enteros no negativos.")
    if sum(problem.quotas.values()) == 0:
        raise ValueError("La suma de las cuotas debe ser positiva.")
    if not isinstance(problem.players, list):
        raise ValueError("El catálogo debe ser una lista de jugadores.")

    seen_ids: set[int] = set()
    for player in problem.players:
        if not isinstance(player, Player):
            raise ValueError("El catálogo solo admite objetos Player.")
        if not _is_integer(player.id) or player.id <= 0:
            raise ValueError("El ID del jugador debe ser un entero positivo.")
        if player.id in seen_ids:
            raise ValueError(f"ID de jugador duplicado: {player.id}.")
        seen_ids.add(player.id)
        if not isinstance(player.name, str) or not player.name.strip():
            raise ValueError(f"Falta un nombre válido para el jugador {player.id}.")
        if not isinstance(player.club, str) or not player.club.strip():
            raise ValueError(f"Falta un club válido para el jugador {player.id}.")
        if not isinstance(player.position, str) or player.position not in POSITIONS:
            raise ValueError(f"Posición inválida para el jugador {player.id}.")
        if not _is_integer(player.price_units) or player.price_units <= 0:
            raise ValueError(
                f"El precio del jugador {player.id} debe ser un entero positivo."
            )
        if not _is_integer(player.points) or player.points < 0:
            raise ValueError(
                f"Los puntos del jugador {player.id} deben ser enteros no negativos."
            )


def validate_solution(problem: Problem, players: Sequence[Player]) -> bool:
    """Comprueba la selección y lanza ValueError ante un problema mal formado."""
    validate_problem(problem)
    if not isinstance(players, Sequence):
        return False
    if len(players) != sum(problem.quotas.values()):
        return False

    catalog = {player.id: player for player in problem.players}
    remaining = problem.quotas.copy()
    total_cost = 0
    for player in players:
        if not isinstance(player, Player) or not _is_integer(player.id):
            return False
        # Retirar cada jugador del mapa local también impide IDs repetidos.
        if catalog.pop(player.id, None) is not player:
            return False
        remaining[player.position] -= 1
        if remaining[player.position] < 0:
            return False
        total_cost += player.price_units

    # Si nadie supera su cuota y el tamaño es correcto, todas se cubren.
    return total_cost <= problem.budget
