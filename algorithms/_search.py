"""Árbol incluir/no incluir con pila DFS (S15/S16).

Backtracking poda solo por factibilidad; Branch and Bound añade las cotas
de puntuación. Se usa profundidad, uno de los recorridos admitidos en S16.
"""
from algorithms._bounds import SCALE, Interrupted, dual_candidates, improve_incumbent, suffix_tables
from algorithms._runtime import Runtime
from algorithms.greedy import solve as greedy
from models import POSITIONS, Problem, Result


def search(problem: Problem, time_limit: float, use_bound: bool) -> Result:
    run = Runtime(problem, time_limit)
    explored = infeasible = bounded = 0
    best, best_points, root_upper = None, -1, None
    stack = []

    def offer(team, points):
        nonlocal best, best_points
        if points > best_points:
            best, best_points = tuple(team), points

    def finish(status, upper=None):
        if use_bound:
            if status == "optimal":
                upper = best_points
            elif upper is not None and best is not None:
                upper = max(best_points, upper)
                if status == "timeout" and upper == best_points:
                    status = "optimal"  # La cota ya demuestra optimalidad.
        else:
            upper = None
        return run.result(status, best, nodes_explored=explored,
                          nodes_pruned=infeasible + bounded,
                          pruned_feasibility=infeasible, pruned_bound=bounded,
                          upper_bound=upper)

    status = run.precheck()
    if run.feasible_team is not None:
        offer(run.feasible_team, sum(p.points for p in run.feasible_team))
    if status:
        return finish(status)
    quotas = tuple(problem.quotas[p] for p in POSITIONS)

    try:
        if use_bound:
            # Cota rápida de respaldo, incluso si se interrumpe el preprocesamiento.
            highest = dict.fromkeys(POSITIONS, 0)
            for p in problem.players:
                highest[p.position] = max(highest[p.position], p.points)
            root_upper = sum(problem.quotas[pos] * highest[pos] for pos in POSITIONS)
            # Una solución inicial rápida y otra candidata basada en el presupuesto.
            incumbent = greedy(problem, run.remaining())
            if incumbent.players is not None:
                offer(incumbent.players, incumbent.total_points)
            multipliers, chosen, root_upper = dual_candidates(problem, run, offer)
            if root_upper > best_points:
                improve_incumbent(problem, best, run, offer)
            # Si la relajación ya certifica la incumbente, no es necesario abrir ramas.
            if root_upper <= best_points:
                explored = bounded = 1
                return finish("optimal")
            ordered = sorted(problem.players, key=lambda p: (
                chosen * p.price_units - SCALE * p.points, p.price_units, p.id
            ))
        else:
            multipliers = ()
            ordered = sorted(problem.players, key=lambda p: (-p.points, p.id))
        positions, minimum, maximum = suffix_tables(ordered, quotas, multipliers, run)
    except Interrupted:
        return finish("timeout", root_upper)

    def upper_at(i, cost, points, pending, inherited):
        if not use_bound:
            return None
        balance = problem.budget - cost
        upper = inherited
        for m, table in zip(multipliers, maximum):
            groups = table[i]
            value = points + (m * balance + sum(groups[j][q] for j, q in enumerate(pending))) // SCALE
            upper = min(upper, value)
        return upper

    def min_cost(i, pending):
        groups = minimum[i]
        costs = [groups[j][q] for j, q in enumerate(pending)]
        return None if any(v is None for v in costs) else sum(costs)

    n = len(ordered)
    # En el DFS los estados abiertos conservan una cota heredada válida.
    # En timeout, su máximo junto a la incumbente certifica el intervalo restante.
    stack.append((0, 0, 0, quotas, (), root_upper))
    # Dominancia entre estados con mismo sufijo, cuotas y coste:
    # solo la puntuación acumulada más alta puede mejorar el óptimo.
    # El límite evita crecimiento ilimitado de la memoria.
    seen = {}
    while stack:
        if run.expired():
            upper = max((state[-1] for state in stack), default=root_upper) if use_bound else None
            return finish("timeout", upper)
        i, cost, points, pending, team, inherited = stack.pop()
        explored += 1
        needed = min_cost(i, pending)
        if needed is None or cost + needed > problem.budget:
            infeasible += 1
            continue
        if not any(pending):
            offer(team, points)
            continue
        upper = inherited
        if use_bound:
            if inherited <= best_points:
                bounded += 1
                continue
            upper = upper_at(i, cost, points, pending, inherited)
            if upper <= best_points:
                bounded += 1
                continue
            key = (i, pending, cost)
            previous = seen.get(key)
            if previous is not None and previous >= points:
                bounded += 1
                continue
            if len(seen) < 100_000 or previous is not None:
                seen[key] = points
        # Un estado factible con plazas pendientes tiene al menos un candidato.
        assert i < n
        p = ordered[i]
        pos = positions[i]
        stack.append((i + 1, cost, points, pending, team, upper))
        if pending[pos] > 0:
            rest = list(pending)
            rest[pos] -= 1
            stack.append((i + 1, cost + p.price_units, points + p.points,
                          tuple(rest), team + (p,), upper))
    return finish("optimal")
