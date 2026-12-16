"""Componentes editoriales para el informe deportivo y el mercado."""
from collections import Counter
from html import escape
from typing import Collection, Mapping, Sequence

from fantasy.catalog import Footballer, status_label
from fantasy.optimizer import score
from fantasy.transfers import TransferPlan
from ui.tactical import format_millions, format_points

POSITIONS = ("POR", "DEF", "MED", "DEL")


def exact_euros(value: int) -> str:
    return f"{value:,}".replace(",", ".") + " €"


def section_label(number: str, heading: str, description: str = "") -> str:
    detail = f"<p>{escape(description)}</p>" if description else ""
    return (
        '<div class="report-section">'
        f'<span class="report-index">{escape(number)}</span>'
        f'<div><h2>{escape(heading)}</h2>{detail}</div></div>'
    )


def roster_summary(players: Sequence[Footballer]) -> str:
    """Desglose de las posiciones disponibles, sin inventar una formación."""
    counts = Counter(p.position for p in players)
    rows = "".join(
        f'<span><i class="pos-{pos.lower()}"></i>{pos}<b>{counts[pos]}</b></span>'
        for pos in POSITIONS
    )
    return '<div class="roster-summary" aria-label="Jugadores por posición">' + rows + "</div>"


def balance_equation(plan: TransferPlan) -> str:
    """Expone la identidad de caja exacta; no recalcula la propuesta."""
    values = (
        ("Saldo inicial", plan.cash_before, ""),
        ("Ventas", plan.sales, "+"),
        ("Compras", plan.purchases, "−"),
        ("Saldo final", plan.cash_after, "="),
    )
    parts = []
    for label, amount, operator in values:
        sign = f'<span class="balance-operator">{operator}</span>' if operator else ""
        parts.append(
            f'<div class="balance-part">{sign}<div><small>{label}</small>'
            f'<strong>{exact_euros(amount)}</strong></div></div>'
        )
    return '<div class="balance-equation" aria-label="Conciliación exacta del saldo">' + "".join(parts) + "</div>"


def movement_list(
    players: Sequence[Footballer], action: str, objective: str,
    prices: Mapping[int, int], empty: str,
) -> str:
    """Las listas utilizan los mismos jugadores y precios que el plan validado."""
    kind = "out" if action == "Vender" else "in" if action in ("Comprar","Fichar") else "keep"
    sign = "+" if kind == "out" else "−" if kind == "in" else ""
    items = []
    for p in sorted(players, key=lambda p: (POSITIONS.index(p.position), p.name.casefold(), p.id)):
        price = prices.get(p.id, p.price)
        items.append(
            '<li class="movement-item">'
            f'<span class="position-tag pos-{p.position.lower()}">{p.position}</span>'
            f'<span class="movement-name"><b>{escape(p.name)}</b><small>{escape(p.club)}</small></span>'
            f'<span class="movement-value"><b>{sign}{escape(exact_euros(price))}</b>'
            f'<small>{escape(format_points(score(p, objective)))} pts</small></span></li>'
        )
    content = '<ul class="movement-list">' + "".join(items) + "</ul>" if items else f'<p class="report-empty">{escape(empty)}</p>'
    return (
        f'<section class="movement-report movement-{kind}">'
        f'<header><h3>{escape(action)}</h3><span>{len(players):02d} jugadores</span></header>'
        f"{content}</section>"
    )


def comparison_summary(
    before_score: int, after_score: int, before_cost: int, after_cost: int,
    before_formation: str, after_formation: str,
) -> str:
    delta = after_score - before_score
    direction = "gain" if delta > 0 else "loss" if delta < 0 else "neutral"
    value = f"{delta / 100:+.2f}".replace(".", ",")
    return (
        '<div class="comparison-strip">'
        '<div><small>ONCE ACTUAL</small>'
        f'<b>{format_points(before_score)} pts</b><span>{escape(before_formation)} · {escape(format_millions(before_cost))}</span></div>'
        f'<div class="comparison-delta {direction}"><small>DIFERENCIA DE PUNTOS</small>'
        f'<strong>{value}</strong><span>optimizado − actual</span></div>'
        '<div><small>ONCE OPTIMIZADO</small>'
        f'<b>{format_points(after_score)} pts</b><span>{escape(after_formation)} · {escape(format_millions(after_cost))}</span></div>'
        '</div>'
    )


def market_summary(players: Sequence[Footballer], total: int) -> str:
    """Cobertura de los filtros actuales, sin rankings ni valores ficticios."""
    clubs = len({p.club for p in players})
    observed = sum(bool(p.history or p.recent) for p in players)
    return (
        '<div class="market-summary">'
        f'<div><small>FUTBOLISTAS</small><strong>{len(players)} <span>/ {total}</span></strong></div>'
        f'<div><small>CLUBES</small><strong>{clubs}</strong></div>'
        f'<div><small>CON HISTORIAL POR JORNADA</small><strong>{observed}</strong></div></div>'
        + roster_summary(players)
    )


def scout_profiles(players: Sequence[Footballer], objective: str) -> str:
    """Ficha comparativa; la rentabilidad no sustituye al objetivo en puntos."""
    cards = []
    for p in players:
        value = score(p, objective)
        efficiency = "N/D" if value is None else f"{value * 10_000 / p.price:.2f}".replace(".", ",")
        rival = escape(p.opponent or "N/D")
        status = escape(status_label(p.status))
        cards.append(
            '<article class="scout-profile">'
            f'<span class="position-tag pos-{p.position.lower()}">{p.position}</span>'
            f'<h3>{escape(p.name)}</h3><p>{escape(p.club)}</p>'
            '<dl><div><dt>Valor de mercado</dt>'
            f'<dd title="{exact_euros(p.price)}">{escape(format_millions(p.price))}</dd></div>'
            f'<div><dt>Puntos del objetivo</dt><dd>{format_points(value)}</dd></div>'
            f'<div><dt>Pts/M€</dt><dd>{efficiency}</dd></div></dl>'
            f'<footer><span>Rival: {rival}</span><span>Estado: {status}</span></footer></article>'
        )
    return '<div class="scout-profiles">' + "".join(cards) + "</div>"
