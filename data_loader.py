"""Carga y validación de catálogos de jugadores en formato CSV."""

import csv
from pathlib import Path

from models import POSITIONS, Player

EXPECTED_HEADER = ["id", "name", "position", "club", "price_units", "points"]


def load_players(path: str | Path) -> list[Player]:
    """Lee un archivo CSV en UTF-8, valida sus filas y devuelve la lista de Player."""
    players: list[Player] = []
    seen_ids: set[int] = set()

    with open(path, mode="r", encoding="utf-8", newline="") as csv_file:
        reader = csv.reader(csv_file, delimiter=",")
        header = next(reader, None)
        if header != EXPECTED_HEADER:
            raise ValueError(
                f"Cabecera CSV inválida. Se esperaba {EXPECTED_HEADER} y se recibió {header}."
            )

        for line_num, row in enumerate(reader, start=2):
            if len(row) != len(EXPECTED_HEADER):
                raise ValueError(
                    f"Fila {line_num}: se esperaban {len(EXPECTED_HEADER)} columnas, "
                    f"se recibieron {len(row)}."
                )

            raw_id, raw_name, raw_position, raw_club, raw_price, raw_points = row

            try:
                player_id = int(raw_id.strip())
                price_units = int(raw_price.strip())
                points = int(raw_points.strip())
            except ValueError as error:
                raise ValueError(
                    f"Fila {line_num}: id, price_units y points deben ser enteros."
                ) from error

            name = raw_name.strip()
            position = raw_position.strip()
            club = raw_club.strip()

            if player_id <= 0:
                raise ValueError(f"Fila {line_num}: el ID debe ser positivo.")
            if player_id in seen_ids:
                raise ValueError(f"Fila {line_num}: ID duplicado ({player_id}).")
            seen_ids.add(player_id)

            if not name:
                raise ValueError(f"Fila {line_num}: el nombre no puede estar vacío.")
            if position not in POSITIONS:
                raise ValueError(f"Fila {line_num}: posición inválida ({position}).")
            if not club:
                raise ValueError(f"Fila {line_num}: el club no puede estar vacío.")
            if price_units <= 0:
                raise ValueError(f"Fila {line_num}: el precio debe ser positivo.")
            if points < 0:
                raise ValueError(f"Fila {line_num}: los puntos no pueden ser negativos.")

            players.append(
                Player(
                    id=player_id,
                    name=name,
                    position=position,
                    club=club,
                    price_units=price_units,
                    points=points,
                )
            )

    return players