"""Fantasy Optimizer 2.0: optimizador, plantilla y mercado separados del laboratorio."""
from decimal import Decimal
from hashlib import sha256
from html import escape
from pathlib import Path
import random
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
        alternatives=[winner]+[r for r in all_results if r.players and r.formation!=winner.formation]
        choices={r.formation:r for r in alternatives}
        display=st.selectbox("Mostrar alineación",list(choices),
            format_func=lambda f:f+" · "+points(choices[f].score)+" pts"+(" · mejor" if f==winner.formation else ""),
            key="show_formation_"+winner.formation+"_"+str(winner.score)+"_"+str(winner.cost))
        viewed=choices[display]
        left,right=st.columns([1.5,1],gap="large")
        with left:
            pitch(viewed,objective)
        with right:
            st.metric("Puntuación del once",points(viewed.score))
            st.metric("Valor de mercado",euros(viewed.cost))
            if not owned:
                st.metric("Presupuesto restante",euros(budget-viewed.cost))
            st.metric("Tiempo total",f"{elapsed*1000:.1f} ms")
            if certified:
                st.success(f"Mejor puntuación certificada: {winner.formation} · {points(winner.score)} pts.")
            else:
                st.warning("Mejor once encontrado; no se ha demostrado el óptimo global.")
                uppers=[r.upper for r in all_results if r.status!="infeasible"]
                if uppers and all(u is not None for u in uppers):
                    st.caption(f"Óptimo entre {points(winner.score)} y {points(max(uppers))} puntos.")
            st.download_button("Descargar alineación (CSV)",csv_lineup(viewed,objective),
                               "alineacion-fantasy.csv","text/csv",key="lineup_download")
        st.dataframe([player_row(p,objective) for p in viewed.players],hide_index=True,width="stretch")
    st.subheader("Formaciones evaluadas")
    st.dataframe([{"Formación":r.formation,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
                   "Valor (€)":r.cost,"Cota":None if r.upper is None else r.upper/100,
                   "Tiempo (ms)":round(r.seconds*1000,3)} for r in all_results],hide_index=True,width="stretch")


def player_row(p,objective):
    return {"Jugador":p.name,"Club":p.club,"Pos.":p.position,"Precio (€)":p.price,"Puntos":p.points,
            "Media":None if p.average is None else p.average/100,
            "Estimación":None if p.projection() is None else p.projection()/100,
            "Últimas jornadas":" · ".join(f"J{w}: {v}" for w,v in p.recent) or "N/D",
            "Rival":p.opponent or "N/D","Localía":p.venue or "N/D",
            "Pts/M€":None if score(p,objective) is None else round(score(p,objective)*10_000/p.price,3),
            "Estado (fuente)":p.status}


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
    st.dataframe([player_row(p,objective) for p in candidates],hide_index=True,width="stretch")
    if market and candidates:
        byid={p.id:p for p in candidates}
        chosen=st.multiselect("Comparar fichajes (máximo cuatro)",list(byid),
                              format_func=lambda i:label(byid[i]),max_selections=4)
        if chosen:
            st.dataframe([player_row(byid[i],objective) for i in chosen],hide_index=True,width="stretch")
            values={byid[i].name+" · "+byid[i].club:score(byid[i],objective)/100
                    for i in chosen if score(byid[i],objective) is not None}
            if values:
                st.bar_chart({"Jugador":list(values),"Puntos":list(values.values())},x="Jugador",y="Puntos")


def sample_catalogue(players,formation,objective,size,seed=42):
    """Misma muestra determinista para los cinco métodos; garantiza cuotas si es posible."""
    eligible=[p for p in players if score(p,objective) is not None]
    if size>=len(eligible):
        return tuple(eligible)
    rng=random.Random(seed)
    minimum=[]
    for pos,q in FORMATIONS[formation].items():
        group=[p for p in eligible if p.position==pos]
        group.sort(key=lambda p:(p.price,p.id))
        minimum.extend(group[:q])
    ids={p.id for p in minimum}
    rest=sorted((p for p in eligible if p.id not in ids),key=lambda p:p.id)
    return tuple(minimum+rng.sample(rest,min(len(rest),max(0,size-len(minimum)))))


