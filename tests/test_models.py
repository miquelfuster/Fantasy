"""Pruebas de los modelos y sus validaciones."""

from dataclasses import FrozenInstanceError, replace

import pytest

from algorithms.common import (
    build_result,
    minimum_cost_team,
    validate_time_limit,
)
from models import (
    FORMATIONS,
    POSITIONS,
    Player,
    Problem,
    Result,
    validate_problem,
    validate_solution,
)


@pytest.fixture
def problem() -> Problem:
    return Problem(
        players=[
            Player(4, "Delantero", "DEL", "Club", 5, 0),
            Player(3, "Portero caro", "POR", "Club", 6, 12),
            Player(2, "Portero B", "POR", "Club", 3, 10),
            Player(1, "Portero A", "POR", "Club", 3, 0),
            Player(5, "Defensa", "DEF", "Club", 1, 15),
        ],
        budget=8,
        quotas={"POR": 1, "DEF": 0, "MED": 0, "DEL": 1},
    )


def test_positions_and_formations() -> None:
    assert POSITIONS == ("POR", "DEF", "MED", "DEL")
    assert FORMATIONS == {
        "4-3-3": {"POR": 1, "DEF": 4, "MED": 3, "DEL": 3},
        "4-4-2": {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
        "3-5-2": {"POR": 1, "DEF": 3, "MED": 5, "DEL": 2},
    }


def test_player_is_frozen(problem: Problem) -> None:
    with pytest.raises(FrozenInstanceError):
        setattr(problem.players[0], "points", 1)


@pytest.mark.parametrize(
    "changes", [{}, {"budget": 0}, {"players": []}, {"budget": 0, "players": []}]
)
def test_validate_problem_accepts_well_formed_inputs(problem, changes) -> None:
    assert validate_problem(replace(problem, **changes)) is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("budget", -1),
        ("budget", 8.0),
        ("budget", True),
        ("budget", "8"),
        ("quotas", [1, 0, 0, 1]),
        ("quotas", {"POR": 1, "DEF": 0, "DEL": 1}),
        ("quotas", {"POR": 1, "DEF": 0, "MED": 0, "EXT": 1}),
        ("quotas", {"POR": 1, "DEF": 0, "MED": 0, "DEL": 1, "EXT": 0}),
        ("quotas", {"POR": 1, "DEF": 0, "MED": 0, "DEL": -1}),
        ("quotas", {"POR": 1, "DEF": 0, "MED": 0, "DEL": 1.0}),
        ("quotas", {"POR": 1, "DEF": 0, "MED": 0, "DEL": False}),
        ("quotas", dict.fromkeys(POSITIONS, 0)),
        ("players", ()),
        ("players", [object()]),
    ],
)
def test_validate_problem_rejects_malformed_fields(problem, field, value) -> None:
    with pytest.raises(ValueError):
        validate_problem(replace(problem, **{field: value}))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", 0),
        ("id", 1.0),
        ("id", True),
        ("name", ""),
        ("name", "  "),
        ("name", 123),
        ("position", "EXT"),
        ("position", None),
        ("club", ""),
        ("club", "  "),
        ("club", None),
        ("price_units", 0),
        ("price_units", -1),
        ("price_units", 3.0),
        ("price_units", True),
        ("points", -1),
        ("points", 0.0),
        ("points", False),
    ],
)
def test_validate_problem_rejects_malformed_player(problem, field, value) -> None:
    player = replace(problem.players[0], **{field: value})
    with pytest.raises(ValueError):
        validate_problem(replace(problem, players=[player]))


def test_validate_problem_rejects_wrong_type() -> None:
    with pytest.raises(ValueError):
        validate_problem(None)


def test_validate_problem_rejects_duplicate_ids(problem: Problem) -> None:
    player = problem.players[0]
    duplicate = replace(player, name="Otro jugador")
    with pytest.raises(ValueError, match="duplicado"):
        validate_problem(replace(problem, players=[player, duplicate]))


def test_validate_solution_checks_quota_and_budget_boundaries(problem: Problem) -> None:
    forward, expensive_keeper, _, keeper, defender = problem.players
    assert validate_solution(problem, [forward, keeper])
    assert validate_solution(problem, (keeper, forward))
    assert not validate_solution(problem, [forward, expensive_keeper])
    assert not validate_solution(problem, [forward, defender])
    assert not validate_solution(problem, [keeper])
    assert not validate_solution(problem, [keeper, forward, defender])
    assert not validate_solution(problem, [])
    assert not validate_solution(problem, None)


def test_validate_solution_requires_originals_and_unique_ids(problem: Problem) -> None:
    forward, _, _, keeper, _ = problem.players
    assert not validate_solution(problem, [keeper, replace(forward)])
    assert not validate_solution(problem, [keeper, replace(forward, id=99)])
    assert not validate_solution(problem, [keeper, replace(forward, id=[])])
    assert not validate_solution(problem, [keeper, object()])

    two_keepers = replace(problem, quotas={"POR": 2, "DEF": 0, "MED": 0, "DEL": 0})
    assert not validate_solution(two_keepers, [keeper, keeper])


def test_validate_solution_rejects_malformed_problem(problem: Problem) -> None:
    with pytest.raises(ValueError):
        validate_solution(replace(problem, budget=-1), [])


def test_minimum_cost_team_uses_price_then_id_and_preserves_input(problem: Problem) -> None:
    original_catalog = problem.players.copy()
    original_quotas = problem.quotas.copy()
    forward, _, _, keeper, _ = problem.players

    for _ in range(2):
        team = minimum_cost_team(problem)
        assert team is not None
        assert len(team) == 2
        assert team[0] is keeper and team[1] is forward
        assert validate_solution(problem, team)

    assert problem.players == original_catalog
    assert problem.quotas == original_quotas


