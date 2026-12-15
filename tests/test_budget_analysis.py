"""Pruebas del comparador, certificados y análisis de presupuesto."""
import csv
from io import StringIO
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from models import Result
from ui.analytics import analyze_comparison, budget_samples, budget_csv, comparison_csv

ROOT = Path(__file__).resolve().parents[1]


def result(status, score, upper=None):
    return Result(status, None, None, score, 0.1, upper_bound=upper)


def test_combined_certificate_and_errors():
    assert analyze_comparison({"A":result("timeout",9,12),"B":result("feasible",10)})["upper"] == 12
    assert analyze_comparison({"A":result("timeout",9,10),"B":result("feasible",10)})["optimum"] == 10
    assert analyze_comparison({"A":result("timeout",9,10),"B":result("feasible",11)})["error"]
    assert analyze_comparison({"A":result("infeasible",None),"B":result("feasible",0)})["error"]
    assert analyze_comparison({"A":result("infeasible",None),"B":None})["infeasible"]
    assert analyze_comparison({"A":result("optimal",0)})["optimum"] == 0
    assert analyze_comparison({"A":None})["optimum"] is None


@pytest.mark.parametrize("start,end,expected",[(0,100,[0,25,50,75,100]),(7,7,[7]),(0,2,[0,1,2]),(0,1,[0,1])])
def test_budget_samples(start,end,expected):
    assert budget_samples(start,end) == expected


def test_context_exports():
    r = result("optimal",5)
    rows = list(csv.DictReader(StringIO(comparison_csv({"A":r}, {"budget_units":100,"formation":"4-3-3"}).decode("utf-8-sig"))))
    assert rows[0]["budget_units"] == "100"
    assert rows[0]["upper_bound"] == "5"
    rows = list(csv.DictReader(StringIO(budget_csv({100:r}, {"formation":"4-3-3"}).decode("utf-8-sig"))))
    assert rows[0]["formation"] == "4-3-3" and rows[0]["budget_units"] == "100"


def test_budget_analysis_and_changed_scenario():
    app = AppTest.from_file(str(ROOT/"academic_app.py"), default_timeout=30).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Analizar presupuestos").click().run(timeout=35)
    assert not app.exception
    values = app.session_state["budget_analysis"][1]
    assert len(values) == 5
    assert values[0].status == "infeasible"
    assert values[1000].status == "optimal"
    exact = [r.total_points for r in values.values() if r.status == "optimal"]
    assert exact == sorted(exact)
    next(n for n in app.number_input if n.label == "Desde (M€)").set_value(101.0).run()
    assert not app.exception
    assert any("no puede superar" in str(w.value) for w in app.warning)
