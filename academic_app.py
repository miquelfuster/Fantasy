"""Interfaz de Fantasy Optimizer para configurar, visualizar y comparar onces."""

from decimal import Decimal
from hashlib import sha256
from html import escape
from pathlib import Path

import streamlit as st

from models import FORMATIONS, Player, Problem, Result
from math import comb
from algorithms import brute_force, greedy, backtracking, branch_and_bound
from data_loader import load_players, load_players_bytes
from algorithms.common import minimum_cost_team
from ui.analytics import (squad_csv, comparison_csv, quality_gap, upper_score,
                          analyze_comparison, budget_samples, budget_csv)
from data.generate_players import generate_players

SOLVERS = {
    "Greedy": greedy.solve,
    "Fuerza bruta": brute_force.solve,
    "Backtracking": backtracking.solve,
    "Branch and Bound": branch_and_bound.solve,
}
ALGORITHMS = tuple(SOLVERS)
DATA_DIR = Path(__file__).resolve().parent / "data"
CATALOGS = {
    "Pequeño (20)": DATA_DIR / "demo_small.csv",
    "Mediano (50)": 50,
    "Grande (100)": 100,
    "Avanzado (200)": 200,
    "Completo (500)": DATA_DIR / "players.csv",
    "CSV personalizado": None,
}

@st.cache_data
def read_catalog(path: str, modified_ns: int) -> list[Player]:
    return load_players(path)

@st.cache_data
def generated_catalog(size: int, seed: int) -> list[Player]:
    return generate_players(size, seed)

def solve_method(problem: Problem, method: str, limit: float) -> Result | None:
    if method == "Fuerza bruta" and comb(len(problem.players), sum(problem.quotas.values())) > 1_000_000:
        return None  # Omisión explícita, no timeout.
    return SOLVERS[method](problem, limit)

_STYLE = Path(__file__).with_name("ui") / "styles.css"
_RESULT_LABELS = {
    "feasible": "Factible",
    "optimal": "Óptimo",
    "infeasible": "Inviable",
    "timeout": "Límite de tiempo",
}
_PITCH_ROWS = (
    ("DEL", "Delanteros"),
    ("MED", "Centrocampistas"),
    ("DEF", "Defensas"),
    ("POR", "Portero"),
)


def euros(units: int) -> str:
    millions, tenths = divmod(units, 10)
    return f"{millions:,}".replace(",", ".") + f",{tenths} M€"


def milliseconds(seconds: float) -> str:
    return f"{seconds * 1000:.3f}".replace(".", ",") + " ms"


def pitch_player(player: Player) -> str:
    names = player.name.split(maxsplit=1)
    short_name = f"{names[0][0]}. {names[1]}" if len(names) == 2 else names[0]
    price = euros(player.price_units)
    details = escape(f"{player.name}, {price}, {player.points} puntos")
    return (
        f'<li class="pitch-player" aria-label="{details}">'
        f'<span class="player-dot">{player.id:02}</span>'
        f'<span class="pitch-name">{escape(short_name)}</span>'
        f'<span class="pitch-value"><span>{price}</span>'
        f'<span class="pitch-points">{player.points} pts</span></span></li>'
    )


def render_pitch(
    formation: str, method: str, result: Result | None
) -> None:
    players = result.players if result and result.players else []
    rows = []
    for position, title in _PITCH_ROWS:
        lineup = [player for player in players if player.position == position]
        if lineup:
            cards = "".join(pitch_player(player) for player in lineup)
        else:
            cards = '<li class="pitch-vacancy" aria-hidden="true"></li>' * (
                FORMATIONS[formation][position]
            )
        rows.append(f'<ul class="pitch-row" aria-label="{title}">{cards}</ul>')

    label = escape(method)
    st.html(
        f'<section class="optim-panel pitch-panel" aria-label="Campo táctico">'
        f'<header class="panel-top"><div><h2>Campo táctico</h2>'
        f'<p>{label} · {len(players)} de 11 jugadores</p></div>'
        f'<span class="formation-label">{formation}</span></header>'
        '<div class="pitch"><div class="pitch-markings" aria-hidden="true">'
        '<i class="halfway"></i><i class="center-circle"></i>'
        '<i class="box-area box-top"></i><i class="box-area box-bottom"></i>'
        '<i class="goal-area goal-top"></i><i class="goal-area goal-bottom"></i>'
        '</div><div class="pitch-lineup">' + "".join(rows) + "</div></div></section>"
    )