def analysis_page(players,objective,identity):
    st.subheader("Cinco métodos, una misma instancia")
    st.caption("Los métodos exhaustivos se estudian con muestras pequeñas. La fuerza bruta se omite si supera un millón de combinaciones; no se cuenta como fallo.")
    a,b,c,d=st.columns(4)
    with a:
        formation=st.selectbox("Formación de prueba",tuple(FORMATIONS))
    with b:
        size=st.selectbox("Candidatos",tuple(dict.fromkeys((20,40,100,200,len(players)))))
    with c:
        budget=round(Decimal(str(st.number_input("Presupuesto prueba (M€)",min_value=0.,value=100.,step=5.)))*1_000_000)
    with d:
        limit=st.number_input("Límite por método (s)",min_value=0.1,max_value=5.,value=0.5,step=0.1)
    sample=sample_catalogue(players,formation,objective,size)
    key=(identity,formation,objective,size,budget,limit)
    st.caption(f"{len(sample)} candidatos utilizables; muestra semilla 42, incluye los más baratos necesarios por posición.")
    if st.button("Comparar cinco algoritmos",type="primary"):
        results={}
        with st.spinner("Midiendo los cinco métodos…"):
            for name in METHODS:
                _,_,rows,seconds=optimize(sample,budget,(formation,),objective,method=name,limit=limit)
                results[name]=(rows[0],seconds)
        st.session_state["five_methods"]=(key,results)
    saved=st.session_state.get("five_methods")
    if not saved or saved[0]!=key:
        return
    results=saved[1]
    proven={r.score for r,_ in results.values() if r.status=="optimal"}
    optimum=next(iter(proven)) if len(proven)==1 else None
    if len(proven)>1 or (optimum is not None and any(r.score is not None and r.score>optimum for r,_ in results.values())):
        st.error("Inconsistencia de optimalidad entre métodos.")
        optimum=None
    rows=[{"Método":name,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
           "Cota":None if r.upper is None else r.upper/100,"Coste (€)":r.cost,
           "Tiempo de búsqueda (ms)":round(r.seconds*1000,3) if r.status!="skipped" else None,
           "Estados / nodos":r.nodes,
           "Diferencia en puntos":None if optimum is None or r.score is None else (optimum-r.score)/100}
          for name,(r,_) in results.items()]
    st.dataframe(rows,hide_index=True,width="stretch")
    if optimum is not None:
        st.success(f"Óptimo certificado: {points(optimum)} puntos.")
    measured=[row for row in rows if row["Tiempo de búsqueda (ms)"] is not None]
    if measured:
        st.bar_chart({"Método":[r["Método"] for r in measured],
                      "Tiempo (ms)":[r["Tiempo de búsqueda (ms)"] for r in measured]},x="Método",y="Tiempo (ms)")
    st.caption("Los estados de programación dinámica, los nodos DFS y las combinaciones exhaustivas no son métricas directamente equivalentes. Los tiempos se miden en esta ejecución.")
    stream=StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=("formation","objective","budget_eur","candidates","limit_s",*rows[0].keys()))
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(formation=formation,objective=objective,budget_eur=budget,candidates=len(sample),limit_s=limit,**row))
    st.download_button("Descargar comparación (CSV)",stream.getvalue().encode("utf-8-sig"),"cinco-metodos.csv","text/csv")



def main():
    st.set_page_config(page_title="Fantasy Optimizer",page_icon="⚽",layout="wide")
    st.html(ROOT/"ui"/"styles.css")
    st.html(ROOT/"ui"/"fantasy_v2.css")
    page=st.radio("Navegación",("Optimizador","Mi equipo","Jugadores","Mercado","Análisis algorítmico"),
                  horizontal=True,label_visibility="collapsed")
    if page=="Análisis algorítmico":
        lab=st.radio("Modo de análisis",("Comparar cinco métodos","Laboratorio clásico"),horizontal=True)
        if lab=="Laboratorio clásico":
            laboratory(configure=False)
            return
    source=st.radio("Catálogo",("LaLiga Fantasy","Demostración sintética"),horizontal=True)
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
    if catalog.week is not None:
        st.caption(f"Calendario consultado: jornada {catalog.week}. Los rivales no se incorporan a la predicción sin calibración.")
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
    if page=="Análisis algorítmico":
        analysis_page(players,objective,identity)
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
