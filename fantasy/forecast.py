"""Transparent historical validation using only earlier matchweeks."""
from collections import defaultdict
from statistics import mean

METHODS=("Media previa","Última jornada","Forma ponderada")


def weighted(values):
    weights=range(1,len(values)+1)
    return sum(v*w for v,w in zip(values,weights))/sum(weights)


def validate_recent(players):
    """Walk-forward errors on available consecutive matchweeks.

    The current season average is deliberately excluded: it would leak future
    observations into historical predictions. Players with gaps are not treated
    as having scored zero. The sample is restricted to the available histories.
    """
    errors=defaultdict(list)
    weeks=set()
    used=set()
    for p in players:
        history=sorted(p.recent)
        for i in range(2,len(history)):
            window=history[max(0,i-3):i]
            week,actual=history[i]
            if any(b[0]!=a[0]+1 for a,b in zip(window,window[1:]+[(week,actual)])):
                continue
            prior=[v for _,v in window]
            predictions=(mean(prior),prior[-1],weighted(prior))
            for method,prediction in zip(METHODS,predictions):
                errors[method].append(prediction-actual)
            weeks.add(week)
            used.add(p.id)
    return [{"Modelo":m,"Predicciones":len(errors[m]),"MAE":mean(abs(e) for e in errors[m]),
             "Sesgo":mean(errors[m]),"Jugadores":len(used),"Jornadas":len(weeks)}
            for m in METHODS if errors[m]]
