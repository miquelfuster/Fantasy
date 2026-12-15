"""Métricas certificadas y exportaciones del programa."""
from io import StringIO
import csv

from models import Player, Result


def upper_score(result: Result) -> int | None:
    if result.status == "optimal":
        return result.total_points
    return result.upper_bound


def quality_gap(result: Result) -> float | None:
    """Brecha máxima garantizada, no una estimación del óptimo real."""
    upper = upper_score(result)
    if upper is None or result.total_points is None:
        return None
    return 100 * (upper - result.total_points) / upper if upper else 0.0


def _safe_text(value: str) -> str:
    # Evita que una hoja de cálculo interprete nombres/clubes como fórmulas.
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def squad_csv(players: list[Player]) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("id", "name", "position", "club", "price_units", "points"))
    for p in players:
        writer.writerow((p.id, _safe_text(p.name), p.position, _safe_text(p.club), p.price_units, p.points))
    return output.getvalue().encode("utf-8-sig")


def comparison_csv(results: dict[str, Result | None], context: dict | None = None) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    context = context or {}
    fields = ("method", "status", "total_cost", "total_points", "upper_bound",
              "elapsed_ms", "nodes_explored", "nodes_pruned", "pruned_feasibility", "pruned_bound")
    writer.writerow((*context.keys(), *fields))
    prefix = tuple(_safe_text(v) if isinstance(v, str) else v for v in context.values())
    for label, r in results.items():
        row = (_safe_text(label), r.status, r.total_cost, r.total_points, upper_score(r),
               r.elapsed_seconds * 1000, r.nodes_explored, r.nodes_pruned,
               r.pruned_feasibility, r.pruned_bound) if r else (_safe_text(label), "skipped", *([None]*8))
        writer.writerow((*prefix, *row))
    return output.getvalue().encode("utf-8-sig")


def analyze_comparison(results: dict[str, Result | None]) -> dict:
    """Combina certificados para una misma instancia y detecta inconsistencias."""
    actual = [r for r in results.values() if r is not None]
    lower = max((r.total_points for r in actual if r.total_points is not None), default=None)
    upper = min((upper_score(r) for r in actual if upper_score(r) is not None), default=None)
    proven = {r.total_points for r in actual if r.status == "optimal"}
    infeasible = any(r.status == "infeasible" for r in actual)
    error = None
    if len(proven) > 1 or (lower is not None and upper is not None and lower > upper):
        error = "Resultados incompatibles: una puntuación supera una cota certificada o los óptimos discrepan."
    elif infeasible and lower is not None:
        error = "Resultados incompatibles: un método declara inviabilidad y otro devuelve un equipo."
    optimum = None if error else (lower if lower is not None and lower == upper else None)
    return {"lower": lower, "upper": upper, "optimum": optimum, "error": error,
            "infeasible": infeasible and not error}


def budget_samples(start: int, end: int) -> list[int]:
    """Hasta cinco presupuestos equidistantes en unidades enteras, sin duplicados."""
    if start < 0 or end < start:
        raise ValueError("Intervalo de presupuesto inválido.")
    return sorted({start + ((end-start)*i + 2)//4 for i in range(5)})


def budget_csv(results: dict[int, Result], context: dict) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow((*context.keys(), "budget_units", "status", "total_cost", "total_points",
                     "upper_bound", "elapsed_ms", "nodes_explored", "nodes_pruned"))
    prefix = tuple(_safe_text(v) if isinstance(v, str) else v for v in context.values())
    for budget, r in results.items():
        writer.writerow((*prefix, budget, r.status, r.total_cost, r.total_points,
                         upper_score(r), r.elapsed_seconds*1000, r.nodes_explored, r.nodes_pruned))
    return output.getvalue().encode("utf-8-sig")
