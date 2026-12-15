"""Interfaz de Fantasy Optimizer para configurar, visualizar y comparar onces."""

from decimal import Decimal
from html import escape
from pathlib import Path

import streamlit as st

from models import FORMATIONS, Player, Problem, Result
from ui.demo import ALGORITHMS, CATALOGS, demo_result

_STYLE = Path(__file__).with_name("ui") / "styles.css"
_DEFAULT_CATALOG = next(iter(CATALOGS))
_DEFAULT_SELECTION = (_DEFAULT_CATALOG, 1000, "4-3-3", "Greedy")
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
    return f"{seconds * 1000:.1f}".replace(".", ",") + " ms"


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
    formation: str, method: str, result: Result | None, preview: bool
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

    label = "Vista de ejemplo" if preview else escape(method)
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
            ("Tiempo simulado", milliseconds(result.elapsed_seconds)),
        )
    else:
        metrics = (
            ("Puntuación", "—"),
            ("Coste total", "—"),
            ("Presupuesto restante", "—"),
            ("Tiempo simulado", "—"),
        )

    tiles = "".join(
        f'<div class="metric-tile"><dt>{label}</dt><dd>{value}</dd></div>'
        for label, value in metrics
    )
    status = (
        f'<span class="valid-tag">{_RESULT_LABELS[result.status]}</span>'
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


def render_comparison(results: dict[str, Result | None]) -> None:
    rows = []
    points = []
    times = []
    for method, result in results.items():
        status = _RESULT_LABELS[result.status] if result else "Ejemplo fuera de presupuesto"
        row = f'<tr><th scope="row">{escape(method)}</th><td>{status}</td>'
        time = milliseconds(result.elapsed_seconds) if result else "—"
        if result and result.total_cost is not None and result.total_points is not None:
            cost = euros(result.total_cost)
            row += f"<td>{result.total_points}</td><td>{cost}</td><td>{time}</td>"
            points.append((method, result.total_points, f"{result.total_points} pts"))
            times.append((method, result.elapsed_seconds, time))
        else:
            row += f"<td>—</td><td>—</td><td>{time}</td>"
        rows.append(row + "</tr>")
    st.html(
        '<div class="optim-panel table-wrap">'
        '<table class="optim-table" aria-label="Comparación de ejemplos"><thead>'
        '<tr><th>Método</th><th>Estado</th><th>Puntos</th><th>Coste</th>'
        '<th>Tiempo simulado</th></tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table></div>"
    )
    if points:
        scores, timing = st.columns(2, gap="medium")
        with scores:
            render_chart("Puntuación de ejemplo", points)
        with timing:
            render_chart("Tiempo simulado", times)


def main() -> None:
    st.set_page_config(page_title="Fantasy Optimizer", page_icon="⚽", layout="wide")
    st.html(_STYLE)
    st.html(
        '<div class="optim-brand"><div class="brand-name">'
        '<span class="brand-mark" aria-hidden="true"></span>Fantasy Optimizer</div>'
        '<span class="demo-label"><i aria-hidden="true"></i>Modo demo</span></div>'
        '<header class="optim-hero"><h1>Construye tu once<span>.</span></h1>'
        '<p>Jugadores ficticios, alineaciones predefinidas y tiempos simulados.</p>'
        '</header>'
    )

    with st.container(key="scenario"):
        catalog_field, budget_field, formation_field, method_field = st.columns(
            [1.45, 1, 0.82, 1.15], gap="medium"
        )
        with catalog_field:
            catalog = st.selectbox("Catálogo", tuple(CATALOGS))
        with budget_field:
            euros_millions = st.number_input(
                "Presupuesto (M€)", min_value=0.0, value=100.0, step=0.1, format="%.1f"
            )
        with formation_field:
            formation = st.selectbox("Formación", tuple(FORMATIONS))
        with method_field:
            method = st.selectbox("Algoritmo", ALGORITHMS)

    budget = round(Decimal(str(euros_millions)) * 10)
    problem = Problem(list(CATALOGS[catalog]), budget, FORMATIONS[formation].copy())
    scenario = (catalog, budget, formation)
    selection = (*scenario, method)

    squad_tab, compare_tab = st.tabs(("Alineación", "Comparar algoritmos"))
    with squad_tab:
        info, action = st.columns([3, 1], vertical_alignment="center")
        with info:
            st.caption("Elige la configuración y carga su alineación de ejemplo.")
        with action:
            if st.button("Optimizar", type="primary", width="stretch"):
                st.session_state["demo_lineup"] = (
                    selection,
                    demo_result(problem, formation, method),
                )

        saved = st.session_state.get("demo_lineup")
        preview = saved is None and selection == _DEFAULT_SELECTION
        result = None
        if preview:
            result = demo_result(problem, formation, method)
        elif saved and saved[0] == selection:
            result = saved[1]
            if result is None:
                st.warning(
                    "El once predefinido supera el presupuesto. "
                    "Ajusta el importe o prueba otra formación o método."
                )
        else:
            st.info("Pulsa Optimizar para ver la alineación con esta configuración.")

        pitch, sidebar = st.columns([1.66, 1], gap="medium")
        with pitch:
            render_pitch(formation, method, result, preview)
        with sidebar:
            render_summary(problem, result)
            if result and result.players:
                render_squad(result.players)

    with compare_tab:
        context, limit_field, compare_action = st.columns(
            [2.4, 1, 1.15], vertical_alignment="bottom"
        )
        with context:
            st.caption(
                f"Misma instancia para los cuatro métodos · {formation} · {euros(budget)}"
            )
        with limit_field:
            time_limit = st.number_input(
                "Límite por método (s)", min_value=0.0, value=5.0, step=0.01,
                format="%.2f", help="En la demo el límite se aplica a tiempos simulados.",
            )
        comparison_key = (*scenario, time_limit)
        with compare_action:
            if st.button("Comparar métodos", type="primary", width="stretch"):
                st.session_state["demo_comparison"] = (
                    comparison_key,
                    {
                        item: demo_result(problem, formation, item, time_limit)
                        for item in ALGORITHMS
                    },
                )
        comparison = st.session_state.get("demo_comparison")
        if comparison and comparison[0] == comparison_key:
            render_comparison(comparison[1])
        else:
            st.info("Pulsa Comparar métodos para ver los cuatro ejemplos de esta instancia.")


if __name__ == "__main__":
    main()
