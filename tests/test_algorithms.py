"""Pruebas cruzadas y casos límite de los cuatro métodos."""
from itertools import combinations
import random

import pytest

from algorithms import brute_force, greedy, backtracking, branch_and_bound
from models import Player, Problem, validate_solution

METHODS = (brute_force, greedy, backtracking, branch_and_bound)
QUOTAS = {"POR": 1, "DEF": 0, "MED": 0, "DEL": 1}


def player(i, pos, cost, pts):
    return Player(i, str(i), pos, "Club", cost, pts)


def case_a():
    return Problem([player(1, "POR", 2, 6), player(2, "POR", 6, 14),
                    player(3, "DEL", 2, 2), player(4, "DEL", 6, 9)], 8, QUOTAS.copy())


@pytest.mark.parametrize("method", METHODS)
def test_counterexample(method):
    problem = case_a()
    result = method.solve(problem)
    assert validate_solution(problem, result.players)
    assert result.total_points == (15 if method is greedy else 16)
    assert result.status == ("feasible" if method is greedy else "optimal")
    assert result.total_cost == 8


def test_greedy_can_complete():
    problem = Problem([player(1, "POR", 7, 70), player(2, "POR", 3, 9),
                       player(3, "DEL", 5, 10)], 8, QUOTAS.copy())
    assert greedy.solve(problem).total_points == 19


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("budget", [0, 1, 3])
def test_infeasible(method, budget):
    problem = case_a()
    problem.budget = budget
    result = method.solve(problem)
    assert result.status == "infeasible" and result.players is None


@pytest.mark.parametrize("method", METHODS)
def test_empty_catalog(method):
    assert method.solve(Problem([], 100, QUOTAS.copy())).status == "infeasible"


@pytest.mark.parametrize("method", METHODS)
def test_zero_limit(method):
    result = method.solve(case_a(), 0)
    assert result.status == "timeout" and result.players is None


@pytest.mark.parametrize("method", METHODS)
def test_invalid_problem_and_limit(method):
    problem = case_a()
    with pytest.raises(ValueError):
        method.solve(problem, -1)
    problem.players.append(problem.players[0])
    with pytest.raises(ValueError):
        method.solve(problem)


@pytest.mark.parametrize("method", METHODS)
def test_zero_points_and_ties(method):
    problem = Problem([player(1, "POR", 2, 0), player(2, "POR", 2, 0),
                       player(3, "DEL", 3, 0)], 5, QUOTAS.copy())
    result = method.solve(problem)
    assert result.total_points == 0
    assert validate_solution(problem, result.players)


@pytest.mark.parametrize("seed", range(30))
def test_exact_methods_agree(seed):
    rng = random.Random(seed)
    players = [player(i+1, pos, rng.randint(1, 12), rng.randint(0, 25))
               for i, pos in enumerate(["POR"]*3+["DEF"]*4+["MED"]*3+["DEL"]*3)]
    problem = Problem(players, rng.randint(7, 50),
                      {"POR": 1, "DEF": 2, "MED": 1, "DEL": 1})
    original = players.copy(), problem.quotas.copy()
    # Referencia independiente, no utiliza las podas.
    valid = [sum(p.points for p in team) for team in combinations(players, 5)
             if sum(p.price_units for p in team) <= problem.budget
             and all(sum(p.position == pos for p in team) == q
                     for pos, q in problem.quotas.items())]
    optimum = max(valid, default=None)
    for method in METHODS:
        result = method.solve(problem)
        if optimum is None:
            assert result.status == "infeasible"
        else:
            assert validate_solution(problem, result.players)
            assert result.total_cost == sum(p.price_units for p in result.players)
            assert result.total_points == sum(p.points for p in result.players)
            assert result.total_points <= optimum
            if method is not greedy:
                assert result.status == "optimal" and result.total_points == optimum
            if method in (backtracking, branch_and_bound):
                assert result.nodes_pruned == result.pruned_feasibility + result.pruned_bound
                assert result.nodes_pruned <= result.nodes_explored
        assert problem.players == original[0] and problem.quotas == original[1]


def test_bound_prunes_root_when_incumbent_is_optimal():
    problem = Problem([player(1, "POR", 2, 10), player(2, "POR", 2, 3),
                       player(3, "DEL", 2, 10), player(4, "DEL", 2, 3)], 4, QUOTAS.copy())
    result = branch_and_bound.solve(problem)
    assert result.status == "optimal" and result.total_points == 20
    assert result.pruned_bound == 1 and result.nodes_explored == 1
