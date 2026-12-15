"""Comparison of measured runs; no invented metrics or ranking of timeouts as optima."""
from fantasy.optimizer import METHODS, optimize

EXPLAIN={
    "Fuerza bruta":("Enumerar","Prueba cada once que cumple las posiciones. Garantiza el máximo si termina.","O(k · ∏ C(nᵢ,qᵢ))"),
    "Greedy":("Elegir localmente","Prioriza la relación puntos/precio y comprueba que aún puede completar el equipo. Puede perder el óptimo.","O(n log n + nk)"),
    "Backtracking":("Retroceder","Construye el once por decisiones y abandona ramas que no pueden cumplir las restricciones.","Exponencial en el peor caso"),
    "Branch and Bound":("Acotar y podar","Usa una solución factible y cotas superiores para descartar ramas que no pueden mejorarla.","Exponencial en el peor caso"),
    "Programación dinámica":("Reutilizar estados","Conserva fronteras no dominadas de coste y puntos por posición y cuota.","Depende del tamaño de las fronteras"),
}
ORDER=tuple(EXPLAIN)


def compare(players,budget,formation,objective,limit):
    results={}
    for name in ORDER:
        _,_,rows,elapsed=optimize(players,budget,(formation,),objective,method=name,limit=limit)
        results[name]=(rows[0],elapsed)
    return results


def summarize(results):
    runs=[(name,r,elapsed) for name,(r,elapsed) in results.items()]
    feasible=[r.score for _,r,_ in runs if r.score is not None]
    bounds=[r.upper for _,r,_ in runs if r.upper is not None]
    lower=max(feasible,default=None)
    upper=min(bounds,default=None)
    proofs={r.score for _,r,_ in runs if r.status=="optimal"}
    infeasible=any(r.status=="infeasible" for _,r,_ in runs)
    conflict=(len(proofs)>1 or (lower is not None and upper is not None and lower>upper)
              or (infeasible and lower is not None))
    optimum=lower if not conflict and lower is not None and lower==upper else None
    certified=[(name,elapsed) for name,r,elapsed in runs if r.status=="optimal" and r.score==optimum]
    fastest=min(certified,key=lambda x:x[1])[0] if certified else None
    return {"lower":lower,"upper":upper,"optimum":optimum,"conflict":conflict,
            "infeasible":infeasible and not conflict,"fastest":fastest}
