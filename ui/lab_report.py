"""Representación de resultados medidos y ejemplos didácticos del laboratorio."""
from html import escape
from typing import Mapping

from fantasy.lab import EXPLAIN
from fantasy.optimizer import Lineup
from ui.editorial import state_chip
from ui.tactical import format_points

STATUS = {
    "optimal": "Óptimo certificado",
    "feasible": "Factible",
    "timeout": "Límite alcanzado",
    "infeasible": "Inviable",
    "skipped": "Omitido",
}


def lab_verdict(diagnosis: Mapping) -> str:
    """No presenta una brecha exacta si el óptimo no está certificado."""
    if diagnosis["conflict"]:
        text = "Resultados incompatibles"
        explanation = "No se publica una puntuación óptima. Revisa los resultados técnicos."
    elif diagnosis["infeasible"]:
        text = "Sin once factible"
        explanation = "Las restricciones del escenario impiden construir el once."
    elif diagnosis["optimum"] is not None:
        text = format_points(diagnosis["optimum"]) + " pts"
        explanation = "Óptimo certificado: ningún once factible puede superar esta puntuación."
    elif diagnosis["lower"] is not None:
        text = format_points(diagnosis["lower"]) + " pts"
        explanation = "Mejor solución encontrada; el máximo aún no se ha demostrado."
    else:
        text = "N/D"
        explanation = "No se ha obtenido una solución que permita comparar puntuaciones."
    fastest = diagnosis["fastest"] or "Sin certificado individual"
    lower = format_points(diagnosis["lower"])
    upper = format_points(diagnosis["upper"])
    interval = f"{lower} — {upper} pts" if lower != "N/D" and upper != "N/D" and not diagnosis["conflict"] else "N/D"
    return (
        '<div class="lab-verdict">'
        f'<div><small>RESULTADO DEL EXPERIMENTO</small><strong>{escape(text)}</strong><span>{escape(explanation)}</span></div>'
        f'<div><small>INTERVALO CERTIFICABLE</small><b>{escape(interval)}</b><span>Cotas inferior y superior disponibles</span></div>'
        f'<div><small>MÉTODO EXACTO MÁS RÁPIDO</small><b>{escape(fastest)}</b><span>En esta ejecución, no en general</span></div></div>'
    )


def race_markup(name: str, result: Lineup, elapsed: float, maximum: float, optimum: int | None) -> str:
    verb, explanation, _ = EXPLAIN[name]
    skipped = result.status == "skipped"
    duration = "—" if skipped else f"{elapsed * 1000:.3f}".replace(".", ",") + " ms"
    fraction = 0 if skipped else min(100., max(0., elapsed / max(maximum, 1e-12) * 100.))
    gap = "N/D" if optimum is None or result.score is None else format_points(optimum - result.score) + " pts"
    score = format_points(result.score)
    kind = " race-primary" if name == "Branch and Bound" else ""
    status = state_chip(result.status, STATUS[result.status])
    return (
        f'<article class="race-row race-{result.status}{kind}">'
        f'<div><small>{escape(verb.upper())}</small><b>{escape(name)}</b><span>{escape(explanation)}</span></div>'
        f'<div class="race-time"><small>TIEMPO TRANSCURRIDO</small><strong>{duration}</strong>'
        f'<div class="race-track" aria-hidden="true"><i style="width:{fraction:.3f}%"></i></div></div>'
        f'<div class="race-score"><small>PUNTUACIÓN</small><strong>{score}</strong>{status}'
        f'<span class="race-gap">Brecha certificada: {gap}</span></div></article>'
    )


def didactic_example() -> str:
    """Problema mínimo independiente; no es una traza de los solvers."""
    return (
        '<section class="didactic-example">'
        '<header><small>EJEMPLO DIDÁCTICO · NO ES UNA EJECUCIÓN REAL</small>'
        '<h3>Por qué una decisión local puede fallar</h3></header>'
        '<p>Dos posiciones, una plaza por posición y un presupuesto de 10 unidades. '
        'Queremos maximizar los puntos, no ahorrar.</p>'
        '<div class="didactic-grid"><div><b>POSICIÓN A</b><span>A1 · coste 4 · 8 pts</span>'
        '<span>A2 · coste 6 · 11 pts</span></div>'
        '<div><b>POSICIÓN B</b><span>B1 · coste 4 · 10 pts</span>'
        '<span>B2 · coste 6 · 12 pts</span></div></div>'
        '<div class="didactic-grid result"><div><small>ELECCIÓN LOCAL POR RENTABILIDAD</small>'
        '<b>B1 + A1 = 18 pts</b><span>Coste 8</span></div>'
        '<div><small>MEJOR COMBINACIÓN FACTIBLE</small><b>B1 + A2 = 21 pts</b><span>Coste 10</span></div></div>'
        '<p>Fuerza bruta examina los cuatro pares; Backtracking descarta el par que cuesta 12. '
        'Branch and Bound puede además descartar ramas cuya cota no supere 21. '
        'La programación dinámica conserva alternativas no dominadas y combina las posiciones.</p></section>'
    )
