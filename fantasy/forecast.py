"""Walk-forward validation in matchweek order, restricted to published scores."""
from collections import defaultdict
from math import sqrt
from statistics import mean

METHODS = ("Media previa", "Última jornada", "Forma ponderada", "Estimación 60/40")


def weighted(values):
    weights = range(1, len(values) + 1)
    return sum(v*w for v, w in zip(values, weights)) / sum(weights)


def validate_recent(players, first_week=1, last_week=38):
    """Predict each observed target with two consecutive previous observations.

    Reconstruct the historical mean from published weeks. A gap is never a zero.
    The target interval limits evaluation only, so earlier training data is retained.
    """
    errors = defaultdict(list)
    weeks = set()
    used = set()
    for player in players:
        history = sorted(player.history or player.recent)
        for i in range(2, len(history)):
            week, actual = history[i]
            if not first_week <= week <= last_week or history[i-2][0] != week-2:
                continue
            prior = [points for _, points in history[:i]]
            recent = prior[-5:]
            baseline = mean(prior)
            predictions = (baseline, prior[-1], weighted(recent), .6*baseline + .4*mean(recent))
            for method, prediction in zip(METHODS, predictions):
                errors[method].append(prediction - actual)
            weeks.add(week)
            used.add(player.id)
    return [{"Modelo": method, "Predicciones": len(values), "MAE": mean(map(abs, values)),
             "RMSE": sqrt(mean(e*e for e in values)), "Sesgo": mean(values),
             "Jugadores": len(used), "Jornadas": len(weeks)}
            for method, values in errors.items()]
