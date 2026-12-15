"""Generación de catálogos sintéticos de jugadores."""

import csv
from pathlib import Path
import random
import sys

# Permite ejecutar el archivo tanto con `python -m data.generate_players`
# como pulsando "Run" directamente sobre `data/generate_players.py` en VS Code.
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from algorithms.common import minimum_cost_team
from models import FORMATIONS, POSITIONS, Player, Problem

# Los 3 clubes principales definidos en el README
CLUBS = ("Club Azul", "Club Rojo", "Club Verde")

# Proporción por posición: 15% POR, 30% DEF, 30% MED, 25% DEL
POSITION_WEIGHTS = (
    ("POR", 0.15),
    ("DEF", 0.30),
    ("MED", 0.30),
    ("DEL", 0.25),
)

MIN_QUOTAS_ALL_FORMATIONS = {
    "POR": 1,
    "DEF": 4,
    "MED": 5,
    "DEL": 3,
}

FIRST_NAMES = (
    "Álvaro", "Carlos", "Javier", "Alejandro", "Pablo", "Diego", "Sergio", "Adrián",
    "Daniel", "David", "Manuel", "Rubén", "Marcos", "Hugo", "Iván", "Raúl",
    "Óscar", "Mario", "Jorge", "Alberto", "Gonzalo", "Iker", "Unai", "Mikel",
    "Aitor", "Gorka", "Asier", "Iñaki", "Jon", "Oier", "Ander", "Beñat",
    "Marc", "Pau", "Pol", "Oriol", "Gerard", "Arnau", "Ferran", "Aleix",
    "Jordi", "Sergi", "Eric", "Joan", "Biel", "Martí", "Guillem", "Carles",
    "Rodrigo", "Lucas", "Mateo", "Nicolás", "Martín", "Gabriel", "Tomás", "Santi",
    "Borja", "Nacho", "Jaime", "Víctor", "Héctor", "César", "Samuel", "Saúl",
    "Luka", "Matej", "Ante", "Ivan", "Stefan", "Filip", "Marko", "Antoine",
    "Théo", "Jules", "Aurélien", "Eduardo", "Matías", "Julián", "Facundo", "Nahuel",
    "Lautaro", "Franco", "Valentín", "João", "Diogo", "Gonçalo", "André", "Pedro",
    "Tiago", "Rúben", "Nuno", "Youssef", "Brahim", "Omar", "Hamza", "Ismael",
)

LAST_NAMES = (
    "García", "Fernández", "González", "Rodríguez", "López", "Martínez", "Sánchez", "Pérez",
    "Gómez", "Martín", "Jiménez", "Ruiz", "Hernández", "Díaz", "Moreno", "Muñoz",
    "Álvarez", "Romero", "Alonso", "Gutiérrez", "Navarro", "Torres", "Domínguez", "Vázquez",
    "Ramos", "Gil", "Ramírez", "Serrano", "Blanco", "Molina", "Morales", "Suárez",
    "Ortega", "Delgado", "Castro", "Ortiz", "Rubio", "Marín", "Sanz", "Núñez",
    "Iglesias", "Medina", "Garrido", "Cortés", "Castillo", "Santos", "Lozano", "Guerrero",
    "Cano", "Prieto", "Méndez", "Cruz", "Calvo", "Gallego", "Vidal", "León",
    "Herrera", "Márquez", "Peña", "Flores", "Cabrera", "Campos", "Vega", "Fuentes",
    "Carrasco", "Diez", "Caballero", "Reyes", "Nieto", "Aguilar", "Pascual", "Santana",
    "Herrero", "Montero", "Hidalgo", "Giménez", "Ibáñez", "Ferrer", "Duran", "Vicente",
    "Benítez", "Mora", "Santiago", "Arias", "Vargas", "Carmona", "Crespo", "Román",
    "Pastor", "Soto", "Sáez", "Velasco", "Moya", "Soler", "Parra", "Esteban",
    "Bravo", "Gallardo", "Rojas", "Pardo", "Merino", "Franco", "Espinosa", "Izquierdo",
    "Arroyo", "Ríos", "Redondo", "Luque", "Casado", "Palacios", "Rey", "Otero",
    "Cordero", "Salas", "Roldán", "Varela", "Barrera", "Villa", "Valverde", "Zubeldia",
)


def _distribute_proportional(total: int) -> dict[str, int]:
    """Reparte `total` plazas de forma determinista según los porcentajes objetivo."""
    if total <= 0:
        return {pos: 0 for pos in POSITIONS}

    raw = {pos: total * weight for pos, weight in POSITION_WEIGHTS}
    counts = {pos: int(raw[pos]) for pos in POSITIONS}
    remainder = total - sum(counts.values())

    order = sorted(
        POSITIONS,
        key=lambda pos: (raw[pos] - counts[pos], -POSITIONS.index(pos)),
        reverse=True,
    )
    for pos in order[:remainder]:
        counts[pos] += 1
    return counts


