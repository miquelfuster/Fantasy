"""Servicio del optimizador real: restricciones, puntuación y formación automática."""
from dataclasses import dataclass
from time import perf_counter

from algorithms import branch_and_bound, pareto, greedy, brute_force, backtracking
from algorithms.common import minimum_cost_team
from models import Player, Problem, POSITIONS
from fantasy.catalog import Footballer

FORMATIONS = {f:dict(zip(POSITIONS,(1,*map(int,f.split("-"))))) for f in
              ("4-3-3","4-4-2","3-5-2","3-4-3","4-5-1","5-4-1","5-3-2")}
METHODS={"Branch and Bound":branch_and_bound.solve,"Programación dinámica":pareto.solve,
         "Greedy":greedy.solve,"Backtracking":backtracking.solve,"Fuerza bruta":brute_force.solve}


@dataclass
class Lineup:
    formation: str
    status: str
    players: tuple[Footballer,...]
    score: int | None  # centésimas, también para histórico
    cost: int | None
    upper: int | None
    seconds: float
    nodes: int | None = None
    pruned: int | None = None
    retention_fallback: bool = False  # Se recurrió a PD para respetar el máximo de ventas.


def score(player, objective):
    if objective=="Histórico":
        return None if player.points is None else player.points*100
    if objective=="Media":
        return player.average
    if objective=="Estimación":
        return player.projection()
    if objective=="Forma reciente":
        from fantasy.forecast import weighted
        from decimal import Decimal, ROUND_HALF_UP
        if not player.recent:
            return player.average
        recent=[v for _,v in sorted(player.recent)]
        return int(Decimal(str(weighted(recent)*100)).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
    raise ValueError("Objetivo desconocido.")


def optimize(players, budget, formations, objective="Estimación", locked=(), excluded=(),
             method="Branch and Bound", limit=3.0, owned=False):
    """Presupuesto exacto, puntuaciones con signo; utiliza los cinco métodos del comparador.

    La traslación de puntuaciones hace compatibles los datos reales negativos con
    el modelo base no negativo. Como todas las plantillas tienen once plazas,
    restar la constante recupera exactamente el objetivo original.
    """
    from math import comb,isfinite
    start=perf_counter()
    if budget is not None and (not isinstance(budget,int) or isinstance(budget,bool) or budget<0):
        raise ValueError("Presupuesto inválido.")
    if not isfinite(limit) or limit<0 or method not in METHODS:
        raise ValueError("Método o límite inválido.")
    formations=tuple(dict.fromkeys(formations))
    if not formations or any(f not in FORMATIONS for f in formations):
        raise ValueError("Formación inválida.")
    lookup={p.id:p for p in players}
    if len(lookup)!=len(players):
        raise ValueError("Jugadores duplicados.")
    locked=set(locked); excluded=set(excluded)
    if locked & excluded or not locked<=lookup.keys() or not excluded<=lookup.keys():
        raise ValueError("Los jugadores obligatorios y excluidos deben ser distintos y pertenecer al catálogo.")
    selected=tuple(lookup[i] for i in sorted(locked))
    scores = {p.id: score(p, objective) for p in players if p.id not in excluded}
    eligible = [p for p in players if scores.get(p.id) is not None]
    if any(scores[p.id] is None for p in selected):
        raise ValueError("Un jugador obligatorio no tiene datos para este objetivo.")
    # Sin restricción de precio, ordenar por puntos en cada posición es exacto.
    # No hace falta simular un presupuesto artificial ni explorar ramas.
    if owned or budget is None:
        ranked = {pos: sorted((p for p in eligible if p.position == pos and p.id not in locked),
                              key=lambda p: (-scores[p.id], p.price, p.id)) for pos in POSITIONS}
        rows=[]
        for formation in formations:
            started=perf_counter()
            q=FORMATIONS[formation].copy()
            for p in selected:
                q[p.position]-=1
            if any(v<0 for v in q.values()):
                rows.append(Lineup(formation,"infeasible",(),None,None,None,0))
                continue
            team=list(selected)
            for pos,need in q.items():
                team.extend(ranked[pos][:need])
            if len(team)!=11:
                rows.append(Lineup(formation,"infeasible",(),None,None,None,perf_counter()-started))
                continue
            total=sum(scores[p.id] for p in team)
            cost=sum(p.price for p in team)
            rows.append(Lineup(formation,"optimal",tuple(sorted(team,key=lambda p:p.id)),
                               total,cost,total,perf_counter()-started))
        winner=max((r for r in rows if r.score is not None),
                   key=lambda r:(r.score,-r.cost),default=None)
        return winner,winner is not None,rows,perf_counter()-start
    shift=max(0,-min((scores[p.id] for p in eligible),default=0))
    fixed_score=sum(scores[p.id] for p in selected)
    fixed_cost=sum(p.price for p in selected)
    candidates=[Player(p.id,p.name,p.position,p.club,p.price,scores[p.id]+shift)
                for p in eligible if p.id not in locked]
    remaining_budget=budget-fixed_cost
    work=[]
    result=[]
    for formation in formations:
        q=FORMATIONS[formation].copy()
        for p in selected:
            q[p.position]-=1
        if any(v<0 for v in q.values()) or remaining_budget<0:
            result.append(Lineup(formation,"infeasible",(),None,None,None,0))
            continue
        if not any(q.values()):
            result.append(Lineup(formation,"optimal",selected,fixed_score,fixed_cost,fixed_score,0))
            continue
        problem=Problem(candidates,remaining_budget,q)
        team=minimum_cost_team(problem)
        if team is None:
            result.append(Lineup(formation,"infeasible",(),None,None,None,0))
            continue
        work.append((formation,problem,team))
    for i,(formation,problem,minimum) in enumerate(work):
        k=sum(problem.quotas.values())
        remain=max(0.0,limit-(perf_counter()-start))
        allot=remain/(len(work)-i)
        if method=="Fuerza bruta" and brute_force.combination_count(problem)>1_000_000:
            result.append(Lineup(formation,"skipped",(),None,None,None,0))
            continue
        # Fallback factible incluso si se agotó el tiempo antes de esta formación.
        if allot<=0:
            solver_result=None
        else:
            solver_result=METHODS[method](problem,allot)
        team=(solver_result.players if solver_result and solver_result.players is not None else minimum)
        full=tuple(sorted((*selected,*(lookup[p.id] for p in team)),key=lambda p:p.id))
        actual=sum(scores[p.id] for p in full)
        cost=sum(p.price for p in full)
        status=solver_result.status if solver_result else "timeout"
        if status=="infeasible":
            raise RuntimeError("El solver contradice una solución factible verificada.")
        upper=None
        if solver_result and solver_result.upper_bound is not None:
            upper=solver_result.upper_bound-k*shift+fixed_score
        if status=="optimal":
            upper=actual
        # Cota elemental válida también cuando el algoritmo no tiene certificado propio.
        q=problem.quotas
        trivial=fixed_score+sum(sum(sorted((p.points-shift for p in candidates if p.position==pos),
                                           reverse=True)[:q[pos]]) for pos in POSITIONS)
        upper=trivial if upper is None else min(upper,trivial)
        if actual>upper:
            raise RuntimeError("Cota incompatible con la puntuación obtenida.")
        if upper==actual and method!="Greedy":
            status="optimal"
        result.append(Lineup(formation,status,full,actual,cost,upper,
                             solver_result.elapsed_seconds if solver_result else 0,
                             solver_result.nodes_explored if solver_result else None,
                             solver_result.nodes_pruned if solver_result else None))
    result.sort(key=lambda r:formations.index(r.formation))
    valid=[r for r in result if r.score is not None]
    winner=max(valid,key=lambda r:(r.score,-r.cost)) if valid else None
    certified=winner is not None and all(r.status=="infeasible" or
                (r.upper is not None and r.upper<=winner.score) for r in result)
    return winner,certified,result,perf_counter()-start