def render_summary(problem: Problem, result: Result | None) -> None:
    if result and result.total_cost is not None and result.total_points is not None:
        metrics = (
            ("Puntuación", f"{result.total_points} pts"),
            ("Coste total", euros(result.total_cost)),
            ("Presupuesto restante", euros(problem.budget - result.total_cost)),
            ("Tiempo de cálculo", milliseconds(result.elapsed_seconds)),
        )
    else:
        metrics = (
            ("Puntuación", "—"),
            ("Coste total", "—"),
            ("Presupuesto restante", "—"),
            ("Tiempo de cálculo", milliseconds(result.elapsed_seconds) if result else "—"),
        )

    tiles = "".join(
        f'<div class="metric-tile"><dt>{label}</dt><dd>{value}</dd></div>'
        for label, value in metrics
    )
    status = (
        f'<span class="valid-tag status-{result.status}">{_RESULT_LABELS[result.status]}</span>'
        if result
        else ""
    )
    st.html(
        '<section class="optim-panel summary-panel">'
        f'<header class="panel-top"><h2>Resumen del once</h2>{status}</header>'
        f'<dl class="metrics-grid">{tiles}</dl></section>'
    )


def render_squad(players: list[Player]) -> None:
    rows = "".join(
        f'<tr><td><span class="position-label">{player.position}</span></td>'
        f'<th scope="row">{escape(player.name)}'
        f'<small>{escape(player.club)}</small></th>'
        f'<td>{euros(player.price_units)}</td><td>{player.points}</td></tr>'
        for player in players
    )
    st.html(
        '<section class="optim-panel squad-panel"><header class="panel-top">'
        '<h2>Jugadores seleccionados</h2></header>'
        '<div class="table-wrap"><table class="optim-table" aria-label="Once seleccionado">'
        '<thead><tr><th>Pos.</th><th>Jugador</th><th>Precio</th><th>Pts.</th>'
        f'</tr></thead><tbody>{rows}</tbody></table></div></section>'
    )


def render_chart(title: str, values: list[tuple[str, float, str]]) -> None:
    maximum = max(value for _, value, _ in values) or 1
    bars = "".join(
        f'<li><span>{escape(method)}</span><strong>{formatted}</strong>'
        '<div class="bar-track" aria-hidden="true">'
        f'<i style="width:{100 * value / maximum:.1f}%"></i></div></li>'
        for method, value, formatted in values
    )
    st.html(
        f'<section class="optim-panel compare-chart"><h3>{title}</h3>'
        f'<ul>{bars}</ul></section>'
    )


def render_comparison(results: dict[str, Result | None], context: dict | None = None) -> None:
    rows, points, times = [], [], []
    diagnosis = analyze_comparison(results)
    optimum = diagnosis["optimum"]
    if diagnosis["error"]:
        st.error(diagnosis["error"])

    def count(value):
        return "—" if value is None else str(value)

    for method, result in results.items():
        status = _RESULT_LABELS[result.status] if result else "Omitido (demasiadas combinaciones)"
        cost = score = time = gap = nodes = prunes = bound = certificate = "—"
        if result:
            time = milliseconds(result.elapsed_seconds)
            times.append((method, result.elapsed_seconds, time))
            nodes = count(result.nodes_explored)
            prunes = count(result.nodes_pruned)
            bound = count(result.pruned_bound)
            certificate = count(upper_score(result))
            if result.total_cost is not None and result.total_points is not None:
                cost = euros(result.total_cost)
                score = str(result.total_points)
                points.append((method, result.total_points, f"{score} pts"))
                if optimum is not None:
                    gap = f"{100 * (optimum - result.total_points) / optimum:.2f}%" if optimum else "0,00%"
        rows.append(f'<tr><th scope="row">{escape(method)}</th><td>{status}</td>'
                    f'<td>{score}</td><td>{cost}</td><td>{time}</td><td>{nodes}</td>'
                    f'<td>{prunes}</td><td>{bound}</td><td>{certificate}</td><td>{gap}</td></tr>')
    st.html(
        '<div class="optim-panel table-wrap"><table class="optim-table" aria-label="Comparación">'
        '<thead><tr><th>Método</th><th>Estado</th><th>Puntos</th><th>Coste</th>'
        '<th>Tiempo</th><th>Nodos</th><th>Podas</th><th>Por cota</th><th>Cota superior</th><th>Brecha real</th></tr></thead><tbody>'
        + "".join(rows) + "</tbody></table></div>"
    )
    st.caption("Los nodos de fuerza bruta son combinaciones; no son directamente comparables con los nodos DFS. "
               "Los tiempos incluyen ejecuciones interrumpidas; un timeout no demuestra optimalidad.")
    if points or times:
        scores, timing = st.columns(2, gap="medium")
        with scores:
            if points:
                render_chart("Puntuación obtenida", points)
        with timing:
            if times:
                render_chart("Tiempo de cálculo", times)
    if optimum is not None:
        st.success(f"Óptimo demostrado: {optimum} puntos.")
    elif diagnosis["infeasible"]:
        st.warning("Inviabilidad demostrada: no existe un equipo que cumpla las restricciones.")
    elif not diagnosis["error"]:
        lower, upper = diagnosis["lower"], diagnosis["upper"]
        if lower is not None and upper is not None:
            st.info(f"Intervalo certificado del óptimo: {lower}–{upper} puntos.")
        else:
            st.info("No se ha demostrado el óptimo en esta comparación.")
    st.download_button("Descargar comparación (CSV)", comparison_csv(results, context),
                       "comparacion.csv", "text/csv", key="export_comparison")


