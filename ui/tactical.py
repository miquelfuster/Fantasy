"""Pizarra táctica editorial: representación de un once ya calculado."""
from decimal import Decimal
from html import escape
from typing import Collection
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from io import BytesIO
from urllib.request import Request, urlopen
from PIL import Image

from fantasy.optimizer import Lineup, score
from fantasy.catalog import status_label, photo_url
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


@lru_cache(maxsize=256)
def portrait_data(url: str | None) -> str | None:
    """Fetch only provider portraits, resize in memory; initials are the offline fallback."""
    url = photo_url(url)
    if not url:
        return None
    try:
        request = Request(url, headers={"User-Agent": "FantasyOptimizer/2.0", "Accept": "image/png,image/webp,image/*"})
        with urlopen(request, timeout=4) as response:
            if not photo_url(response.geturl()):
                return None
            raw = response.read(512_001)
        if len(raw)>512_000:
            return None
        with Image.open(BytesIO(raw)) as original:
            if original.width>1024 or original.height>1024:
                return None
            original.thumbnail((96,96))
            image=original.convert("RGBA")
            buffer=BytesIO()
            image.save(buffer,format="WEBP",quality=80)
        return "data:image/webp;base64,"+b64encode(buffer.getvalue()).decode("ascii")
    except (OSError,ValueError):
        return None


def pitch_markup(
    lineup: Lineup,
    objective: str,
    title: str = "Tu mejor once",
    new_ids: Collection[int] = (),
    retained_ids: Collection[int] = (),
    sold_ids: Collection[int] = (),
    show_status: bool = True,
) -> str:
    """Genera una alineación accesible, sin ordenar ni cambiar el resultado matemático."""
    signings = set(new_ids)
    retained = set(retained_ids)
    sold = set(sold_ids)
    rows = []
    # Only the visible roster is downloaded. No photos or caches are committed.
    with ThreadPoolExecutor(max_workers=12) as executor:
        portraits=dict(zip((p.id for p in lineup.players),
                           executor.map(portrait_data,(p.image for p in lineup.players))))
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
            point_label = "No disponible" if not player.available else "Sin puntuación" if point_text == "N/D" else point_text + " pts"
            signing = player.id in signings
            tag = "Fichaje" if signing else "Venta" if player.id in sold else "Conservado" if player.id in retained else ""
            kind = "is-signing" if signing else "is-sold" if player.id in sold else "is-kept" if player.id in retained else ""
            flag = f'<span class="tactical-change">{tag}</span>' if tag else ""
            unavailable = f'<span class="tactical-unavailable">{escape(status_label(player.status))}</span>' if not player.available else ""
            portrait = portraits[player.id]
            face = f'<img src="{escape(portrait, quote=True)}" alt="" loading="lazy">' if portrait else ""
            tooltip = escape(f"{player.name} · {player.club} · {position} · {exact_price} · {point_label}")
            cards.append(
                f'<li class="tactical-player pos-{position.lower()}' + (' ' + kind if kind else '') +
                f'" data-position="{position}" title="{tooltip}">'
                '<div class="tactical-marker">'
                f'<span class="tactical-disc" aria-hidden="true">{initials}{face}</span>'
                f'<span class="tactical-pos">{position}</span>{flag}</div>'
                f'<div class="tactical-nameplate"><strong>{name}</strong>'
                f'<span class="tactical-club">{club}</span>{unavailable}'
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
    if signings or retained or sold:
        if retained:
            legend += '<span class="legend-change kept">Conservado</span>'
        if signings:
            legend += '<span class="legend-change signing">Fichaje</span>'
        if sold:
            legend += '<span class="legend-change sold">Venta</span>'
    return (
        '<section class="pitch-panel tactical-board" aria-label="Alineación">'
        '<header class="tactical-header"><div><small>PIZARRA TÁCTICA</small>'
        f'<h2>{escape(title)}</h2>{state_chip(lineup.status, STATUS_LABELS[lineup.status]) if show_status else ""}</div>'
        f'<div class="tactical-formation"><small>FORMACIÓN</small><strong>{escape(lineup.formation)}</strong></div></header>'
        f'<div class="tactical-field">{stripes}{markings}'
        f'<div class="tactical-lineup">{"".join(rows)}</div></div>'
        f'<footer class="tactical-legend">{legend}</footer></section>'
    )

def squad_preview(players, objective):
    """Visualise the actual squad's positional rows even without a complete eligible XI."""
    from collections import Counter
    from fantasy.optimizer import FORMATIONS
    counts = Counter(p.position for p in players)
    formation = next((name for name, quotas in FORMATIONS.items() if counts == quotas), "Plantilla")
    return Lineup(formation, "feasible", tuple(players), None, sum(p.price for p in players), None, 0)
