"""Reproducible practice scenarios drawn exclusively from the supplied catalogue."""
from dataclasses import dataclass
from random import Random
from math import comb, prod

from fantasy.catalog import Footballer
from fantasy.optimizer import FORMATIONS, score


@dataclass(frozen=True)
class Practice:
    players: tuple[Footballer,...]
    cash: int
    seed: int
    formation: str


def random_squad(players, objective, seed, formation=None, *, squad_cap=None, cash_range=(5, 35)):
    """Sample a legal starting eleven with a simulated, not provider-supplied, cash balance."""
    rng=Random(seed)
    players=tuple(players)
    if len({p.id for p in players})!=len(players):
        raise ValueError("El catálogo contiene jugadores duplicados.")
    groups={pos:sorted((p for p in players if p.position==pos and score(p,objective) is not None),
                       key=lambda p:p.id) for pos in ("POR","DEF","MED","DEL")}
    feasible=[f for f,q in FORMATIONS.items() if all(len(groups[pos])>=n for pos,n in q.items())]
    low, high = cash_range
    if not 0 <= low <= high <= 10000:
        raise ValueError("Rango de saldo inválido.")
    if squad_cap is not None:
        prices = {pos: sorted(p.price for p in group) for pos, group in groups.items()}
        feasible = [f for f in feasible if sum(sum(prices[pos][:n])
                    for pos, n in FORMATIONS[f].items()) <= squad_cap]
    if formation is not None:
        feasible=[f for f in feasible if f==formation]
    if not feasible:
        raise ValueError("No se puede formar un once con estos jugadores y límites.")
    f=rng.choice(feasible)
    if squad_cap is None:
        team = tuple(p for pos, n in FORMATIONS[f].items() for p in rng.sample(groups[pos], n))
    else:
        # Start from the cheapest legal eleven. Replace each slot only within the cap.
        team = [p for pos, n in FORMATIONS[f].items()
                for p in sorted(groups[pos], key=lambda p: (p.price, p.id))[:n]]
        owned = {p.id for p in team}
        remaining = squad_cap - sum(p.price for p in team)
        slots = list(range(len(team)))
        rng.shuffle(slots)
        for i in slots:
            original = team[i]
            owned.remove(original.id)
            remaining += original.price
            options = [p for p in groups[original.position] if p.id not in owned and p.price <= remaining]
            team[i] = rng.choice(options)
            owned.add(team[i].id)
            remaining -= team[i].price
        team = tuple(team)
    cash = rng.randint(low, high) * 1_000_000
    return Practice(team,cash,seed,f)


def balanced_sample(players,formation,objective,size,seed=42):
    """Nested reproducible samples, with minimum quotas and alternatives in every position.

    Begin with the cheapest feasible positional core, then randomly add players
    in positional rounds. The samples share prefixes for fair scaling experiments.
    """
    if size<11:
        raise ValueError("La muestra necesita al menos once candidatos.")
    rng=Random(seed)
    eligible=sorted((p for p in players if score(p,objective) is not None),key=lambda p:p.id)
    if size>=len(eligible):
        return tuple(eligible)
    quotas=FORMATIONS[formation]
    core=[]
    remaining={}
    for pos,n in quotas.items():
        group=sorted((p for p in eligible if p.position==pos),key=lambda p:(p.price,p.id))
        core.extend(group[:n])
        tail=group[n:]
        rng.shuffle(tail)
        remaining[pos]=tail
    while len(core)<size and any(remaining.values()):
        for pos in quotas:
            if remaining[pos] and len(core)<size:
                core.append(remaining[pos].pop())
    return tuple(core)


def legal_combinations(players,formation):
    return prod(comb(sum(p.position==pos for p in players),n) for pos,n in FORMATIONS[formation].items())


def budget_for_experiment(players,formation,objective):
    """A reproducible intermediate budget between the cheapest and top-scoring eleven."""
    quotas=FORMATIONS[formation]
    groups={pos:[p for p in players if p.position==pos and score(p,objective) is not None] for pos in quotas}
    if any(len(groups[pos])<n for pos,n in quotas.items()):
        return None
    low=sum(sum(p.price for p in sorted(groups[pos],key=lambda p:(p.price,p.id))[:n]) for pos,n in quotas.items())
    high=sum(sum(p.price for p in sorted(groups[pos],key=lambda p:(-score(p,objective),p.price,p.id))[:n]) for pos,n in quotas.items())
    return low+(high-low)//2
