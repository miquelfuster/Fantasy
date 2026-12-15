"""Punto de entrada aislado para las pruebas de navegador; nunca consulta la API."""
from pathlib import Path
import sys
import streamlit as st

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from data_loader import load_players
from fantasy.catalog import Catalogue, Footballer
from fantasy.optimizer import FORMATIONS
from app import main

if "real_catalogue" not in st.session_state:
    players=tuple(Footballer(p.id,p.name,p.club,p.position,p.price_units*100_000,
                            p.points,p.points*100//16,(),"ok")
                  for p in load_players(ROOT/"data"/"players.csv"))
    st.session_state["real_catalogue"]=Catalogue(players,"Datos de prueba (no reales)","No aplicable")
    st.session_state["squad_ids"]=[p.id for pos,q in FORMATIONS["4-3-3"].items()
                                  for p in [x for x in players if x.position==pos][:q]]
    st.session_state["squad_cash"]=30.
main()
