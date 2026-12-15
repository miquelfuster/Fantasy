"""Enumeración exhaustiva por posición: no visita combinaciones de cuotas inválidas."""
from itertools import combinations
from math import comb, prod

from algorithms._runtime import Runtime
from models import POSITIONS, Problem, Result


def combination_count(problem: Problem) -> int:
    return prod(comb(sum(p.position==pos for p in problem.players),q)
                for pos,q in problem.quotas.items())


def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    run = Runtime(problem, time_limit)
    status = run.precheck()
    if status:
        return run.result(status, run.feasible_team, nodes_explored=0)
    groups=[(tuple(sorted((p for p in problem.players if p.position==pos),key=lambda p:p.id)),
             problem.quotas[pos]) for pos in POSITIONS]
    best=tuple(run.feasible_team)
    best_points=sum(p.points for p in best)
    explored=0
    def enumerate_teams(i,team):
        if i==len(groups):
            yield team
            return
        group,quota=groups[i]
        for part in combinations(group,quota):
            yield from enumerate_teams(i+1,team+part)
    for team in enumerate_teams(0,()):
        if run.expired():
            return run.result("timeout",best,nodes_explored=explored)
        explored+=1
        cost=sum(p.price_units for p in team)
        points=sum(p.points for p in team)
        if cost<=problem.budget and points>best_points:
            best,best_points=team,points
    return run.result("optimal",best,nodes_explored=explored)
