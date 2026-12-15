"""Pruebas del catálogo personalizado, exportaciones y navegación."""
import csv
from io import StringIO
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from data_loader import load_players_bytes
from models import Player, Result
from ui.analytics import comparison_csv, quality_gap, squad_csv, upper_score

ROOT = Path(__file__).resolve().parents[1]
HEADER = "id,name,position,club,price_units,points\n"


def test_upload_bom_and_csv_escape():
    players = load_players_bytes((HEADER + '1,"García, A",POR,Club,15,20\n').encode("utf-8-sig"))
    assert players == [Player(1, "García, A", "POR", "Club", 15, 20)]
    assert load_players_bytes(squad_csv(players)) == players


@pytest.mark.parametrize("data", [b"\xff", b"", HEADER.encode(),
    (HEADER + "1,\"mal,POR,Club,1,1\n").encode(),
    (HEADER + "1,A,EXT,C,1,1\n").encode(),
    (HEADER + "1,A,POR,C,1,1\n1,B,POR,C,2,2\n").encode()])
def test_bad_upload(data):
    with pytest.raises(ValueError):
        load_players_bytes(data)


def test_exports_and_quality():
    p = Player(1, "=1+1", "POR", "Club", 10, 90)
    result = Result("timeout", [p], 10, 90, 0.1, upper_bound=100)
    assert quality_gap(result) == 10.0
    assert upper_score(result) == 100
    assert quality_gap(Result("optimal", [p], 10, 90, 0)) == 0
    assert quality_gap(Result("feasible", [p], 10, 90, 0)) is None
    rows = list(csv.reader(StringIO(squad_csv([p]).decode("utf-8-sig"))))
    assert rows[1][1] == "'=1+1"
    rows = list(csv.DictReader(StringIO(comparison_csv({"B&B": result, "Bruta": None}).decode("utf-8-sig"))))
    assert rows[0]["upper_bound"] == "100"
    assert rows[1]["status"] == "skipped"


def test_formations_and_stale_results():
    app = AppTest.from_file(str(ROOT / "academic_app.py"), default_timeout=30).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Optimizar").click().run()
    assert not app.exception
    assert app.session_state["lineup"][1].players
    next(s for s in app.selectbox if s.label == "Formación").select("4-4-2").run()
    assert not app.exception
    assert any("Pulsa Optimizar" in str(x.value) for x in app.info)
    next(b for b in app.button if b.label == "Comparar formaciones").click().run(timeout=35)
    assert not app.exception
    assert len(app.session_state["formations"][1]) == 3


def test_local_csv_errors_and_upload_limits(tmp_path):
    from data_loader import load_players
    broken = tmp_path / "broken.csv"
    broken.write_text(HEADER + '1,"unclosed,POR,Club,1,1\\n', encoding="utf-8")
    with pytest.raises(ValueError):
        load_players(broken)
    for row in ("1,A,POR,C,1000000000001,1", "1,A,POR,C,1,1000000000001",
                "1," + "A"*121 + ",POR,C,1,1"):
        with pytest.raises(ValueError):
            load_players_bytes((HEADER + row + "\n").encode())