def _position_counts(n: int) -> dict[str, int]:
    """Calcula las plazas por posición garantizando las 3 formaciones si n >= 18."""
    if n >= 18:
        base = MIN_QUOTAS_ALL_FORMATIONS.copy()
        extra = _distribute_proportional(n - sum(base.values()))
        return {pos: base[pos] + extra[pos] for pos in POSITIONS}
    return _distribute_proportional(n)


def _sample_realistic_stats(rng: random.Random, position: str) -> tuple[int, int]:
    """Genera precio (10 uds = 1 M€) y puntos realistas estilo LaLiga Fantasy."""
    tier = rng.random()

    if position == "POR":
        # Porteros: de 0,5 M€ (5) a 9,5 M€ (95)
        if tier < 0.35:
            price = rng.randint(5, 15)
        elif tier < 0.68:
            price = rng.randint(16, 35)
        elif tier < 0.90:
            price = rng.randint(36, 62)
        else:
            price = rng.randint(63, 95)
    elif position == "DEF":
        # Defensas: de 0,5 M€ (5) a 14,5 M€ (145)
        if tier < 0.30:
            price = rng.randint(5, 20)
        elif tier < 0.64:
            price = rng.randint(21, 45)
        elif tier < 0.87:
            price = rng.randint(46, 82)
        elif tier < 0.96:
            price = rng.randint(83, 115)
        else:
            price = rng.randint(116, 145)
    elif position == "MED":
        # Centrocampistas: de 0,6 M€ (6) a 21,5 M€ (215)
        if tier < 0.28:
            price = rng.randint(6, 22)
        elif tier < 0.60:
            price = rng.randint(23, 52)
        elif tier < 0.84:
            price = rng.randint(53, 95)
        elif tier < 0.95:
            price = rng.randint(96, 155)
        else:
            price = rng.randint(156, 215)
    else:  # DEL
        # Delanteros: de 0,7 M€ (7) a 25,0 M€ (250)
        if tier < 0.28:
            price = rng.randint(7, 25)
        elif tier < 0.58:
            price = rng.randint(26, 60)
        elif tier < 0.82:
            price = rng.randint(61, 110)
        elif tier < 0.94:
            price = rng.randint(111, 175)
        else:
            price = rng.randint(176, 250)

    # Puntuación correlacionada con el precio + perfiles realistas (revelación / baja forma)
    profile = rng.random()
    if price <= 20:
        base_points = int(price * 1.4) + rng.randint(-8, 18)
    elif profile < 0.14:
        # Jugador revelación ("chollo" con gran ratio puntos/precio)
        base_points = int(28 + price * 1.15 + rng.randint(10, 35))
    elif profile < 0.24:
        # Jugador caro en baja forma
        base_points = int(10 + price * 0.62 + rng.randint(-15, 10))
    else:
        # Rendimiento acorde a su valor de mercado
        base_points = int(18 + price * 0.84 + rng.randint(-22, 24))

    points = max(0, min(230, base_points))
    return price, points


def generate_players(n: int, seed: int | None = None) -> list[Player]:
    """Genera `n` jugadores ficticios (reproducible si se indica `seed`)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("El número de jugadores n debe ser un entero no negativo.")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise ValueError("La semilla seed debe ser un entero o None.")
    if n == 0:
        return []

    rng = random.Random(seed)
    counts = _position_counts(n)

    positions: list[str] = []
    for pos in POSITIONS:
        positions.extend([pos] * counts[pos])
    rng.shuffle(positions)

    used_names: set[str] = set()
    players: list[Player] = []

    for player_id in range(1, n + 1):
        position = positions[player_id - 1]
        club = rng.choice(CLUBS)

        for _ in range(100):
            candidate_name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
            if candidate_name not in used_names:
                name = candidate_name
                break
        else:
            name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)} {player_id}"
        used_names.add(name)

        price_units, points = _sample_realistic_stats(rng, position)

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


def save_players_csv(players: list[Player], path: str | Path) -> None:
    """Sobrescribe el archivo CSV en UTF-8 guardando únicamente el último catálogo."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, mode="w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file, delimiter=",", lineterminator="\n")
        writer.writerow(["id", "name", "position", "club", "price_units", "points"])
        for player in players:
            writer.writerow(
                [
                    player.id,
                    player.name,
                    player.position,
                    player.club,
                    player.price_units,
                    player.points,
                ]
            )

if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parent
    players_csv_path = data_dir / "players.csv"

    # Catálogo reproducible. Una semilla distinta permite explorar escenarios nuevos.
    latest_players = generate_players(500, seed=42)

    # Verifica que con 100 M€ (1000 unidades) haya plantilla válida en las 3 formaciones
    for formation, quotas in FORMATIONS.items():
        if minimum_cost_team(Problem(latest_players, 1000, quotas)) is None:
            raise RuntimeError(
                f"El catálogo generado no es factible para {formation} con 100 M€."
            )

    save_players_csv(latest_players, players_csv_path)

    demo_players = generate_players(20, seed=42)
    save_players_csv(demo_players, data_dir / "demo_small.csv")

    print(f"Actualizado {players_csv_path} y demo_small.csv correctamente.")