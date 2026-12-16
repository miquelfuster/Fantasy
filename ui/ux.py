"""Ayudas de navegación y resúmenes de resultados; sin modificar los cálculos."""
from html import escape
from typing import Mapping, Sequence

from fantasy.optimizer import Lineup
from fantasy.transfers import TransferPlan
from ui.reporting import exact_euros
from ui.tactical import format_points

FLOWS = {
    "Optimizador": ("Configura el once", "Calcula", "Revisa la alineación"),
    "Mi equipo": ("Prepara tu plantilla", "Define la estrategia", "Revisa el plan"),
    "Mercado": ("Busca jugadores", "Explora estadísticas", "Compara fichajes"),
    "Análisis algorítmico": ("Define el problema", "Ejecuta los métodos", "Interpreta resultados"),
}
GUIDANCE = {
    "Optimizador": ("Empieza aquí", "No necesitas tener un equipo. Elige un presupuesto y una formación, o deja que el programa compare las siete."),
    "Mi equipo": ("Prueba sin riesgo", "Genera un equipo para practicar en segundos o selecciona tu plantilla real. Las compras y ventas son simuladas."),
    "Mercado": ("Encuentra tu próximo fichaje", "Busca por nombre o club. Ordena por puntos o rentabilidad y selecciona hasta cuatro futbolistas para compararlos."),
    "Análisis algorítmico": ("Prueba recomendada", "Empieza con 15 candidatos y el presupuesto automático. Después aumenta la muestra para estudiar la escalabilidad."),
}


def route_guide(page: str, active: int | None = None) -> str:
    steps = FLOWS[page]
    parts = []
    for i, step in enumerate(steps):
        state = " is-current" if i == active else " is-past" if active is not None and i < active else ""
        current = ' aria-current="step"' if i == active else ""
        parts.append(f'<li class="guide-step{state}"{current}><span>{i+1:02d}</span><b>{escape(step)}</b></li>')
    title, description = GUIDANCE[page]
    return ('<section class="route-guide"><ol aria-label="Cómo utilizar esta sección">'
            + "".join(parts) + '</ol><div class="guide-note"><b>' + escape(title)
            + '</b><span>' + escape(description) + '</span></div></section>')


def empty_note(title: str, description: str) -> str:
    return (f'<div class="empty-note"><b>{escape(title)}</b>'
            f'<p>{escape(description)}</p></div>')


def scenario_ticket(formation: str, objective: str, candidates: int, capital: str,
                    locked: int, excluded: int, *, personal: bool) -> str:
    values = (("Formación", formation), ("Objetivo", objective), ("Candidatos", str(candidates)),
              ("Capital" if personal else "Presupuesto", capital))
    cells = "".join(f'<div><small>{escape(k)}</small><b>{escape(v)}</b></div>' for k,v in values)
    return ('<div class="scenario-ticket"><header><b>Tu configuración</b>'
            f'<span>{locked} obligatorios · {excluded} excluidos</span></header>'
            f'<div class="ticket-grid">{cells}</div></div>')


def transfer_overview(plan: TransferPlan, lineup: Lineup, baseline: Lineup | None) -> str:
    if baseline is None:
        headline = "Tu nuevo once"
        description = "La plantilla inicial no tiene un once comparable con estas formaciones."
    else:
        delta = lineup.score - baseline.score
        if delta > 0:
            headline = f"+{format_points(delta)} puntos"
            description = "La propuesta supera la puntuación del mejor once inicial."
        elif delta == 0:
            headline = "Misma puntuación"
            description = "La propuesta iguala la puntuación del mejor once inicial."
        else:
            headline = f"{format_points(delta)} puntos"
            description = "La propuesta puntúa menos que el once inicial de referencia; revisa restricciones y certificado."
    counts = (("Ventas", len(plan.sold)), ("Fichajes", len(plan.bought)),
              ("Conservados", len(plan.retained)), ("Suplentes", len(plan.reserves)))
    items = "".join(f'<div><small>{k}</small><b>{v}</b></div>' for k,v in counts)
    return ('<section class="transfer-overview"><header><div><small>RESUMEN DE LA PROPUESTA</small>'
            f'<h3>{escape(headline)}</h3><p>{escape(description)}</p></div>'
            f'<div class="overview-cash"><small>SALDO FINAL</small><strong>{exact_euros(plan.cash_after)}</strong></div></header>'
            f'<div class="overview-counts">{items}</div></section>')


def active_filters(query: str, positions: Sequence[str], clubs: Sequence[str],
                   statuses: Sequence[str], maximum: int | None) -> str:
    values = []
    if query:
        values.append("Búsqueda: " + query)
    if positions:
        values.append("Posición: " + ", ".join(positions))
    if clubs:
        values.append("Club: " + ", ".join(clubs))
    if statuses:
        values.append("Estado: " + ", ".join(statuses))
    if maximum is not None:
        values.append("Hasta " + exact_euros(maximum))
    if not values:
        values = ["Todo el catálogo · sin filtros"]
    return '<div class="filter-summary" aria-label="Filtros activos">' + "".join(
        f'<span>{escape(v)}</span>' for v in values) + '</div>'


def lab_takeaway(results: Mapping, diagnosis: Mapping) -> str:
    """Describe exclusivamente las mediciones de este experimento."""
    sentences = []
    if diagnosis["conflict"]:
        sentences.append("Se han detectado resultados incompatibles. Revisa los detalles antes de sacar conclusiones.")
    elif diagnosis["infeasible"]:
        sentences.append("El presupuesto y las restricciones no permiten completar el once. Cambia las condiciones para probar un escenario factible.")
    else:
        completed = [(name, elapsed) for name, (r, elapsed) in results.items()
                     if r.status in ("optimal", "feasible") and r.score is not None]
        if completed:
            name, _ = min(completed, key=lambda x: x[1])
            sentences.append(f"{name} fue el más rápido entre los métodos que devolvieron una solución y terminaron.")
        optimum = diagnosis["optimum"]
        greedy = results.get("Greedy")
        if optimum is not None and greedy and greedy[0].score is not None:
            gap = optimum - greedy[0].score
            sentences.append("Greedy alcanzó la puntuación óptima en este caso." if gap == 0 else
                             f"Greedy quedó a {format_points(gap)} puntos del óptimo certificado.")
        if optimum is None:
            sentences.append("No se ha demostrado el máximo; no confundas la mejor solución encontrada con el óptimo.")
    stopped = sum(r.status == "timeout" for r, _ in results.values())
    skipped = sum(r.status == "skipped" for r, _ in results.values())
    if stopped or skipped:
        sentences.append(f"Límites alcanzados: {stopped}. Métodos omitidos: {skipped}.")
    sentences.append("Los tiempos dependen de la muestra y del equipo. Usa escalabilidad para comparar tamaños.")
    return '<section class="lab-takeaway"><h3>Qué nos enseña esta prueba</h3><ul>' + "".join(
        f'<li>{escape(s)}</li>' for s in sentences) + '</ul></section>'