def test_minimum_cost_team_selects_multiple_players_in_one_position(problem: Problem) -> None:
    _, _, second_keeper, keeper, _ = problem.players
    two_keepers = replace(problem, quotas={"POR": 2, "DEF": 0, "MED": 0, "DEL": 0})
    assert minimum_cost_team(two_keepers) == [keeper, second_keeper]


@pytest.mark.parametrize("budget", [0, 7])
def test_minimum_cost_team_returns_none_when_over_budget(problem, budget) -> None:
    assert minimum_cost_team(replace(problem, budget=budget)) is None


def test_minimum_cost_team_returns_none_when_candidates_are_missing(problem: Problem) -> None:
    assert minimum_cost_team(replace(problem, players=[])) is None
    assert minimum_cost_team(replace(problem, players=problem.players[1:])) is None


def test_minimum_cost_team_rejects_malformed_input(problem: Problem) -> None:
    with pytest.raises(ValueError):
        minimum_cost_team(replace(problem, quotas={}))


def test_cost_calculations_preserve_integer_precision(problem: Problem) -> None:
    forward, _, _, keeper, _ = problem.players
    keeper = replace(keeper, price_units=2**53)
    forward = replace(forward, price_units=1)
    team = [forward, keeper]
    tight = replace(problem, players=team, budget=2**53)
    assert not validate_solution(tight, team)
    assert minimum_cost_team(tight) is None

    exact = replace(tight, budget=2**53 + 1)
    assert validate_solution(exact, team)
    assert minimum_cost_team(exact) == [keeper, forward]
    assert build_result(exact, "optimal", team, 0).total_cost == 2**53 + 1


@pytest.mark.parametrize("time_limit", [0, 0.0, 0.25, 5])
def test_validate_time_limit_accepts_finite_nonnegative_numbers(time_limit) -> None:
    assert validate_time_limit(time_limit) is None


@pytest.mark.parametrize(
    "time_limit",
    [True, False, -1, -0.5, float("nan"), float("inf"), -float("inf"), "5", None, 10**400],
)
def test_validate_time_limit_rejects_invalid_values(time_limit) -> None:
    with pytest.raises(ValueError):
        validate_time_limit(time_limit)


@pytest.mark.parametrize("status", ["optimal", "feasible", "timeout"])
def test_build_result_sorts_originals_and_calculates_totals(problem, status) -> None:
    forward, _, keeper, _, _ = problem.players
    selected = [forward, keeper]

    result = build_result(problem, status, selected, 0.25)

    assert result == Result(status, [keeper, forward], 8, 10, 0.25)
    assert result.players[0] is keeper and result.players[1] is forward
    assert selected == [forward, keeper]
    selected.clear()
    assert result.players == [keeper, forward]


def test_build_result_preserves_zero_points_and_search_counters(problem: Problem) -> None:
    forward, _, _, keeper, _ = problem.players
    result = build_result(
        problem, "optimal", [keeper, forward], 0.5,
        nodes_explored=10, nodes_pruned=3, pruned_feasibility=2, pruned_bound=1,
    )
    assert result == Result("optimal", [keeper, forward], 8, 0, 0.5, 10, 3, 2, 1)


def test_build_result_supports_timeout_without_team(problem: Problem) -> None:
    result = build_result(problem, "timeout", None, 0, nodes_explored=0)
    assert result == Result("timeout", None, None, None, 0, nodes_explored=0)


def test_build_result_supports_infeasible_without_team(problem: Problem) -> None:
    result = build_result(
        replace(problem, budget=0), "infeasible", None, 0.1,
        nodes_explored=0, nodes_pruned=0, pruned_feasibility=0, pruned_bound=0,
    )
    assert result == Result("infeasible", None, None, None, 0.1, 0, 0, 0, 0)


@pytest.mark.parametrize("status", ["optimal", "feasible", "skipped"])
def test_build_result_rejects_invalid_status_without_team(problem, status) -> None:
    with pytest.raises(ValueError):
        build_result(problem, status, None, 0)


def test_build_result_rejects_invalid_problem_or_team(problem: Problem) -> None:
    forward, _, _, keeper, _ = problem.players
    with pytest.raises(ValueError):
        build_result(replace(problem, budget=-1), "timeout", None, 0)
    with pytest.raises(ValueError):
        build_result(problem, "timeout", [], 0)
    with pytest.raises(ValueError):
        build_result(problem, "feasible", [keeper, replace(forward)], 0)
    with pytest.raises(ValueError):
        build_result(problem, "infeasible", [keeper, forward], 0)


@pytest.mark.parametrize("elapsed", [-1, True, float("nan"), float("inf")])
def test_build_result_rejects_invalid_elapsed_time(problem, elapsed) -> None:
    with pytest.raises(ValueError):
        build_result(problem, "timeout", None, elapsed)


@pytest.mark.parametrize(
    "counters",
    [
        {"nodes_explored": -1},
        {"pruned_feasibility": True},
        {"pruned_bound": 1.0},
        {"nodes_explored": 1, "nodes_pruned": 2},
        {"nodes_pruned": 3, "pruned_feasibility": 1, "pruned_bound": 1},
    ],
)
def test_build_result_rejects_inconsistent_counters(problem, counters) -> None:
    with pytest.raises(ValueError):
        build_result(problem, "timeout", None, 0, **counters)
