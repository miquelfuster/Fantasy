"""Verificación independiente de las cotas, optimalidad y timeouts."""
from itertools import combinations
from pathlib import Path
import random

import pytest

from algorithms import backtracking, branch_and_bound, brute_force, greedy
from algorithms._bounds import SCALE, suffix_tables
from algorithms._runtime import Runtime
from algorithms.common import build_result
from data_loader import load_players
from models import FORMATIONS, POSITIONS, Player, Problem, validate_solution

ROOT = Path(__file__).resolve().parents[1]


def fixture(seed):
    rng = random.Random(seed)
    players = [Player(i+1, str(i), pos, "Club", rng.randint(1, 25), rng.randint(0, 40))
               for i, pos in enumerate(POSITIONS * 3)]
    quotas = {pos: rng.randint(0, 2) for pos in POSITIONS}
    if not any(quotas.values()):
        quotas["POR"] = 1
    return Problem(players, rng.randint(5, 95), quotas)


@pytest.mark.parametrize("seed", range(60))
def test_exact_and_certified_bounds(seed):
    problem = fixture(seed)
    reference = brute_force.solve(problem)
    bounded = branch_and_bound.solve(problem)
    back = backtracking.solve(problem)
    assert bounded.status == back.status == reference.status
    assert bounded.total_points == back.total_points == reference.total_points
    if bounded.players:
        assert bounded.upper_bound == reference.total_points
        assert validate_solution(problem, bounded.players)
    # Si hay interrupción, la cota jamás puede ser inferior al verdadero óptimo.
    partial = branch_and_bound.solve(problem, 0.0002)
    if partial.players:
        assert validate_solution(problem, partial.players)
        assert partial.total_points <= reference.total_points
    if partial.upper_bound is not None:
        assert partial.upper_bound >= reference.total_points


def test_suffix_relaxations_against_exhaustive_extensions():
    problem = fixture(5)
    ordered = problem.players
    quotas = tuple(problem.quotas[p] for p in POSITIONS)
    multipliers = (0, 137, 1024, 5000)
    _, minimum, maximum = suffix_tables(ordered, quotas, multipliers, Runtime(problem, 5))
    for i in range(len(ordered)+1):
        for j, pos in enumerate(POSITIONS):
            group = [p for p in ordered[i:] if p.position == pos]
            for q in range(quotas[j]+1):
                teams = list(combinations(group, q))
                assert minimum[i][j][q] == min(
                    (sum(p.price_units for p in t) for t in teams), default=None)
                for m, table in zip(multipliers, maximum):
                    assert table[i][j][q] == max(
                        (sum(SCALE*p.points-m*p.price_units for p in t) for t in teams), default=None)


def reference_dp(problem):
    """Oráculo independiente por posición y coste exacto, solo para pruebas."""
    states = {0: 0}
    for pos, quota in problem.quotas.items():
        local = [dict() for _ in range(quota+1)]
        local[0][0] = 0
        for p in problem.players:
            if p.position != pos:
                continue
            for k in range(quota, 0, -1):
                for cost, points in local[k-1].items():
                    c = cost+p.price_units
                    if c <= problem.budget:
                        local[k][c] = max(local[k].get(c, -1), points+p.points)
        merged = {}
        for a, va in states.items():
            for b, vb in local[quota].items():
                if a+b <= problem.budget:
                    merged[a+b] = max(merged.get(a+b, -1), va+vb)
        states = merged
    return max(states.values(), default=None)


@pytest.mark.parametrize("formation", FORMATIONS)
def test_large_catalogue_against_dp(formation):
    problem = Problem(load_players(ROOT/"data"/"players.csv"), 1000, FORMATIONS[formation].copy())
    optimum = reference_dp(problem)
    result = branch_and_bound.solve(problem, 3.0)
    assert validate_solution(problem, result.players)
    assert result.total_points <= optimum
    assert result.upper_bound is not None and result.upper_bound >= optimum
    if result.status == "optimal":
        assert result.total_points == optimum
    else:
        assert result.status == "timeout"
        assert result.total_points >= 0.98 * optimum


def test_bad_upper_bound_is_rejected():
    problem = Problem([Player(1, "A", "POR", "C", 1, 5)], 1,
                      {"POR":1,"DEF":0,"MED":0,"DEL":0})
    for value in (True, -1, 4, 6):
        with pytest.raises(ValueError):
            build_result(problem,"optimal",problem.players,0,upper_bound=value)


def test_local_improvement_preserves_constraints():
    from algorithms._bounds import improve_incumbent
    players = [Player(1, "A", "POR", "C", 2, 1), Player(2, "B", "POR", "C", 3, 5),
               Player(3, "C", "DEL", "C", 2, 1), Player(4, "D", "DEL", "C", 3, 6)]
    problem = Problem(players, 6, {"POR":1,"DEF":0,"MED":0,"DEL":1})
    offered = []
    improve_incumbent(problem, [players[0], players[2]], Runtime(problem, 5),
                      lambda team, points: offered.append((tuple(team), points)))
    assert offered[-1][1] == 11
    assert all(validate_solution(problem, t) for t, _ in offered)
