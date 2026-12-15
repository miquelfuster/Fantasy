"""Mochila agrupada exacta mediante fronteras no dominadas (coste, puntos)."""
from algorithms._runtime import Runtime
from algorithms._bounds import Interrupted, check
from models import POSITIONS, Problem, Result

MAX_STATES = 100_000


def prune(states, run):
    """Menor coste e igual/mayor puntuación domina una extensión equivalente."""
    best=-1
    keep={}
    for i,(cost,(points,team)) in enumerate(sorted(states.items())):
        if i%256==0:
            check(run)
        if points>best:
            keep[cost]=(points,team)
            best=points
    return keep


def solve(problem: Problem, time_limit: float = 5.0) -> Result:
    run=Runtime(problem,time_limit)
    status=run.precheck()
    best=run.feasible_team
    best_points=sum(p.points for p in best) if best is not None else -1
    upper=None
    nodes=0
    def finish(state):
        return run.result(state,best,nodes_explored=nodes,
                          upper_bound=best_points if state=="optimal" else upper)
    if status:
        return finish(status)
    groups={pos:[] for pos in POSITIONS}
    for p in problem.players:
        groups[p.position].append(p)
    upper=sum(sum(sorted((p.points for p in groups[pos]),reverse=True)[:q])
              for pos,q in problem.quotas.items())
    if upper==best_points:
        return finish("optimal")
    try:
        combined={0:(0,())}
        for pos,q in problem.quotas.items():
            if not q:
                continue
            check(run)
            dp=[{} for _ in range(q+1)]
            dp[0]={0:(0,())}
            for p in sorted(groups[pos],key=lambda p:p.id):
                check(run)
                for k in range(q,0,-1):
                    states=dp[k]
                    for cost,(points,team) in dp[k-1].items():
                        nodes+=1
                        if nodes%256==0:
                            check(run)
                        c=cost+p.price_units
                        v=points+p.points
                        if c<=problem.budget and (c not in states or v>states[c][0]):
                            states[c]=(v,team+(p,))
                        if len(states)>MAX_STATES:
                            states=prune(states,run)
                            dp[k]=states
                            if len(states)>MAX_STATES:
                                raise Interrupted
                    dp[k]=prune(states,run)
            new={}
            for c1,(v1,t1) in combined.items():
                for c2,(v2,t2) in dp[q].items():
                    nodes+=1
                    if nodes%256==0:
                        check(run)
                    c=c1+c2
                    v=v1+v2
                    if c<=problem.budget and (c not in new or v>new[c][0]):
                        new[c]=(v,t1+t2)
                    if len(new)>MAX_STATES:
                        new=prune(new,run)
                        if len(new)>MAX_STATES:
                            raise Interrupted
            combined=prune(new,run)
        if combined:
            _,(best_points,best)=max(combined.items(),key=lambda kv:(kv[1][0],-kv[0]))
            return finish("optimal")
        raise RuntimeError("La frontera perdió una solución factible.")
    except Interrupted:
        return finish("optimal" if upper==best_points else "timeout")
