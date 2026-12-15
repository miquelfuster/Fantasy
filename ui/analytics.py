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


def comparison_csv(results: dict[str, Result | None]) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("method", "status", "total_cost", "total_points", "upper_bound",
                     "elapsed_ms", "nodes_explored", "nodes_pruned", "pruned_feasibility", "pruned_bound"))
    for label, r in results.items():
        writer.writerow((_safe_text(label), r.status, r.total_cost, r.total_points, upper_score(r),
                         r.elapsed_seconds * 1000, r.nodes_explored, r.nodes_pruned,
                         r.pruned_feasibility, r.pruned_bound) if r else (_safe_text(label), "skipped", *([None]*8)))
    return output.getvalue().encode("utf-8-sig")
