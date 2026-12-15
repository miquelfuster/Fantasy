"""Regresiones deterministas de tiempo, decisiones voraces y cotas."""
from fractions import Fraction
from itertools import combinations
import random

import pytest

from algorithms import backtracking, branch_and_bound, brute_force, greedy
from algorithms._runtime import Runtime
from algorithms.common import minimum_cost_team
from data.generate_players import generate_players
from models import FORMATIONS, POSITIONS, Player, Problem, validate_solution


@pytest.mark.parametrize("method", (greedy, brute_force, backtracking, branch_and_bound))
def test_keep_feasible_team_after_precheck_timeout(monkeypatch, method):
    import algorithms._runtime as runtime

    ticks = iter([0.0, 0.0, 2.0])
    monkeypatch.setattr(runtime, "perf_counter", lambda: next(ticks, 2.0))
    players = [Player(1, "A", "POR", "C", 2, 5)]
    problem = Problem(players, 2, {"POR":1,"DEF":0,"MED":0,"DEL":0})
    result = method.solve(problem, 1)
    assert result.status == "timeout"
    assert result.players == players
    assert result.total_points == 5


def reference_greedy(problem):
    """Referencia independiente: enumera extensiones posibles de cada decisión."""
    ordered = sorted(problem.players, key=lambda p: (-Fraction(p.points, p.price_units), p.id))
    team = []
    k = sum(problem.quotas.values())
    for i, p in enumerate(ordered):
        candidate = team + [p]
        if len(candidate) > k:
            break
        if any(validate_solution(problem, candidate + list(rest))
               for rest in combinations(ordered[i+1:], k-len(candidate))):
            team = candidate
            if len(team) == k:
                return sorted(team, key=lambda p:p.id)
    return None


@pytest.mark.parametrize("seed", range(40))
def test_greedy_matches_reference_decisions(seed):
    rng = random.Random(seed)
    players = [Player(i+1, str(i), pos, "C", rng.randint(1, 15), rng.randint(0, 20))
               for i, pos in enumerate(POSITIONS*3)]
    problem = Problem(players, rng.randint(1, 50), {p:1 for p in POSITIONS})
    expected = reference_greedy(problem)
    actual = greedy.solve(problem)
    assert actual.players == expected
    assert actual.status == ("feasible" if expected is not None else "infeasible")


@pytest.mark.parametrize("formation", FORMATIONS)
def test_stress_greedy_two_thousand(formation):
    players = generate_players(2000, 123)
    q = FORMATIONS[formation].copy()
    cheapest = minimum_cost_team(Problem(players, 10**9, q))
    minimum = sum(p.price_units for p in cheapest)
    for budget in (minimum-1, minimum, minimum+1, 1000):
        problem = Problem(players, budget, q.copy())
        result = greedy.solve(problem, 5)
        if budget < minimum:
            assert result.status == "infeasible"
        else:
            assert result.status == "feasible"
            assert validate_solution(problem, result.players)


def test_runtime_includes_result_construction(monkeypatch):
    import algorithms._runtime as runtime

    ticks = iter([0.0, 1.0, 2.0])
    monkeypatch.setattr(runtime, "perf_counter", lambda: next(ticks, 2.0))
    problem = Problem([Player(1,"A","POR","C",1,1)], 1,
                      {"POR":1,"DEF":0,"MED":0,"DEL":0})
    result = Runtime(problem, 10).result("feasible", problem.players)
    assert result.elapsed_seconds == 2.0


def test_certificate_when_relaxation_proves_optimum_before_timeout(monkeypatch):
    import algorithms._search as search
    from algorithms._bounds import Interrupted
    from models import Result

    players = [Player(1,"A","POR","C",1,1), Player(2,"B","POR","C",2,5)]
    problem = Problem(players, 2, {"POR":1,"DEF":0,"MED":0,"DEL":0})
    monkeypatch.setattr(search, "greedy", lambda *args: Result("feasible", [players[0]], 1, 1, 0))
    monkeypatch.setattr(search, "dual_candidates", lambda *args: ((0,), 0, 5))
    def interrupted(problem, team, run, offer):
        offer([players[1]], 5)
        raise Interrupted
    monkeypatch.setattr(search, "improve_incumbent", interrupted)
    result = branch_and_bound.solve(problem)
    assert result.status == "optimal" and result.upper_bound == 5
