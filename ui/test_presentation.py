"""Regresiones independientes de la capa editorial, sin modificar pruebas compartidas."""
from pathlib import Path

import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from streamlit.testing.v1 import AppTest

from fantasy.catalog import Catalogue, Footballer
from fantasy.optimizer import FORMATIONS, Lineup, optimize
from fantasy.transfers import TransferPlan
from ui.charts import history_chart, lab_score_chart, pruning_chart, scaling_chart, score_comparison
from ui.lab_report import didactic_example, lab_verdict, race_markup
from ui.reporting import balance_equation, comparison_summary, market_summary, movement_list, scout_profiles
from ui.tactical import format_millions, pitch_markup

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return tuple(
        Footballer(i + 1, "A <script>" if i == 0 else f"Prueba {i}", "Club & asociados",
                   position, 100_003 * (i + 1), i - 5, (i - 5) * 100,
                   ((1, -2), (3, 0), (4, 4)), "ok")
        for i, position in enumerate(["POR", "DEF", "MED", "DEL"] * 8)
    )


@pytest.mark.parametrize("formation", tuple(FORMATIONS))
def test_tactical_quotas(formation):
    players = fixture()
    lineup, certified, _, _ = optimize(players, None, (formation,), "Media")
    assert certified
    html = pitch_markup(lineup, "Media", "Once & prueba", {lineup.players[0].id})
    assert html.count('class="tactical-player ') == 11
    for pos, count in FORMATIONS[formation].items():
        assert html.count(f'data-position="{pos}"') == count
    assert html.count('class="tactical-signing"') == 1
    assert "Once &amp; prueba" in html
    assert "Club &amp; asociados" in html
    assert "<script>" not in html


def test_currency_and_movement_reports():
    assert format_millions(1) == "<0,1 M€"
    assert format_millions(0) == "0,0 M€"
    assert format_millions(1_234_567) == "1,2 M€"
    p = fixture()[0]
    plan = TransferPlan((), (p,), (), 1, 999, 0, 1000)
    html = balance_equation(plan)
    assert "1.000 €" in html and "999 €" in html
    moves = movement_list((p,), "Vender", "Media", {p.id: 999}, "Sin ventas")
    assert "+999 €" in moves and "&lt;script&gt;" in moves and "-5,00 pts" in moves
    assert "Sin ventas" in movement_list((), "Vender", "Media", {}, "Sin ventas")
    summary = comparison_summary(400, 200, 1_000_000, 900_000, "4-3-3", "5-3-2")
    assert "comparison-delta loss" in summary and "-2,00" in summary


def test_market_missing_and_zero():
    players = fixture()
    assert "FUTBOLISTAS" in market_summary(players, len(players))
    profiles = scout_profiles(players[:2], "Media")
    assert "&lt;script&gt;" in profiles and "<script>" not in profiles
    missing = Footballer(90, "Sin datos", "Club", "POR", 1, None, None, (), "desconocido")
    assert "N/D" in scout_profiles((missing,), "Media")


def test_lab_statuses_and_bounds():
    r = Lineup("4-3-3", "skipped", (), None, None, None, 0)
    html = race_markup("Fuerza bruta", r, 0.3, 0.5, None)
    assert "Omitido" in html and "300" not in html and "Brecha certificada: N/D" in html
    r = Lineup("4-3-3", "timeout", (), -100, 0, 50, 0.5)
    html = race_markup("Branch and Bound", r, .5, .5, None)
    assert "race-timeout" in html and "-1,00" in html and "Límite alcanzado" in html
    diagnosis = {"conflict": False, "infeasible": False, "lower": 100, "upper": 200,
                 "optimum": None, "fastest": None}
    assert "máximo aún no se ha demostrado" in lab_verdict(diagnosis)
    assert "NO ES UNA EJECUCIÓN REAL" in didactic_example()


def test_charts_render_and_preserve_missing_status():
    results = {
        "Fuerza bruta": (Lineup("4-3-3", "skipped", (), None, None, None, 0), 0.1),
        "Greedy": (Lineup("4-3-3", "feasible", (), -100, 0, 100, .1), .1),
        "Branch and Bound": (Lineup("4-3-3", "timeout", (), 0, 0, 100, .2), .2),
    }
    rows = [
        {"Método": "Greedy", "Estado": "Factible", "Candidatos": 15, "Tiempo (ms)": 1.0},
        {"Método": "Branch and Bound", "Estado": "Límite alcanzado", "Candidatos": 20, "Tiempo (ms)": 250.0},
        {"Método": "Fuerza bruta", "Estado": "Omitido", "Candidatos": 100, "Tiempo (ms)": None},
        {"Método": "Backtracking", "Estado": "Inviable", "Candidatos": 15, "Tiempo (ms)": .2},
    ]
    scaling = scaling_chart(rows)
    assert len(scaling.axes[0].lines) == 1
    assert len(scaling.axes[0].collections) == 2
    scores = lab_score_chart(results, None)
    assert len(scores.axes[0].patches) == 2
    assert len(scores.axes[0].lines) == 1  # Cero, no una línea de óptimo inventada.
    history = history_chart([{"Jornada": 1, "Puntos": -2, "Jugador": "A"},
                             {"Jornada": 3, "Puntos": 0, "Jugador": "A"}])
    assert len(history.axes[0].collections[0].get_offsets()) == 2
    for figure in (scaling, scores, history, score_comparison({"A": -1, "B": 0}),
                   pruning_chart([{"Método": "Backtracking", "Decisión": "Podados", "Nodos": 2},
                                  {"Método": "Backtracking", "Decisión": "Otros visitados", "Nodos": 3}])):
        FigureCanvasAgg(figure).draw()


def test_market_comparison_and_lab_scale():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=45)
    app.session_state["real_catalogue"] = Catalogue(fixture(), "Datos de prueba (no reales)", "No aplicable")
    app.run()
    def click(label):
        next(b for b in app.button if b.label == label).click().run(timeout=45)
        assert not app.exception
    click("Mercado")
    next(m for m in app.multiselect if m.label.startswith("Comparar fichajes")).set_value([1, 2]).run(timeout=45)
    assert not app.exception
    assert any(b.label == "Añadir a mi plantilla de simulación" for b in app.button)
    click("Análisis algorítmico")
    click("Comparar cinco algoritmos")
    assert len(app.session_state["five_methods"][1]) == 5
    next(s for s in app.selectbox if s.label == "Método que quieres estudiar").select("Branch and Bound").run()
    assert not app.exception
    click("Medir escalabilidad")
    assert app.session_state["scaling_results"][1]
    assert all("Estado" in row for row in app.session_state["scaling_results"][1])
