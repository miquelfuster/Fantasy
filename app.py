"""Fantasy Optimizer 2.0: optimizador, plantilla y mercado separados del laboratorio."""
from decimal import Decimal
from hashlib import sha256
from html import escape
from pathlib import Path
from datetime import datetime, timezone
from io import StringIO
import csv

import streamlit as st

from academic_app import main as laboratory, solve_method
from fantasy.catalog import Catalogue, Footballer, fetch_catalog, load_cache, import_json
from fantasy.optimizer import FORMATIONS, METHODS, optimize, score
from data_loader import load_players

ROOT=Path(__file__).resolve().parent
OBJECTIVES={"Estimación":"Estimación de la próxima jornada", "Media":"Media histórica", "Histórico":"Puntos acumulados"}
STATUS={"optimal":"Óptimo certificado","feasible":"Factible","timeout":"Límite alcanzado","infeasible":"Inviable","skipped":"Omitido"}
POSITIONS=("POR","DEF","MED","DEL")


def euros(value):
    return f"{value:,}".replace(",",".")+" €"


def points(value):
    return "N/D" if value is None else f"{value/100:.2f}".replace(".",",")


def demo_catalog():
    players=load_players(ROOT/"data"/"players.csv")
    return Catalogue(tuple(Footballer(p.id,p.name,p.club,p.position,p.price_units*100_000,
                                      p.points,p.points*100//16,(),"ok") for p in players),
                     "Simulación académica · datos inventados","No aplicable")


def label(p):
    return f"{p.name} · {p.club} · {p.position} · {euros(p.price)}"


def pitch(lineup, objective):
    rows=[]
    for pos in reversed(POSITIONS):
        cards=[]
        for p in lineup.players:
            if p.position!=pos:
                continue
            initials="".join(word[0].upper() for word in p.name.split()[:2])
            club=escape(p.club)
            cards.append(f'<li class="pitch-player"><span class="player-dot v2-shirt">{escape(initials)}</span>'
                         f'<span class="pitch-name">{escape(p.name)}</span><span class="v2-club">{club}</span>'
                         f'<span class="pitch-value"><span>{p.price/1e6:.2f} M€</span>'
                         f'<span class="pitch-points">{points(score(p,objective))} pts</span></span></li>')
        rows.append(f'<ul class="pitch-row" aria-label="{pos}">'+ "".join(cards)+"</ul>")
    st.html('<section class="optim-panel pitch-panel"><header class="panel-top"><div><h2>Tu mejor once</h2>'
            '<p>'+escape(STATUS[lineup.status])+'</p></div><span class="formation-label">'+lineup.formation+'</span></header>'
            '<div class="pitch"><div class="pitch-markings" aria-hidden="true"><i class="halfway"></i>'
            '<i class="center-circle"></i><i class="box-area box-top"></i><i class="box-area box-bottom"></i>'
            '<i class="goal-area goal-top"></i><i class="goal-area goal-bottom"></i></div>'
            '<div class="pitch-lineup">'+"".join(rows)+"</div></div></section>")


def csv_lineup(lineup,objective):
    stream=StringIO(newline="")
    writer=csv.writer(stream)
    writer.writerow(("id","name","club","position","price_eur","objective_points","formation"))
    def safe(s):
        return "'"+s if s.lstrip().startswith(("=","+","-","@")) else s
    for p in lineup.players:
        writer.writerow((p.id,safe(p.name),safe(p.club),p.position,p.price,score(p,objective)/100,lineup.formation))
    return stream.getvalue().encode("utf-8-sig")


def show_lineup(result,objective,budget,owned=False):
    winner,certified,all_results,elapsed=result
    if winner is None:
        st.warning("No se encontró un once válido. Revisa presupuesto, posiciones y jugadores obligatorios.")
    else:
        left,right=st.columns([1.5,1],gap="large")
        with left:
            pitch(winner,objective)
        with right:
            st.metric("Puntuación del once",points(winner.score))
            st.metric("Valor de mercado",euros(winner.cost))
            if not owned:
                st.metric("Presupuesto restante",euros(budget-winner.cost))
            st.metric("Tiempo total",f"{elapsed*1000:.1f} ms")
            if certified:
                st.success("Mejor puntuación certificada entre las formaciones solicitadas.")
            else:
                st.warning("Mejor once encontrado; no se ha demostrado el óptimo global.")
                uppers=[r.upper for r in all_results if r.status!="infeasible"]
                if uppers and all(u is not None for u in uppers):
                    st.caption(f"Óptimo entre {points(winner.score)} y {points(max(uppers))} puntos.")
            st.download_button("Descargar alineación (CSV)",csv_lineup(winner,objective),
                               "alineacion-fantasy.csv","text/csv",key="lineup_download")
    st.subheader("Formaciones evaluadas")
    st.dataframe([{"Formación":r.formation,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
                   "Valor (€)":r.cost,"Cota":None if r.upper is None else r.upper/100,
                   "Tiempo (ms)":round(r.seconds*1000,3)} for r in all_results],hide_index=True,width="stretch")


def catalogue_page(players,objective,market=False):
    a,b,c=st.columns([2,1,1])
    with a:
        query=st.text_input("Buscar por jugador o club",key="market_search" if market else "player_search").casefold().strip()
    with b:
        positions=st.multiselect("Posición",POSITIONS,key="market_pos" if market else "player_pos")
    with c:
        clubs=st.multiselect("Club",sorted({p.club for p in players}),key="market_club" if market else "player_club")
    candidates=[p for p in players if (not query or query in (p.name+" "+p.club).casefold())
                and (not positions or p.position in positions) and (not clubs or p.club in clubs)]
    if market:
        cap=st.number_input("Precio máximo por fichaje (M€)",min_value=0.0,value=100.0,step=0.5)
        candidates=[p for p in candidates if p.price<=round(Decimal(str(cap))*1_000_000)]
    def merit(p):
        s=score(p,objective)
        return (s if s is not None else -float("inf"))/(p.price/1e6) if market else (s if s is not None else -float("inf"))
    candidates.sort(key=merit,reverse=True)
    st.caption(f"{len(candidates)} jugadores. La rentabilidad usa el objetivo elegido, no garantiza el rendimiento futuro.")
    st.dataframe([{"Jugador":p.name,"Club":p.club,"Pos.":p.position,"Precio (€)":p.price,"Puntos":p.points,
                   "Media":None if p.average is None else p.average/100,
                   "Estimación":None if p.projection() is None else p.projection()/100,
                   "Pts/M€":None if score(p,objective) is None else round(score(p,objective)*10_000/p.price,3),
                   "Estado (fuente)":p.status} for p in candidates],hide_index=True,width="stretch")


def main():
    st.set_page_config(page_title="Fantasy Optimizer",page_icon="⚽",layout="wide")
    st.html(ROOT/"ui"/"styles.css")
    st.html(ROOT/"ui"/"fantasy_v2.css")
    with st.sidebar:
        st.header("Fantasy Optimizer")
        page=st.radio("Navegación",("Optimizador","Mi equipo","Jugadores","Mercado","Análisis algorítmico"),
                      label_visibility="collapsed")
        if page=="Análisis algorítmico":
            st.caption("Laboratorio con escenarios sintéticos reproducibles y los cuatro algoritmos originales.")
        else:
            source=st.radio("Catálogo",("LaLiga Fantasy","Demostración sintética"))
    if page=="Análisis algorítmico":
        laboratory(configure=False)
        return
    st.html('<div class="optim-brand"><div class="brand-name"><span class="brand-mark"></span>Fantasy Optimizer</div>'
            '<span class="demo-label">v2 · No oficial</span></div>'
            '<header class="optim-hero"><h1>'+escape(page)+'<span>.</span></h1>'
            '<p>LaLiga Fantasy · Construye el once que mejor encaja con tu presupuesto.</p></header>')
    if source=="LaLiga Fantasy":
        if "real_catalogue" not in st.session_state:
            try:
                st.session_state["real_catalogue"]=load_cache()
            except (OSError,ValueError,RuntimeError,KeyError):
                st.session_state["real_catalogue"]=None
        a,b=st.columns([1,2])
        with a:
            if st.button("Actualizar mercado de LaLiga",type="primary"):
                try:
                    with st.spinner("Consultando el catálogo público de LaLiga Fantasy…"):
                        st.session_state["real_catalogue"]=fetch_catalog()
                except (ValueError,OSError) as exc:
                    st.error(str(exc))
        with b:
            with st.expander("Importar datos autorizados (JSON)"):
                upload=st.file_uploader("JSON del catálogo de jugadores de Fantasy",type=["json"])
                if upload and st.button("Cargar archivo"):
                    try:
                        st.session_state["real_catalogue"]=import_json(upload.getvalue())
                    except (ValueError,RuntimeError,KeyError) as exc:
                        st.error(str(exc))
        catalog=st.session_state["real_catalogue"]
        if catalog is None:
            st.info("Pulsa Actualizar mercado de LaLiga para obtener nombres, clubes, posiciones y precios reales. Si el proveedor no responde, puedes importar un JSON autorizado. No se mostrarán datos inventados como reales.")
            st.stop()
    else:
        catalog=demo_catalog()
        st.warning("Modo demostración: los jugadores, precios y puntos son inventados.")
    players=catalog.players
    identity=sha256(repr(catalog).encode()).hexdigest()
    st.caption(f"{catalog.source} · {len(players)} jugadores · {len({p.club for p in players})} clubes · Fecha: {catalog.captured_at} · {catalog.omitted} registros omitidos.")
    objectives=[o for o in OBJECTIVES if any(score(p,o) is not None for p in players)]
    if not objectives:
        st.error("No hay puntuaciones utilizables en este catálogo.")
        st.stop()
    objective=st.selectbox("Objetivo",objectives,format_func=lambda o:OBJECTIVES[o])
    if objective=="Estimación":
        st.caption("Modelo propio: 60% media de la temporada y 40% media de hasta cinco jornadas disponibles; si no hay forma reciente, usa la media. No es una predicción oficial ni incluye lesiones automáticamente.")
    if page in ("Jugadores","Mercado"):
        catalogue_page(players,objective,page=="Mercado")
        return
    owned=page=="Mi equipo"
    if owned:
        ids=st.multiselect("Selecciona los jugadores de tu plantilla",options=[p.id for p in players],
                           format_func=lambda i:label(next(p for p in players if p.id==i)),key="owned_players_"+identity)
        available=tuple(p for p in players if p.id in ids)
        budget=sum(p.price for p in available)
        st.caption("Los jugadores ya comprados no consumen presupuesto al elegir el once. No se simulan fichajes.")
        formation=st.selectbox("Formación",("Automática",*FORMATIONS),key="owned_formation")
    else:
        col1,col2=st.columns(2)
        with col1:
            amount=st.number_input("Presupuesto (M€)",min_value=0.0,max_value=10000.0,value=100.0,step=1.0,format="%.6f")
            budget=round(Decimal(str(amount))*1_000_000)
        with col2:
            formation=st.selectbox("Formación",("Automática",*FORMATIONS))
        available=players
        with st.expander("Filtros de mercado"):
            clubs=st.multiselect("Equipos considerados",sorted({p.club for p in players}),key="opt_clubs_"+identity)
            healthy=st.checkbox("Solo estado OK según la fuente",value=False)
            available=tuple(p for p in players if (not clubs or p.club in clubs) and (not healthy or p.status.casefold()=="ok"))
    byid={p.id:p for p in available if score(p,objective) is not None}
    with st.expander("Personalizar el once",expanded=False):
        locked=st.multiselect("Jugadores obligatorios",list(byid),format_func=lambda i:label(byid[i]),
                              key="lock_"+page+identity+objective)
        excluded=st.multiselect("Jugadores excluidos",[i for i in byid if i not in locked],
                                format_func=lambda i:label(byid[i]),key="exclude_"+page+identity+objective)
    with st.expander("Opciones avanzadas",expanded=False):
        method=st.selectbox("Motor de optimización",("Branch and Bound","Programación dinámica","Greedy"))
        limit=st.slider("Tiempo máximo de búsqueda (s)",0.5,10.0,3.0,step=0.5)
        st.caption("Branch and Bound es el motor predeterminado. Fuerza bruta y Backtracking se reservan al laboratorio por su coste.")
    st.caption(f"{len(byid)} candidatos con puntuación disponible · {len(available)-len(byid)} sin puntuación para el objetivo.")
    formations=tuple(FORMATIONS) if formation=="Automática" else (formation,)
    scenario=(identity,page,tuple(p.id for p in available),budget,formation,objective,tuple(locked),tuple(excluded),method,limit)
    if st.button("Calcular mejor once",type="primary",width="stretch"):
        try:
            with st.spinner("Optimizando la alineación…"):
                result=optimize(available,budget,formations,objective,locked,excluded,method,limit,owned)
                st.session_state["v2_result"]=(scenario,result)
        except (ValueError,RuntimeError) as exc:
            st.error(str(exc))
    saved=st.session_state.get("v2_result")
    if saved and saved[0]==scenario:
        show_lineup(saved[1],objective,budget,owned)


if __name__=="__main__":
    main()
