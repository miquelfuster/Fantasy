"""Gráficas de informe con Matplotlib; solo datos observados o medidos."""
from collections import defaultdict
from statistics import median
from typing import Mapping, Sequence

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

PAPER = "#F2EFE6"
INK = "#14201A"
MUTED = "#6B7068"
RULE = "#D9D4C5"
GREEN = "#17402B"
ALERT = "#A63D2F"
COLORS = (GREEN, "#3E7CB1", "#E4572E", INK)
METHOD_COLORS = {
    "Fuerza bruta": "#706D64",
    "Greedy": "#A19885",
    "Backtracking": "#565A54",
    "Branch and Bound": GREEN,
    "Programación dinámica": "#8F7D61",
}
METHOD_STYLES = {
    "Fuerza bruta": ("o", ":"),
    "Greedy": ("s", "--"),
    "Backtracking": ("^", "-."),
    "Branch and Bound": ("D", "-"),
    "Programación dinámica": ("P", "--"),
}


def _figure(height: float = 3.2) -> tuple[Figure, object]:
    figure = Figure(figsize=(7.8, height), facecolor=PAPER, layout="constrained")
    ax = figure.subplots()
    ax.set_facecolor(PAPER)
    for name in ("top", "right"):
        ax.spines[name].set_visible(False)
    for name in ("left", "bottom"):
        ax.spines[name].set_color(RULE)
    ax.tick_params(colors=INK, labelsize=9, length=0)
    ax.set_axisbelow(True)
    return figure, ax


def score_comparison(values: Mapping[str, float]) -> Figure:
    """Barras con cero real; también se conservan puntuaciones negativas."""
    fig, ax = _figure(max(2.2, 0.62 * len(values) + 1.0))
    labels, points = list(values), list(values.values())
    ax.barh(labels, points, color=[COLORS[i % len(COLORS)] for i in range(len(points))], height=.54)
    ax.invert_yaxis()
    ax.axvline(0, color=MUTED, linewidth=.8)
    ax.grid(axis="x", color=RULE, linewidth=.7)
    ax.set_xlabel("Puntos del objetivo", color=MUTED, fontsize=9)
    for i, value in enumerate(points):
        ax.annotate(f"{value:.2f}", (value, i), xytext=(5 if value >= 0 else -5, 0),
                    textcoords="offset points", va="center", ha="left" if value >= 0 else "right",
                    color=INK, fontsize=9)
    ax.margins(x=.19)
    return fig


def history_chart(series: Sequence[Mapping]) -> Figure:
    """Dispersión por jornada: no se interpolan datos ausentes."""
    fig, ax = _figure(3.1)
    groups = defaultdict(list)
    for item in series:
        groups[item["Jugador"]].append((item["Jornada"], item["Puntos"]))
    for index, (name, history) in enumerate(groups.items()):
        x, y = zip(*sorted(history))
        ax.scatter(x, y, color=COLORS[index % len(COLORS)], s=29, label=name)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("Jornada", color=MUTED, fontsize=9)
    ax.set_ylabel("Puntos observados", color=MUTED, fontsize=9)
    ax.grid(color=RULE, linewidth=.7)
    ax.axhline(0, color=MUTED, linewidth=.7)
    if groups:
        ax.legend(loc="upper left", bbox_to_anchor=(0, 1.18), ncols=min(2, len(groups)),
                  frameon=False, fontsize=8, labelcolor=INK)
    return fig


