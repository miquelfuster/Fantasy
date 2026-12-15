"""Exact Pareto search with a minimum number of retained footballers.

Each state belongs to a position, quota and number of retained players. Within
that class a cheaper state with at least as many points dominates another.
A separate minimum-cost pass supplies a feasible incumbent before enumeration.
"""
from itertools import product
from time import perf_counter
from fantasy.optimizer import FORMATIONS, Lineup, score
from models import POSITIONS

MAX_STATES = 80_000


class SearchLimit(Exception):
    pass


def solve_retention(players, budget, formations, objective, locked, excluded,
                    retained_ids, min_retained, limit, seeds=()):
    start=perf_counter()
    deadline=start+limit
    byid={p.id:p for p in players}
    locked=set(locked)
    excluded=set(excluded)
    if locked & excluded or not (locked | excluded)<=byid.keys():
        raise ValueError("Jugadores obligatorios o excluidos incompatibles.")
    if any(score(byid[i],objective) is None for i in locked):
        raise ValueError("Un jugador obligatorio no tiene puntuación.")
    fixed=tuple(byid[i] for i in sorted(locked))
    eligible=[p for p in players if p.id not in locked|excluded and score(p,objective) is not None]
    fixed_cost=sum(p.price for p in fixed)
    fixed_score=sum(score(p,objective) for p in fixed)
    required=max(0,min_retained-sum(p.id in retained_ids for p in fixed))
    groups={pos:[p for p in eligible if p.position==pos] for pos in POSITIONS}
    rows=[]
    work=[]
    def check():
        if perf_counter()>=deadline:
            raise SearchLimit
    for formation in formations:
        q=FORMATIONS[formation].copy()
        for p in fixed:
            q[p.position]-=1
        if min(q.values())<0 or fixed_cost>budget:
            rows.append(Lineup(formation,"infeasible",(),None,None,None,0))
            continue
        # Enumerate at most product(q+1) ownership patterns for the cheap witness.
        choices=[]
        for pos,n in q.items():
            owned=sorted((p for p in groups[pos] if p.id in retained_ids),key=lambda p:(p.price,p.id))
            external=sorted((p for p in groups[pos] if p.id not in retained_ids),key=lambda p:(p.price,p.id))
            choices.append([(r,tuple(owned[:r]+external[:n-r])) for r in range(n+1)
                            if r<=len(owned) and n-r<=len(external)])
        best=None
        for pattern in product(*choices):
            if sum(r for r,_ in pattern)<required:
                continue
            team=fixed+tuple(p for _,part in pattern for p in part)
            cost=sum(p.price for p in team)
            if cost<=budget:
                value=sum(score(p,objective) for p in team)
                if best is None or (value,-cost)>(best[0],-best[1]):
                    best=(value,cost,team)
        # Keep any better compliant incumbent found in the initial search.
        for seed in seeds:
            if seed.formation==formation and seed.players and sum(p.id in retained_ids for p in seed.players)>=min_retained:
                team=seed.players
                cost=sum(p.price for p in team)
                value=sum(score(p,objective) for p in team)
                if cost<=budget and (best is None or (value,-cost)>(best[0],-best[1])):
                    best=(value,cost,team)
        if best is None:
            rows.append(Lineup(formation,"infeasible",(),None,None,None,0))
            continue
        upper=fixed_score+sum(sum(sorted((score(p,objective) for p in groups[pos]),reverse=True)[:n])
                              for pos,n in q.items())
        work.append((formation,q,best,upper))
    for index,(formation,q,best,upper) in enumerate(work):
        started=perf_counter()
        # Allocate remaining time across all feasible formations.
        global_deadline=start+limit
        deadline=started+max(0.,global_deadline-started)/(len(work)-index)
        nodes=0
        best_points,best_cost,best_team=best
        def offer(value,cost,team):
            nonlocal best_points,best_cost,best_team
            if (value,-cost)>(best_points,-best_cost):
                best_points,best_cost,best_team=value,cost,team
        def prune(states):
            out={}
            high=None
            for i,(cost,(value,team)) in enumerate(sorted(states.items())):
                if i%256==0:
                    check()
                if high is None or value>high:
                    out[cost]=(value,team)
                    high=value
            if len(out)>MAX_STATES:
                raise SearchLimit
            return out
        status="optimal" if best_points==upper else "timeout"
        try:
            if best_points!=upper:
                check()
                combined={0:{fixed_cost:(fixed_score,fixed)}}
                active=[(pos,n) for pos,n in q.items() if n]
                for pos,n in active:
                    local=[{} for _ in range(n+1)]
                    local[0]={0:{0:(0,())}}
                    for p in groups[pos]:
                        check()
                        owned=int(p.id in retained_ids)
                        value=score(p,objective)
                        for k in range(n,0,-1):
                            for r,previous in local[k-1].items():
                                target=local[k].setdefault(r+owned,{})
                                for c,(v,t) in previous.items():
                                    nodes+=1
                                    if nodes%256==0:
                                        check()
                                    cost=c+p.price
                                    if cost+fixed_cost<=budget and (cost not in target or v+value>target[cost][0]):
                                        target[cost]=(v+value,t+(p,))
                                    if len(target)>MAX_STATES:
                                        target=prune(target)
                                        local[k][r+owned]=target
                                local[k][r+owned]=prune(target)
                    merged={}
                    last=pos==active[-1][0]
                    for r1,a in combined.items():
                        for r2,b in local[n].items():
                            r=r1+r2
                            if last and r<required:
                                continue
                            target=merged.setdefault(r,{})
                            for c1,(v1,t1) in a.items():
                                for c2,(v2,t2) in b.items():
                                    nodes+=1
                                    if nodes%256==0:
                                        check()
                                    c=c1+c2
                                    v=v1+v2
                                    if c<=budget and (c not in target or v>target[c][0]):
                                        target[c]=(v,t1+t2)
                                        if last:
                                            offer(v,c,t1+t2)
                                    if len(target)>MAX_STATES:
                                        target=prune(target)
                                        merged[r]=target
                    combined={r:prune(states) for r,states in merged.items()}
                for r,states in combined.items():
                    if r>=required:
                        for c,(v,t) in states.items():
                            offer(v,c,t)
                status="optimal"
        except SearchLimit:
            status="optimal" if best_points==upper else "timeout"
        rows.append(Lineup(formation,status,tuple(sorted(best_team,key=lambda p:p.id)),best_points,
                           best_cost,best_points if status=="optimal" else upper,perf_counter()-started,nodes))
    rows.sort(key=lambda r:formations.index(r.formation))
    winner=max((r for r in rows if r.score is not None),key=lambda r:(r.score,-r.cost),default=None)
    certified=winner is not None and all(r.status=="infeasible" or
                (r.upper is not None and r.upper<=winner.score) for r in rows)
    return winner,certified,rows,perf_counter()-start
