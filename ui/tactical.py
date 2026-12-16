"""Pizarra táctica editorial: representación de un once ya calculado."""
from decimal import Decimal
from html import escape
from typing import Collection

from fantasy.optimizer import Lineup, score
from ui.editorial import state_chip

POSITION_ORDER = ("DEL", "MED", "DEF", "POR")
POSITION_NAMES = {
    "DEL": "Delanteros",
    "MED": "Centrocampistas",
    "DEF": "Defensas",
    "POR": "Porteros",
}
STATUS_LABELS = {
    "optimal": "Óptimo certificado",
    "feasible": "Factible",
    "timeout": "Límite alcanzado",
    "infeasible": "Inviable",
    "skipped": "Omitido",
}


def format_millions(price: int) -> str:
    """Evita representar como cero un valor de mercado positivo muy pequeño."""
    value = Decimal(price) / Decimal(1_000_000)
    if 0 < value < Decimal("0.05"):
        return "<0,1 M€"
    return f"{value:.1f}".replace(".", ",") + " M€"


def format_points(value: int | None) -> str:
    return "N/D" if value is None else f"{value / 100:.2f}".replace(".", ",")


def pitch_markup(
    lineup: Lineup,
    objective: str,
    title: str = "Tu mejor once",
    new_ids: Collection[int] = (),
) -> str:
    """Genera una alineación accesible, sin ordenar ni cambiar el resultado matemático."""
    signings = set(new_ids)
    rows = []
    for position in POSITION_ORDER:
        cards = []
        for player in lineup.players:
            if player.position != position:
                continue
            name = escape(player.name)
            club = escape(player.club)
            initials = escape("".join(word[0].upper() for word in player.name.split()[:2]))
            exact_price = f"{player.price:,}".replace(",", ".") + " €"
            amount = escape(format_millions(player.price))
            point_text = format_points(score(player, objective))
            point_label = "Sin puntuación" if point_text == "N/D" else point_text + " pts"
            signing = player.id in signings
            flag = '<span class="tactical-signing">Fichaje</span>' if signing else ""
            tooltip = escape(f"{player.name} · {player.club} · {position} · {exact_price} · {point_label}")
            cards.append(
                f'<li class="tactical-player pos-{position.lower()}' + (' is-signing' if signing else '') +
                f'" data-position="{position}" title="{tooltip}">'
                '<div class="tactical-marker">'
                f'<span class="tactical-disc" aria-hidden="true">{initials}</span>'
                f'<span class="tactical-pos">{position}</span>{flag}</div>'
                f'<div class="tactical-nameplate"><strong>{name}</strong>'
                f'<span class="tactical-club">{club}</span>'
                f'<span class="tactical-values"><span>{amount}</span>'
                f'<b>{escape(point_label)}</b></span></div></li>'
            )
        rows.append(
            f'<ul class="tactical-row" aria-label="{POSITION_NAMES[position]}">'
            + "".join(cards) + "</ul>"
        )
    stripes = '<div class="tactical-stripes" aria-hidden="true">' + "<i></i>" * 10 + "</div>"
    markings = (
        '<div class="tactical-lines" aria-hidden="true">'
        '<i class="tactical-half"></i><i class="tactical-circle"></i>'
        '<i class="tactical-spot center"></i><i class="tactical-spot north"></i>'
        '<i class="tactical-spot south"></i>'
        '<i class="tactical-box north"></i><i class="tactical-box south"></i>'
        '<i class="tactical-six north"></i><i class="tactical-six south"></i>'
        '<i class="tactical-goal north"></i><i class="tactical-goal south"></i></div>'
    )
    legend = "".join(
        f'<span><i class="pos-{p.lower()}"></i>{p}</span>' for p in reversed(POSITION_ORDER)
    )
    if any(player.id in signings for player in lineup.players):
        legend += '<span class="legend-signing">Fichaje · doble contorno</span>'
    return (
        '<section class="pitch-panel tactical-board" aria-label="Alineación">'
        '<header class="tactical-header"><div><small>PIZARRA TÁCTICA</small>'
        f'<h2>{escape(title)}</h2>{state_chip(lineup.status, STATUS_LABELS[lineup.status])}</div>'
        f'<div class="tactical-formation"><small>FORMACIÓN</small><strong>{escape(lineup.formation)}</strong></div></header>'
        f'<div class="tactical-field">{stripes}{markings}'
        f'<div class="tactical-lineup">{"".join(rows)}</div></div>'
        f'<footer class="tactical-legend">{legend}</footer></section>'
    )