def scaling_chart(rows: Sequence[Mapping]) -> Figure:
    """Separa ejecuciones terminadas de límites alcanzados; nunca traza omisiones."""
    fig, ax = _figure(4.0)
    completed = defaultdict(list)
    stopped = defaultdict(list)
    infeasible = defaultdict(list)
    for row in rows:
        duration = row.get("Tiempo (ms)")
        if duration is None:
            continue
        key = (row["Método"], row["Candidatos"])
        if row["Estado"] == "Límite alcanzado":
            stopped[key].append(duration)
        elif row["Estado"] == "Inviable":
            infeasible[key].append(duration)
        elif row["Estado"] != "Omitido":
            completed[key].append(duration)
    handles = []
    for method, color in METHOD_COLORS.items():
        marker, linestyle = METHOD_STYLES[method]
        samples = sorted((n, median(v)) for (m, n), v in completed.items() if m == method)
        if samples:
            x, y = zip(*samples)
            ax.plot(x, y, color=color, marker=marker, linestyle=linestyle, linewidth=1.5, markersize=5)
        limits = sorted((n, median(v)) for (m, n), v in stopped.items() if m == method)
        if limits:
            x, y = zip(*limits)
            ax.scatter(x, y, marker=marker, s=60, facecolors="none", edgecolors=ALERT, linewidths=1.3)
        impossible = sorted((n, median(v)) for (m, n), v in infeasible.items() if m == method)
        if impossible:
            x, y = zip(*impossible)
            ax.scatter(x, y, marker="x", s=45, color=color)
        if samples or limits or impossible:
            handles.append(Line2D([], [], color=color, marker=marker, linestyle=linestyle, label=method))
    if infeasible:
        handles.append(Line2D([], [], marker="x", color=MUTED, linestyle="none", label="Inviable"))
    if stopped:
        handles.append(Line2D([], [], marker="o", markerfacecolor="none", markeredgecolor=ALERT,
                              linestyle="none", label="Límite alcanzado"))
    ax.set_xlabel("Número de candidatos", color=MUTED, fontsize=9)
    ax.set_ylabel("Mediana del tiempo transcurrido (ms)", color=MUTED, fontsize=9)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=RULE, linewidth=.7)
    if handles:
        ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0, 1.23),
                  ncols=2, frameon=False, fontsize=8, labelcolor=INK)
    else:
        ax.text(.5, .5, "Sin mediciones de tiempo disponibles", ha="center", va="center", transform=ax.transAxes, color=MUTED)
    return fig


def lab_score_chart(results: Mapping, optimum: int | None) -> Figure:
    """Compara puntuaciones obtenidas, no resultados extrapolados."""
    fig, ax = _figure(3.2)
    names = list(results)
    for i, name in enumerate(names):
        result, _ = results[name]
        if result.score is None:
            ax.annotate("Omitido" if result.status == "skipped" else "Sin solución", (0, i),
                        xytext=(5, 0), textcoords="offset points", va="center", color=MUTED, fontsize=8)
            continue
        value = result.score / 100
        timeout = result.status == "timeout"
        ax.barh(i, value, height=.54, color=METHOD_COLORS[name], edgecolor=ALERT if timeout else METHOD_COLORS[name],
                hatch="///" if timeout else None)
        ax.annotate(f"{value:.2f}", (value, i), xytext=(5 if value >= 0 else -5, 0),
                    textcoords="offset points", va="center", ha="left" if value >= 0 else "right",
                    fontsize=9, color=INK)
    ax.set_yticks(range(len(names)), labels=names)
    ax.invert_yaxis()
    ax.axvline(0, color=MUTED, linewidth=.7)
    if optimum is not None:
        ax.axvline(optimum / 100, color=GREEN, linewidth=1.1, linestyle="--", label="Óptimo certificado")
        ax.legend(frameon=False, loc="best", fontsize=8)
    ax.set_xlabel("Puntos obtenidos", color=MUTED, fontsize=9)
    ax.grid(axis="x", color=RULE, linewidth=.7)
    ax.margins(x=.19)
    return fig


def pruning_chart(counts: Sequence[Mapping]) -> Figure:
    """Contadores DFS comparables entre Backtracking y Branch and Bound."""
    fig, ax = _figure(2.4)
    grouped = defaultdict(dict)
    for row in counts:
        grouped[row["Método"]][row["Decisión"]] = row["Nodos"]
    names = list(grouped)
    pruned = [grouped[name].get("Podados", 0) for name in names]
    others = [grouped[name].get("Otros visitados", 0) for name in names]
    ax.barh(names, others, color="#A19885", label="Otros visitados", height=.5)
    ax.barh(names, pruned, left=others, color=GREEN, label="Podados", height=.5)
    ax.invert_yaxis()
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("Nodos registrados", color=MUTED, fontsize=9)
    ax.grid(axis="x", color=RULE, linewidth=.7)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.15), ncols=2, fontsize=8)
    return fig
