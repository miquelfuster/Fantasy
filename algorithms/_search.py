"""Motor DFS compartido: mismas ramas y podas de factibilidad para ambos métodos."""

from algorithms._runtime import Runtime
from algorithms.greedy import solve as greedy
from models import POSITIONS, Problem, Result


def search(problem: Problem, time_limit: float, use_bound: bool) -> Result:
    run = Runtime(problem, time_limit)
    explored = infeasible = bounded = 0
    best = None
    best_points = -1

    def finish(status):
        return run.result(status, best, nodes_explored=explored,
                          nodes_pruned=infeasible + bounded,
                          pruned_feasibility=infeasible, pruned_bound=bounded)

    status = run.precheck()
    if status:
        return finish(status)
    if use_bound:
        incumbent = greedy(problem, run.remaining())
        if incumbent.players is not None:
            best = tuple(incumbent.players)
            best_points = incumbent.total_points
        if run.expired():
            return finish("timeout")

    ordered = sorted(problem.players, key=lambda p: (-p.points, p.id))
    index = {pos: j for j, pos in enumerate(POSITIONS)}
    positions = [index[p.position] for p in ordered]
    n = len(ordered)
    # Conteos por sufijo, para verificar plazas disponibles en O(1).
    counts = [(0, 0, 0, 0)] * (n + 1)
    for i in range(n - 1, -1, -1):
        if run.expired():
            return finish("timeout")
        row = list(counts[i + 1])
        row[positions[i]] += 1
        counts[i] = tuple(row)

    # Pila explícita para evitar el límite de recursión con catálogos grandes.
    # Se añade exclusión primero para explorar inclusión antes (LIFO).
    stack = [(0, 0, 0, tuple(problem.quotas[p] for p in POSITIONS), ())]
    while stack:
        if run.expired():
            return finish("timeout")
        i, cost, points, pending, team = stack.pop()
        explored += 1
        if cost > problem.budget or any(q < 0 or q > a for q, a in zip(pending, counts[i])):
            infeasible += 1
            continue
        if not any(pending):
            if points > best_points:
                best, best_points = team, points
            continue
        if use_bound and best is not None:
            # Relajación del presupuesto: los mejores puntos por posición.
            need = list(pending)
            upper = points
            for j in range(i, n):
                if run.expired():
                    return finish("timeout")
                pos = positions[j]
                if need[pos]:
                    upper += ordered[j].points
                    need[pos] -= 1
                    if not any(need):
                        break
            if upper <= best_points:
                bounded += 1
                continue
        p = ordered[i]
        pos = positions[i]
        stack.append((i + 1, cost, points, pending, team))
        # No se crea una rama de inclusión si la posición está llena.
        if pending[pos] > 0:
            rest = list(pending)
            rest[pos] -= 1
            stack.append((i + 1, cost + p.price_units, points + p.points,
                          tuple(rest), team + (p,)))
    return finish("optimal" if best is not None else "infeasible")
