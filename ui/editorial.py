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
        f'<span>{len(catalog.players)} jugadores · {sum(p.available for p in catalog.players)} disponibles · {len({p.club for p in catalog.players})} clubes</span>'
        f'<span>{catalog.out_of_league} fuera de liga descartados · {"Calendario contrastado" if catalog.roster_verified else "Calendario no verificado"}</span>'
        f'<span>Consulta {escape(date_label)}</span></div>'
    )


def page_heading(page: str, description: str, week: int | None) -> None:
    round_text = f'<span class="round-label">Jornada <b>{week:02d}</b></span>' if week else ""
    st.html(f'<header class="page-heading"><div><h1>{escape(page)}</h1>'
            f'<p>{escape(description)}</p></div>{round_text}</header>')


def state_chip(status: str, label: str) -> str:
    """Etiqueta textual; el color nunca sustituye al estado matemático."""
    allowed = {"optimal", "feasible", "infeasible", "timeout", "skipped"}
    kind = status if status in allowed else "unknown"
    return f'<span class="state-chip state-{kind}">{escape(label)}</span>'


def editorial_table(data, **kwargs) -> None:
    """Mantiene la tabla nativa ordenable y los importes numéricos exactos."""
    import pandas as pd

    frame = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    config = {}
    for column in frame.columns:
        if not isinstance(column, str):
            continue
        if column == "Jugador":
            config[column] = st.column_config.TextColumn(column, width="medium")
        if not pd.api.types.is_numeric_dtype(frame[column]):
            continue
        if "(€)" in column:
            config[column] = st.column_config.NumberColumn(column, format="localized")
        elif column in {"Puntos", "Media", "Estimación", "Cota", "Pts/M€", "Diferencia en puntos",
                        "MAE", "RMSE", "Sesgo"}:
            config[column] = st.column_config.NumberColumn(column, format="%.2f")
        elif "Tiempo" in column or column in {"Mediana", "Mínimo", "Máximo"}:
            config[column] = st.column_config.NumberColumn(column, format="%.3f")
        elif column in {"Nodos", "Podas", "Estados / nodos", "Candidatos", "Predicciones", "Ejecuciones"}:
            config[column] = st.column_config.NumberColumn(column, format="localized")
    kwargs.setdefault("hide_index", True)
    kwargs.setdefault("width", "stretch")
    kwargs.setdefault("column_config", config)
    if "Pos." in frame.columns:
        colors = {"POR": "#F2B134", "DEF": "#3E7CB1", "MED": "#E4572E", "DEL": "#14201A"}
        def position_style(value: str) -> str:
            background = colors.get(value)
            if background is None:
                return ""
            ink = "#F2EFE6" if value in ("DEF", "DEL") else "#14201A"
            return f"background-color: {background}; color: {ink}; font-weight: bold"
        st.dataframe(frame.style.map(position_style, subset=["Pos."]), **kwargs)
    else:
        st.dataframe(frame, **kwargs)
