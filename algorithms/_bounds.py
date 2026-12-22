"""Cotas por posición y relajación del presupuesto (ampliación de S16).

Una adaptación segura de la cota fraccionaria de S16 toma el mínimo
de las cotas por posición (sin precio) y fraccionaria (sin cupos). Aquí conservamos las cuotas y ajustamos los puntos
según el precio, para podar mejor con el catálogo grande.

Para un multiplicador no negativo m/S, toda extensión factible satisface:
S*P <= m*saldo + suma de los q mayores (S*p - m*c) por posición.
La extensión gasta como máximo el saldo, y elegir las q mayores por
posición no puede empeorar su puntuación ajustada. m=0 ignora el precio.
Las sumas de mejores q se precalculan por sufijo con una recurrencia 0/1.
Dividir y redondear hacia abajo conserva la cota: los puntos son enteros.
"""
from models import POSITIONS

SCALE = 10**9


class Interrupted(Exception):
    """El cálculo cooperativo alcanzó el límite temporal."""


def check(run):
    if run.expired():
        raise Interrupted


def dual_candidates(problem, run, offer):
    """Localiza multiplicadores útiles y ofrece onces factibles a la incumbente."""
    groups = {pos: [] for pos in POSITIONS}
    for player in problem.players:
        groups[player.position].append(player)

    def evaluate(multiplier):
        check(run)
        team = []
        for pos, candidates in groups.items():
            check(run)
            ranked = sorted(candidates, key=lambda p: (
                multiplier * p.price_units - SCALE * p.points, p.price_units, p.id
            ))
            team.extend(ranked[:problem.quotas[pos]])
        cost = sum(p.price_units for p in team)
        points = sum(p.points for p in team)
        if cost <= problem.budget:
            offer(team, points)
        return cost, (SCALE * points + multiplier * (problem.budget - cost)) // SCALE

    cost, upper = evaluate(0)
    if cost <= problem.budget:
        return (0,), 0, upper

    # A partir de este valor, el coste domina cualquier diferencia de puntos.
    high = SCALE * (max(p.points for p in problem.players) + 1)
    low = 0
    candidates = [(upper, 0)]
    # La elección con empate a menor coste tiene coste monótono respecto a m.
    # Limitamos las evaluaciones incluso con enteros de entrada muy grandes.
    for _ in range(48):
        if high - low <= 1:
            break
        mid = (low + high) // 2
        cost, upper = evaluate(mid)
        candidates.append((upper, mid))
        if cost > problem.budget:
            low = mid
        else:
            high = mid
    for m in {low, high}:
        _, upper = evaluate(m)
        candidates.append((upper, m))
    best_upper, best_m = min(candidates)
    # Pocos multiplicadores, elegidos en la raíz y reutilizados en cada nodo.
    multipliers = tuple(dict.fromkeys((best_m, 0, best_m // 2,
                                      best_m * 3 // 2, best_m * 2, high, low)))
    return multipliers, best_m, best_upper


def suffix_tables(ordered, quotas, multipliers, run):
    """Mínimo coste y mejores puntuaciones ajustadas por sufijo/posición/cuota.

    Cada fila comparte las tablas de las tres posiciones no modificadas.
    None representa una cuota imposible, sin centinelas numéricos.
    """
    index = {pos: j for j, pos in enumerate(POSITIONS)}
    positions = [index[p.position] for p in ordered]
    n = len(ordered)
    zero = tuple((0,) + (None,) * q for q in quotas)
    minimum = [zero] * (n + 1)
    maximum = [[zero] * (n + 1) for _ in multipliers]
    for i in range(n - 1, -1, -1):
        check(run)
        p, pos = ordered[i], positions[i]
        qmax = quotas[pos]
        old = minimum[i + 1][pos]
        row = list(old)
        for q in range(1, qmax + 1):
            if old[q - 1] is not None:
                candidate = old[q - 1] + p.price_units
                if row[q] is None or candidate < row[q]:
                    row[q] = candidate
        groups = list(minimum[i + 1])
        groups[pos] = tuple(row)
        minimum[i] = tuple(groups)
        for m, table in zip(multipliers, maximum):
            old = table[i + 1][pos]
            row = list(old)
            value = SCALE * p.points - m * p.price_units
            for q in range(1, qmax + 1):
                if old[q - 1] is not None:
                    candidate = old[q - 1] + value
                    if row[q] is None or candidate > row[q]:
                        row[q] = candidate
            groups = list(table[i + 1])
            groups[pos] = tuple(row)
            table[i] = tuple(groups)
    return positions, minimum, maximum


def improve_incumbent(problem, team, run, offer, steps=8):
    """Mejora local conservando cuotas y presupuesto; no certifica el óptimo."""
    team = list(team)
    ids = {p.id for p in team}
    balance = problem.budget - sum(p.price_units for p in team)
    points = sum(p.points for p in team)
    groups = {pos: [] for pos in POSITIONS}
    for player in problem.players:
        groups[player.position].append(player)

    for _ in range(steps):
        check(run)
        best = None
        for i, current in enumerate(team):
            for candidate in groups[current.position]:
                check(run)
                if candidate.id in ids:
                    continue
                extra = candidate.price_units - current.price_units
                gain = candidate.points - current.points
                if extra > balance or gain < 0 or (gain == 0 and extra >= 0):
                    continue
                key = (gain, -extra, -candidate.id, -current.id)
                if best is None or key > best[0]:
                    best = (key, i, candidate, extra, gain)
        if best is None:
            return
        _, i, candidate, extra, gain = best
        ids.remove(team[i].id)
        ids.add(candidate.id)
        team[i] = candidate
        balance -= extra
        points += gain
        offer(team, points)