def main(configure: bool = True) -> None:
    if configure:
        st.set_page_config(page_title="Fantasy Optimizer · Laboratorio", page_icon="⚽", layout="wide")
    st.html(_STYLE)
    st.html(
        '<div class="optim-brand"><div class="brand-name">'
        '<span class="brand-mark" aria-hidden="true"></span>Fantasy Optimizer</div>'
        '<span class="demo-label"><i aria-hidden="true"></i>Optimización real</span></div>'
        '<header class="optim-hero"><h1>Construye tu once<span>.</span></h1>'
        '<p>Cuatro algoritmos · restricciones matemáticas · resultados calculados.</p>'
        '</header>'
    )

    with st.container(key="scenario"):
        catalog_field, budget_field, formation_field, method_field, limit_field = st.columns(
            [1.45, 1, 0.82, 1.15, 1], gap="medium"
        )
        with catalog_field:
            catalog = st.selectbox("Catálogo", tuple(CATALOGS))
        with budget_field:
            euros_millions = st.number_input(
                "Presupuesto (M€)", min_value=0.0, max_value=1_000_000.0, value=100.0, step=0.1, format="%.1f"
            )
        with formation_field:
            formation = st.selectbox("Formación", tuple(FORMATIONS))
        with method_field:
            method = st.selectbox("Algoritmo", ALGORITHMS, index=3)
        with limit_field:
            time_limit = st.number_input("Límite (s)", min_value=0.0, max_value=30.0, value=5.0, step=0.5)

    budget = round(Decimal(str(euros_millions)) * 10)
    source = CATALOGS[catalog]
    try:
        if source is None:
            with st.expander("Importar catálogo personalizado", expanded=True):
                st.caption("CSV UTF-8: id,name,position,club,price_units,points. Precio en décimas de millón; posiciones POR, DEF, MED, DEL. Máximo 2 MB y 2.000 jugadores.")
                upload = st.file_uploader("Selecciona un CSV", type=["csv"], key="custom_catalog")
                if upload is None:
                    st.info("Sube un catálogo para empezar. Los datos no se guardan en el repositorio.")
                    st.stop()
                content = upload.getvalue()
                players = load_players_bytes(content)
                version = sha256(content).hexdigest()
        elif isinstance(source, int):
            version = 42
            players = generated_catalog(source, version)
        else:
            version = source.stat().st_mtime_ns
            players = read_catalog(str(source), version)
        problem = Problem(players, budget, FORMATIONS[formation].copy())
    except (ValueError, OSError) as exc:
        st.error(f"No se pudo cargar el catálogo: {exc}")
        st.stop()
    scenario = (catalog, version, budget, formation, time_limit)
    selection = (*scenario, method)
    cheapest = minimum_cost_team(Problem(players, sum(p.price_units for p in players),
                                        FORMATIONS[formation].copy()))
    if cheapest is None:
        st.warning("No hay suficientes jugadores de alguna posición para esta formación.")
    else:
        minimum = sum(p.price_units for p in cheapest)
        if minimum > budget:
            st.warning(f"Presupuesto insuficiente: hacen falta al menos {euros(minimum)} para esta formación.")
        else:
            st.caption(f"{len(players)} candidatos · Coste mínimo factible: {euros(minimum)} · {euros(budget - minimum)} disponibles sobre ese mínimo.")

    squad_tab, compare_tab, formations_tab, catalog_tab = st.tabs(
        ("Alineación", "Comparar algoritmos", "Explorar formaciones", "Catálogo")
    )
    with squad_tab:
        info, action = st.columns([3, 1], vertical_alignment="center")
        with info:
            st.caption("Elige la configuración y calcula el mejor once según el método.")
        with action:
            if st.button("Optimizar", type="primary", width="stretch"):
                with st.spinner("Calculando alineación…"):
                    st.session_state["lineup"] = (selection, solve_method(problem, method, time_limit))

        saved = st.session_state.get("lineup")
        result = None
        if saved and saved[0] == selection:
            result = saved[1]
            if result is None:
                st.warning("Fuerza bruta omitida: supera un millón de combinaciones. Usa el catálogo pequeño.")
            elif result.status == "infeasible":
                st.warning("No existe un once válido para este presupuesto y formación.")
            elif result.status == "timeout":
                st.warning("Límite de tiempo alcanzado. " + ("Se muestra la mejor solución encontrada, no un óptimo demostrado."
                           if result.players else "No se encontró un equipo antes del límite."))
        else:
            st.info("Pulsa Optimizar para calcular la alineación con esta configuración.")

        pitch, sidebar = st.columns([1.66, 1], gap="medium")
        with pitch:
            render_pitch(formation, method, result)
        with sidebar:
            render_summary(problem, result)
            if result and result.players:
                render_squad(result.players)
                st.download_button("Descargar once (CSV)", squad_csv(result.players),
                                   "alineacion.csv", "text/csv", key="export_squad")
            if result and upper_score(result) is not None and result.players:
                upper = upper_score(result)
                gap = quality_gap(result)
                if result.status == "optimal":
                    st.success("Óptimo certificado: ninguna otra alineación factible supera estos puntos.")
                elif gap is not None:
                    st.caption(f"Cota superior certificada: {upper} pts · brecha máxima: {gap:.2f} %.")
                    st.progress(result.total_points / upper if upper else 1.0,
                                text="Puntuación alcanzada respecto a la cota superior")
            if result and result.nodes_explored is not None:
                with st.expander("Diagnóstico de búsqueda"):
                    st.metric("Nodos o combinaciones evaluados", result.nodes_explored)
                    if result.nodes_pruned is not None:
                        a, b = st.columns(2)
                        a.metric("Podas de factibilidad", result.pruned_feasibility or 0)
                        b.metric("Podas por cota o dominancia", result.pruned_bound or 0)
                        st.caption("Las ramas de inclusión con cuota llena no se generan. Cada poda contabilizada corresponde a un estado visitado.")

    with compare_tab:
        context, compare_action = st.columns([3, 1], vertical_alignment="center")
        with context:
            st.caption(f"Misma instancia · {formation} · {euros(budget)} · {time_limit:g} s por método")
        with compare_action:
            if st.button("Comparar métodos", type="primary", width="stretch"):
                with st.spinner("Ejecutando algoritmos…"):
                    st.session_state["comparison"] = (
                        scenario, {name: solve_method(problem, name, time_limit) for name in ALGORITHMS}
                    )
        comparison = st.session_state.get("comparison")
        if comparison and comparison[0] == scenario:
            render_comparison(comparison[1], {"catalog": catalog, "catalog_version": version,
                "budget_units": budget, "formation": formation, "time_limit_s": time_limit})
        else:
            st.info("Pulsa Comparar métodos para medir los cuatro algoritmos sobre la misma instancia.")

        with st.expander("Analizar el efecto del presupuesto"):
            st.caption("Cinco escenarios como máximo, misma formación y catálogo. Cada punto se calcula con Branch and Bound.")
            start_field, end_field = st.columns(2)
            with start_field:
                lower_budget = st.number_input("Desde (M€)", min_value=0.0, max_value=1_000_000.0,
                    value=0.0, step=0.1, key="budget_analysis_start")
            with end_field:
                upper_budget = st.number_input("Hasta (M€)", min_value=0.0, max_value=1_000_000.0,
                    value=100.0, step=0.1, key="budget_analysis_end")
            start = round(Decimal(str(lower_budget)) * 10)
            end = round(Decimal(str(upper_budget)) * 10)
            sweep_key = (*scenario, start, end)
            if start > end:
                st.warning("El presupuesto inicial no puede superar el final.")
            elif st.button("Analizar presupuestos", type="primary"):
                with st.spinner("Calculando escenarios de presupuesto…"):
                    st.session_state["budget_analysis"] = (sweep_key, {
                        amount: branch_and_bound.solve(Problem(players, amount, FORMATIONS[formation].copy()), time_limit)
                        for amount in budget_samples(start, end)
                    })
            sweep = st.session_state.get("budget_analysis")
            if sweep and sweep[0] == sweep_key:
                results_by_budget = sweep[1]
                st.dataframe([{"Presupuesto (M€)": amount / 10, "Estado": _RESULT_LABELS[r.status],
                    "Puntos": r.total_points, "Cota superior": upper_score(r),
                    "Coste (M€)": r.total_cost / 10 if r.total_cost is not None else None,
                    "Tiempo (ms)": round(r.elapsed_seconds * 1000, 3)}
                    for amount, r in results_by_budget.items()], hide_index=True, width="stretch")
                points = [(euros(amount), r.total_points, f"{r.total_points} pts" +
                          (" (óptimo)" if r.status == "optimal" else " (factible)"))
                          for amount, r in results_by_budget.items() if r.total_points is not None]
                if points:
                    render_chart("Puntuación obtenida por presupuesto", points)
                st.caption("Los presupuestos inviables o sin equipo encontrado no se representan como cero puntos. Las soluciones factibles no certificadas pueden no seguir una evolución monótona, aunque el óptimo sí lo hace.")
                st.download_button("Descargar análisis de presupuesto (CSV)", budget_csv(results_by_budget, {
                    "catalog": catalog, "catalog_version": version, "formation": formation,
                    "time_limit_s": time_limit}), "presupuestos.csv", "text/csv", key="export_budgets")

    with formations_tab:
        st.caption("Compara las tres formaciones con Branch and Bound, el mismo catálogo y presupuesto.")
        formation_key = (catalog, version, budget, time_limit)
        if st.button("Comparar formaciones", type="primary"):
            with st.spinner("Calculando las formaciones…"):
                st.session_state["formations"] = (formation_key, {
                    name: branch_and_bound.solve(Problem(players, budget, quotas.copy()), time_limit)
                    for name, quotas in FORMATIONS.items()
                })
        saved_formations = st.session_state.get("formations")
        if saved_formations and saved_formations[0] == formation_key:
            results = saved_formations[1]
            teams = [(name, r) for name, r in results.items() if r.players is not None]
            st.dataframe([{"Formación": name, "Estado": _RESULT_LABELS[r.status],
                           "Puntos": r.total_points, "Coste (M€)": r.total_cost / 10 if r.total_cost is not None else None,
                           "Cota superior": upper_score(r), "Tiempo (ms)": r.elapsed_seconds * 1000}
                          for name, r in results.items()], hide_index=True, width="stretch")
            if teams:
                winner, winning = max(teams, key=lambda pair: pair[1].total_points)
                certified = all(r.status == "infeasible" or
                                (upper_score(r) is not None and upper_score(r) <= winning.total_points)
                                for r in results.values())
                st.success(f"{'Mejor formación certificada' if certified else 'Mejor formación encontrada'}: {winner} · {winning.total_points} puntos.")
                render_pitch(winner, "Branch and Bound", winning)
            else:
                st.info("No se encontró ninguna alineación válida.")
            st.download_button("Descargar comparación de formaciones (CSV)",
                               comparison_csv(results, {"catalog": catalog, "catalog_version": version,
                                   "budget_units": budget, "time_limit_s": time_limit}), "formaciones.csv", "text/csv", key="export_formations")

    with catalog_tab:
        st.caption(f"{len(players)} jugadores · " +
                   ("datos proporcionados por el usuario" if source is None else "nombres, precios y puntos sintéticos"))
        search, pos_field, club_field = st.columns([1.5, 1, 1])
        with search:
            query = st.text_input("Buscar jugador o club", key="catalog_search").strip().casefold()
        with pos_field:
            positions = st.multiselect("Posiciones", ("POR", "DEF", "MED", "DEL"))
        with club_field:
            clubs = st.multiselect("Clubes", sorted({p.club for p in players}))
        filtered = [p for p in players if (not query or query in (p.name + " " + p.club).casefold())
                    and (not positions or p.position in positions) and (not clubs or p.club in clubs)]
        st.caption(f"{len(filtered)} de {len(players)} jugadores. Los filtros solo afectan a esta tabla.")
        if filtered:
            st.dataframe([{"ID": p.id, "Jugador": p.name, "Posición": p.position, "Club": p.club,
                           "Precio (M€)": p.price_units / 10, "Puntos": p.points,
                           "Puntos/M€": round(10 * p.points / p.price_units, 2)}
                          for p in filtered], hide_index=True, width="stretch")
        else:
            st.info("No hay jugadores que coincidan con los filtros.")
        with st.expander("Cómo interpretar los métodos"):
            st.markdown("**Greedy:** prioriza la relación puntos/precio. Rápido, sin garantía de óptimo.  \n"
                        "**Fuerza bruta:** enumera combinaciones; solo aconsejable en catálogos pequeños.  \n"
                        "**Backtracking:** descarta ramas que no pueden cumplir las restricciones.  \n"
                        "**Branch and Bound:** añade cotas de puntuación y dominancia; si termina, certifica el óptimo.")


if __name__ == "__main__":
    main()
