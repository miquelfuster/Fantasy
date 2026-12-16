"""Presentación editorial de la aplicación principal."""
from base64 import b64encode
from datetime import datetime, timezone
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

from fantasy.catalog import Catalogue

UI_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def stylesheet() -> str:
    """Incorpora las fuentes locales sin depender de un servidor de recursos."""
    css = (UI_DIR / "style.css").read_text(encoding="utf-8")
    for path in (UI_DIR / "fonts").glob("*.woff2"):
        data = b64encode(path.read_bytes()).decode("ascii")
        css = css.replace(f"fonts/{path.name}", f"data:font/woff2;base64,{data}")
    return f"<style>{css}</style>"


def masthead() -> None:
    st.html('<div class="masthead"><span class="field-mark" aria-hidden="true"></span>'
            '<span>Fantasy <strong>Optimizer</strong></span></div>')


def catalogue_line(catalog: Catalogue) -> str:
    """Mantiene la fecha declarada cuando la instantánea carece de zona horaria."""
    date_label = catalog.captured_at
    try:
        captured = datetime.fromisoformat(date_label)
        if captured.tzinfo is not None:
            date_label = captured.astimezone(timezone.utc).strftime("%d/%m/%Y · %H:%M UTC")
    except ValueError:
        pass
    return (
        f'<div class="catalogue-line"><b>{escape(catalog.source)}</b>'
        f'<span>{len(catalog.players)} jugadores · {len({p.club for p in catalog.players})} clubes</span>'
        f'<span>Consulta {escape(date_label)}</span></div>'
    )


def page_heading(page: str, description: str, week: int | None) -> None:
    round_text = f'<span class="round-label">Jornada <b>{week:02d}</b></span>' if week else ""
    st.html(f'<header class="page-heading"><div><h1>{escape(page)}</h1>'
            f'<p>{escape(description)}</p></div>{round_text}</header>')
