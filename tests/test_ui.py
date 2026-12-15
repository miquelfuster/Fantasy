"""Pruebas de integración de la interfaz y el núcleo."""
from pathlib import Path

from streamlit.testing.v1 import AppTest
from academic_app import solve_method
from data_loader import load_players
from models import FORMATIONS, Problem, validate_solution

ROOT = Path(__file__).resolve().parents[1]


def test_catalogs_and_solver_integration():
    for name in ("demo_small.csv", "players.csv"):
        problem = Problem(load_players(ROOT / "data" / name), 1000, FORMATIONS["4-3-3"].copy())
        result = solve_method(problem, "Greedy", 5)
        assert result.status == "feasible"
        assert validate_solution(problem, result.players)
    assert solve_method(problem, "Fuerza bruta", 1) is None


def test_streamlit_smoke():
    app = AppTest.from_file(str(ROOT / "academic_app.py"), default_timeout=20).run()
    assert not app.exception
    next(button for button in app.button if button.label == "Optimizar").click().run()
    assert not app.exception
    result = app.session_state["lineup"][1]
    assert result.players is not None and len(result.players) == 11
    next(button for button in app.button if button.label == "Comparar métodos").click().run(timeout=35)
    assert not app.exception
    assert len(app.session_state["comparison"][1]) == 4
