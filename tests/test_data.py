"""Pruebas de la carga de CSV y la generación reproducible."""

from pathlib import Path

import pytest

from algorithms.common import minimum_cost_team
from data.generate_players import generate_players, save_players_csv
from data_loader import load_players
from models import FORMATIONS, POSITIONS, Player, Problem, validate_problem


def test_load_players_valid_csv(tmp_path: Path) -> None:
    csv_path = tmp_path / "valid.csv"
    csv_path.write_text(
        "id,name,position,club,price_units,points\n"
        "1,Portero A,POR,Club Azul,80,120\n"
        "2,Defensa A,DEF,Club Rojo,70,0\n",
        encoding="utf-8",
    )

    players = load_players(csv_path)
    assert players == [
        Player(1, "Portero A", "POR", "Club Azul", 80, 120),
        Player(2, "Defensa A", "DEF", "Club Rojo", 70, 0),
    ]


def test_load_players_rejects_wrong_header(tmp_path: Path) -> None:
    csv_path = tmp_path / "bad_header.csv"
    csv_path.write_text(
        "id,nombre,position,club,price_units,points\n"
        "1,Portero A,POR,Club Azul,80,120\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Cabecera"):
        load_players(csv_path)


@pytest.mark.parametrize(
    "bad_row",
    [
        "1,Portero A,POR,Club Azul,80",  # faltan columnas
        "abc,Portero A,POR,Club Azul,80,120",  # id no entero
        "0,Portero A,POR,Club Azul,80,120",  # id no positivo
        "1,   ,POR,Club Azul,80,120",  # nombre vacío
        "1,Portero A,EXT,Club Azul,80,120",  # posición inválida
        "1,Portero A,POR,   ,80,120",  # club vacío
        "1,Portero A,POR,Club Azul,0,120",  # precio no positivo
        "1,Portero A,POR,Club Azul,8.5,120",  # precio decimal
        "1,Portero A,POR,Club Azul,80,-5",  # puntos negativos
    ],
)
def test_load_players_rejects_invalid_rows(tmp_path: Path, bad_row: str) -> None:
    csv_path = tmp_path / "invalid_row.csv"
    csv_path.write_text(
        f"id,name,position,club,price_units,points\n{bad_row}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_players(csv_path)


def test_load_players_rejects_duplicate_ids(tmp_path: Path) -> None:
    csv_path = tmp_path / "dup.csv"
    csv_path.write_text(
        "id,name,position,club,price_units,points\n"
        "1,Portero A,POR,Club Azul,80,120\n"
        "1,Portero B,POR,Club Rojo,75,110\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicado"):
        load_players(csv_path)


def test_generate_players_is_reproducible_with_same_seed() -> None:
    first = generate_players(40, seed=42)
    second = generate_players(40, seed=42)
    other_seed = generate_players(40, seed=43)

    assert first == second
    assert first != other_seed
    assert len(first) == 40


@pytest.mark.parametrize("n", [18, 20, 40, 80, 120, 200])
def test_generate_players_covers_all_formations(n: int) -> None:
    players = generate_players(n, seed=42)
    validate_problem(Problem(players, 1000, FORMATIONS["4-3-3"]))

    counts = {pos: sum(1 for p in players if p.position == pos) for pos in POSITIONS}
    assert counts["POR"] >= 1
    assert counts["DEF"] >= 4
    assert counts["MED"] >= 5
    assert counts["DEL"] >= 3


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    generated = generate_players(25, seed=42)
    out_csv = tmp_path / "roundtrip.csv"
    save_players_csv(generated, out_csv)

    loaded = load_players(out_csv)
    assert loaded == generated


def test_project_csv_files_are_valid_and_feasible() -> None:
    data_dir = Path(__file__).resolve().parents[1] / "data"
    for filename in ("demo_small.csv", "players.csv"):
        csv_file = data_dir / filename
        assert csv_file.is_file()
        players = load_players(csv_file)
        assert len(players) == (20 if filename == "demo_small.csv" else 500)
        for quotas in FORMATIONS.values():
            assert minimum_cost_team(Problem(players, 1000, quotas)) is not None