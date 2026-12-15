"""Comprobación de factibilidad y construcción de resultados compartidas."""

from collections.abc import Sequence
from math import isfinite

from models import (
    POSITIONS,
    Player,
    Problem,
    Result,
    validate_problem,
    validate_solution,
)


def minimum_cost_team(problem: Problem) -> list[Player] | None:
    """Devuelve el equipo más barato que cumple las cuotas y el presupuesto."""
    validate_problem(problem)
    by_position = {position: [] for position in POSITIONS}
    for player in problem.players:
        by_position[player.position].append(player)

    team: list[Player] = []
    for position in POSITIONS:
        quota = problem.quotas[position]
        candidates = by_position[position]
        if len(candidates) < quota:
            return None
        if quota:
            candidates.sort(key=lambda player: (player.price_units, player.id))
            team.extend(candidates[:quota])

    if sum(player.price_units for player in team) > problem.budget:
        return None
    return team


def _validate_seconds(value: float, field: str) -> None:
    message = f"{field} debe ser un número finito no negativo."
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(message)
    try:
        finite = isfinite(value)
    except OverflowError as error:
        raise ValueError(message) from error
    if not finite or value < 0:
        raise ValueError(message)


def validate_time_limit(time_limit: float) -> None:
    """Valida el límite en segundos y admite cero para interrumpir al inicio."""
    _validate_seconds(time_limit, "El límite de tiempo")


def build_result(
    problem: Problem,
    status: str,
    players: Sequence[Player] | None,
    elapsed_seconds: float,
    *,
    nodes_explored: int | None = None,
    nodes_pruned: int | None = None,
    pruned_feasibility: int | None = None,
    pruned_bound: int | None = None,
    upper_bound: int | None = None,
) -> Result:
    """Construye el resultado con una selección y sus métricas de búsqueda."""
    if not isinstance(status, str) or status not in (
        "optimal",
        "feasible",
        "infeasible",
        "timeout",
    ):
        raise ValueError("Estado de resultado desconocido.")
    _validate_seconds(elapsed_seconds, "El tiempo transcurrido")

    team = None
    total_cost = None
    total_points = None
    if players is None:
        validate_problem(problem)
        if status in ("optimal", "feasible"):
            raise ValueError(f"El estado {status} requiere un equipo.")
    else:
        if status == "infeasible":
            raise ValueError("El estado infeasible requiere un equipo None.")
        if not validate_solution(problem, players):
            raise ValueError("El equipo no cumple las restricciones del problema.")
        team = sorted(players, key=lambda player: player.id)
        total_cost = sum(player.price_units for player in team)
        total_points = sum(player.points for player in team)

    counters = {
        "nodes_explored": nodes_explored,
        "nodes_pruned": nodes_pruned,
        "pruned_feasibility": pruned_feasibility,
        "pruned_bound": pruned_bound,
    }
    for name, count in counters.items():
        if count is None:
            continue
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"{name} debe ser un entero no negativo o None.")
    if nodes_pruned is not None:
        if nodes_explored is not None and nodes_pruned > nodes_explored:
            raise ValueError("El total de podas supera los nodos explorados.")
        if pruned_feasibility is not None and pruned_bound is not None:
            if nodes_pruned != pruned_feasibility + pruned_bound:
                raise ValueError("El total de podas difiere de su desglose.")

    if upper_bound is not None:
        if isinstance(upper_bound, bool) or not isinstance(upper_bound, int) or upper_bound < 0:
            raise ValueError("La cota superior debe ser un entero no negativo.")
        if status == "infeasible" or (total_points is not None and upper_bound < total_points):
            raise ValueError("Cota superior incompatible con el resultado.")
        if status == "optimal" and upper_bound != total_points:
            raise ValueError("La cota de un óptimo debe coincidir con su puntuación.")

    return Result(
        status=status,
        players=team,
        total_cost=total_cost,
        total_points=total_points,
        elapsed_seconds=elapsed_seconds,
        **counters,
        upper_bound=upper_bound,
    )
