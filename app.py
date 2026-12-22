"""Fantasy Optimizer · planificación de plantillas y laboratorio algorítmico."""
from decimal import Decimal
from hashlib import sha256
from time import time
from html import escape
import random
from io import StringIO
import csv

import streamlit as st

from fantasy.catalog import fetch_catalog, load_cache, status_label
from fantasy.optimizer import FORMATIONS, optimize, score
from fantasy.transfers import transfer_budget, optimize_transfers, build_transfer_plan
from fantasy.squad import encode_squad, decode_squad, read_squad, write_squad
from fantasy.forecast import validate_recent
from fantasy.scenarios import random_squad, balanced_sample, legal_combinations, budget_for_experiment
from fantasy.lab import EXPLAIN, ORDER, compare, summarize

from ui.editorial import catalogue_line, masthead, page_heading, stylesheet, state_chip, editorial_table
from ui.tactical import pitch_markup, squad_preview
from ui.reporting import (section_label, roster_summary, balance_equation, movement_list,
                          comparison_summary, market_summary, scout_profiles)
from ui.charts import score_comparison, history_chart, scaling_chart, lab_score_chart, pruning_chart
from ui.lab_report import lab_verdict, race_markup
from ui.ux import route_guide, empty_note, scenario_ticket, transfer_overview, active_filters, lab_takeaway
OBJECTIVES={"Estimación":"Estimación de la próxima jornada", "Media":"Media histórica", "Histórico":"Puntos acumulados", "Forma reciente":"Forma reciente ponderada"}
STATUS={"optimal":"Óptimo certificado","feasible":"Factible","timeout":"Límite alcanzado","infeasible":"Inviable","skipped":"Omitido"}
POSITIONS=("POR","DEF","MED","DEL")


def euros(value):
    return f"{value:,}".replace(",",".")+" €"


def points(value):
    return "N/D" if value is None else f"{value/100:.2f}".replace(".",",")


def label(p):
    return f"{p.name} · {p.club} · {p.position} · {euros(p.price)}" + (f" · {status_label(p.status)}" if not p.available else "")


def pitch(lineup, objective, title='Tu mejor once', new_ids=(), **kwargs):
    st.html(pitch_markup(lineup, objective, title, new_ids, **kwargs))


def csv_lineup(lineup,objective):
    stream=StringIO(newline="")
    writer=csv.writer(stream)
    writer.writerow(("id","name","club","position","price_eur","objective_points","formation"))
    def safe(s):
        return "'"+s if s.lstrip().startswith(("=","+","-","@")) else s
    for p in lineup.players:
        writer.writerow((p.id,safe(p.name),safe(p.club),p.position,p.price,score(p,objective)/100,lineup.formation))
    return stream.getvalue().encode("utf-8-sig")


def show_lineup(result,objective,budget,transfer=None):
    winner,certified,all_results,elapsed=result
    viewed = None
    if transfer is not None and any(row.retention_fallback for row in all_results):
        st.caption("El cálculo ha recurrido a programación dinámica con cupos de retención para respetar el máximo de ventas.")
    if winner is None:
        st.warning("No se encontró un once válido. Revisa presupuesto, posiciones y jugadores obligatorios.")
        st.html(empty_note("Cómo desbloquear el cálculo", "Prueba con formación automática, amplía el presupuesto o retira alguna restricción. Si todos los métodos indican inviable, no existe una solución con las condiciones actuales."))
    else:
        alternatives=[winner]+[r for r in all_results if r.players and r.formation!=winner.formation]
        choices={r.formation:r for r in alternatives}
        display=st.selectbox("Mostrar alineación",list(choices),
            format_func=lambda f:f+" · "+points(choices[f].score)+" pts"+(" · mejor" if f==winner.formation else ""),
            key="show_formation_"+winner.formation+"_"+str(winner.score)+"_"+str(winner.cost)+"_"+str(tuple(p.id for p in winner.players)))
        viewed=choices[display]
        st.html(section_label("RESULTADO", "Tu alineación", "Los puntos corresponden al objetivo seleccionado, no a una garantía de rendimiento futuro."))
        with st.container(key="lineup_statistics"):
            stats=st.columns(4 if transfer is None and budget is not None else 3)
            stats[0].metric("Puntuación del once",points(viewed.score))
            stats[1].metric("Valor de mercado",euros(viewed.cost))
            if transfer is None and budget is not None:
                stats[2].metric("Presupuesto restante",euros(budget-viewed.cost))
            stats[-1].metric("Tiempo total",f"{elapsed*1000:.1f} ms")
        if transfer is None:
            left,right=st.columns([1.65,1],gap="large")
            with left:
                pitch(viewed,objective)
        else:
            right=st.container(key="transfer_verdict")
        with right:
            st.html('<div class="result-verdict"><small>ESTADO DE LA ALINEACIÓN</small>'+state_chip(viewed.status,STATUS[viewed.status])+'</div>')
            if certified:
                st.success(f"Mejor puntuación certificada: {winner.formation} · {points(winner.score)} pts.")
            else:
                st.warning("Mejor once encontrado; no se ha demostrado el óptimo global.")
                uppers=[r.upper for r in all_results if r.status!="infeasible"]
                if uppers and all(u is not None for u in uppers):
                    st.caption(f"Óptimo entre {points(winner.score)} y {points(max(uppers))} puntos.")
            st.download_button("Descargar alineación (CSV)",csv_lineup(viewed,objective),
                               "alineacion-fantasy.csv","text/csv",key="lineup_download")
        if transfer is not None:
            current,cash,baseline,settings=transfer
            show_transfer_plan(current,viewed,cash,baseline,objective,settings)
        if transfer is None:
            st.markdown("#### Detalle del once")
            editorial_table([player_row(p,objective) for p in sorted(viewed.players,key=lambda p:(POSITIONS.index(p.position),p.name.casefold(),p.id))],hide_index=True,width="stretch")
    st.markdown("#### Resultados por formación")
    editorial_table([{"Formación":r.formation,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
                   "Valor (€)":r.cost,"Cota":None if r.upper is None else r.upper/100,
                   "Tiempo (ms)":round(r.seconds*1000,3)} for r in all_results],hide_index=True,width="stretch")
    return viewed


def show_transfer_plan(current,lineup,cash,baseline,objective,settings):
    plan=build_transfer_plan(current,lineup.players,cash,**settings)
    st.subheader("Antes y después")
    st.html(transfer_overview(plan,lineup,baseline))
    kept_ids={p.id for p in plan.retained}
    sold_ids={p.id for p in plan.sold}
    bought_ids={p.id for p in plan.bought}
    # If there is no eligible XI, show the selected actual squad instead of hiding it.
    before_lineup=baseline or squad_preview(current,objective)
    before_title="Once actual" if baseline else "Plantilla actual"
    with st.container(key="pitch_comparison"):
        st.html('<div class="pitch-comparison">'+
                pitch_markup(before_lineup,objective,before_title,retained_ids=kept_ids,sold_ids=sold_ids,show_status=False)+
                pitch_markup(lineup,objective,"Once optimizado",new_ids=bought_ids,retained_ids=kept_ids,show_status=False)+
                '</div>')
    if baseline:
        st.html(comparison_summary(baseline.score,lineup.score,baseline.cost,lineup.cost,
                                  baseline.formation,lineup.formation))
    else:
        st.caption("La plantilla inicial no tiene un once completo de jugadores disponibles; no se calcula una mejora de puntos.")
    if baseline and len(current)>11:
        st.caption("El campo de partida muestra el mejor once disponible de la plantilla; las operaciones inferiores incluyen también a los suplentes.")
    st.subheader("Mercado y saldo")
    with st.container(key="transfer_statistics"):
        a,b,c,d=st.columns(4)
        a.metric("Saldo inicial",euros(cash))
        b.metric("Ingresos por ventas",euros(plan.sales))
        c.metric("Coste de fichajes",euros(plan.purchases))
        d.metric("Saldo final",euros(plan.cash_after))
    left,middle,right=st.columns(3,gap="medium")
    with left:
        st.html(movement_list(plan.sold,"Vender",objective,settings["sale_prices"],"No necesitas vender jugadores."))
    with middle:
        st.html(movement_list(plan.retained,"Conservar",objective,{},"No permanece ningún titular."))
        if plan.reserves:
            st.html(movement_list(plan.reserves,"Suplentes protegidos",objective,{},""))
    with right:
        st.html(movement_list(plan.bought,"Fichar",objective,settings["buy_prices"],"No necesitas fichar jugadores."))
    st.html(balance_equation(plan))
    st.caption("Operaciones simuladas a los precios indicados; realiza las ventas antes de las compras.")
    stream=StringIO(newline="")
    writer=csv.writer(stream)
    writer.writerow(("accion","id","jugador","club","posicion","valor_eur","saldo_inicial_eur","saldo_final_eur"))
    def safe(value):
        return "'"+value if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")) else value
    for action,items in (("VENDER",plan.sold),("COMPRAR",plan.bought),("CONSERVAR",plan.retained),("SUPLENTE",plan.reserves)):
        for p in items:
            price=(settings["sale_prices"].get(p.id,p.price) if action=="VENDER" else settings["buy_prices"].get(p.id,p.price) if action=="COMPRAR" else p.price)
            writer.writerow((action,p.id,safe(p.name),safe(p.club),p.position,price,cash,plan.cash_after))
    st.download_button("Descargar plan de fichajes (CSV)",stream.getvalue().encode("utf-8-sig"),
                       "plan-fichajes.csv","text/csv",key="transfer_download")


def player_row(p,objective):
    return {"Jugador":p.name,"Club":p.club,"Pos.":p.position,"Precio (€)":p.price,"Puntos":p.points,
            "Media":None if p.average is None else p.average/100,
            "Estimación":None if p.projection() is None else p.projection()/100,
            "Últimas jornadas":" · ".join(f"J{w}: {v}" for w,v in p.recent) or "N/D",
            "Rival":p.opponent or "N/D","Localía":p.venue or "N/D",
            "Pts/M€":None if score(p,objective) is None else round(score(p,objective)*10_000/p.price,3),
            "Estado (fuente)":status_label(p.status)}


def catalogue_page(players,objective,market=True,search_slot=None,route_slot=None):
    import unicodedata
    def normalize(s):
        return "".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))
    search_box = search_slot if search_slot is not None else st.container()
    with search_box:
        raw_query=st.text_input("Buscar por jugador o club",key="market_search",
                                      placeholder="Nombre o equipo").strip()
        query=normalize(raw_query)
    with st.container(key="market_filters"):
        a,b,c=st.columns([1,1.3,1])
        with a:
            positions=st.multiselect("Posición",POSITIONS,key="market_pos",placeholder="Todas")
        with b:
            clubs=st.multiselect("Club",sorted({p.club for p in players}),key="market_club",placeholder="Todos")
        with c:
            statuses=st.multiselect("Disponibilidad",sorted({p.status for p in players}),key="market_status",format_func=status_label,
                                    placeholder="Todos los estados")
    candidates=[p for p in players if (not statuses or p.status in statuses) and (not query or query in normalize(p.name+" "+p.club))
                and (not positions or p.position in positions) and (not clubs or p.club in clubs)]
    left,right,reset=st.columns([1.3,1,1],vertical_alignment="center")
    maximum=None
    def reset_market():
        for key in ("market_search","market_pos","market_club","market_status","market_cap","market_order","market_maximum"):
            st.session_state.pop(key,None)
    with reset:
        st.button("Limpiar filtros",on_click=reset_market,width="stretch")
    with left:
        order=st.selectbox("Ordenar por",("Puntuación del objetivo","Rentabilidad (pts/M€)","Precio ascendente","Precio descendente"),key="market_order")
    with right:
        cap=st.checkbox("Limitar precio de fichaje",key="market_cap")
        if cap:
            maximum=round(Decimal(str(st.number_input("Precio máximo (M€)",min_value=0.,value=100.,step=.5,key="market_maximum")))*1_000_000)
            candidates=[p for p in candidates if p.price<=maximum]
    def merit(p):
        s=score(p,objective)
        if order=="Precio ascendente": return -p.price
        if order=="Precio descendente": return p.price
        if s is None: return -float("inf")
        return s/(p.price/1e6) if order=="Rentabilidad (pts/M€)" else s
    if order in ("Puntuación del objetivo","Rentabilidad (pts/M€)"):
        candidates.sort(key=lambda p:(p.available,merit(p)),reverse=True)
    else:
        candidates.sort(key=merit,reverse=True)
    st.html(active_filters(raw_query,positions,clubs,[status_label(x) for x in statuses],maximum))
    st.html(market_summary(candidates,len(players)))
    st.caption(f"{len(candidates)} jugadores · {sum(p.available for p in candidates)} disponibles. Las bajas siguen visibles para el scouting, pero no entran en nuevas alineaciones.")
    if not candidates:
        st.info("No hay jugadores que coincidan con estos filtros.")
        st.caption("Pulsa Limpiar filtros para volver al catálogo completo.")
        return
    st.html(section_label("01", "Base de scouting", "Todos los resultados filtrados. Las columnas pueden ordenarse; los precios se mantienen en euros exactos."))
    editorial_table([player_row(p,objective) for p in candidates],hide_index=True,width="stretch",
                    column_order=["Jugador","Pos.","Club","Precio (€)","Puntos","Media","Estimación","Pts/M€","Estado (fuente)","Rival","Localía","Últimas jornadas"])
    st.html(section_label("02", "Comparativa de fichajes", "Estudia hasta cuatro candidatos y llévalos a una simulación sin cambiar tu plantilla personal."))
    byid={p.id:p for p in candidates}
    chosen=st.multiselect("Comparar fichajes (máximo cuatro)",list(byid),
                          format_func=lambda i:label(byid[i]),max_selections=4,placeholder="Selecciona futbolistas")
    if route_slot is not None:
        route_slot.html(route_guide("Mercado",2 if chosen else 1))
    if chosen:
        st.html(scout_profiles([byid[i] for i in chosen],objective))
        editorial_table([player_row(byid[i],objective) for i in chosen],hide_index=True,width="stretch")
        if st.button("Añadir a mi plantilla de simulación"):
            personal = st.session_state.get("squad_ids", [])
            missing = list(st.session_state.get("squad_missing", []))
            combined = list(dict.fromkeys([*personal, *chosen]))
            activate_practice(combined, st.session_state.get("squad_cash", 0.),
                              st.session_state.get("practice_seed", "Mercado"))
            st.session_state["squad_missing"] = missing
            st.success("Jugadores añadidos. Abre Mi equipo para trabajar con la simulación.")
        if "practice_seed" in st.session_state and st.button("Abrir plantilla de simulación",width="stretch"):
            st.session_state["active_page"]="Mi equipo"
            st.rerun()
        values={byid[i].name+" · "+str(i):score(byid[i],objective)/100
                for i in chosen if score(byid[i],objective) is not None}
        series = [{"Jornada": w, "Puntos": v, "Jugador": byid[i].name + " · " + str(i)}
                  for i in chosen for w, v in (byid[i].history or byid[i].recent)]
        if series:
            st.caption("Puntos observados por jornada · las jornadas sin dato no se interpolan")
            st.pyplot(history_chart(series),width="stretch")
        if values:
            st.pyplot(score_comparison(values),width="stretch")
    else:
        st.html(empty_note("Selecciona tus candidatos", "Añade entre uno y cuatro jugadores en el selector para ver sus fichas, comparar puntos y consultar el historial."))

def sample_catalogue(players,formation,objective,size,seed=42):
    return balanced_sample(players,formation,objective,size,seed)


def analysis_page(players,objective,identity,route_slot=None):
    st.subheader("Comparación de algoritmos")
    st.caption("Mismos jugadores disponibles, formación, presupuesto y objetivo para los cinco métodos.")
    if len(players)<11:
        st.warning("No hay suficientes jugadores disponibles para el análisis.")
        return
    a,b,c,d=st.columns([1,1,1,1.3])
    with a:
        formation=st.selectbox("Formación de prueba",tuple(FORMATIONS))
    with b:
        size=st.selectbox("Candidatos",tuple(sorted({min(len(players),n) for n in (15,20,40,100,200,len(players))})))
    with c:
        limit=st.number_input("Límite por método (s)",min_value=0.1,max_value=5.,value=1.,step=0.1)
    sample=sample_catalogue(players,formation,objective,size)
    suggested=budget_for_experiment(sample,formation,objective)
    if suggested is None:
        st.warning("No hay suficientes candidatos por posición para esta formación.")
        return
    with d:
        budget_m=st.number_input("Presupuesto (M€)",min_value=0.,value=suggested/1_000_000,step=5.,
                                 format="%.6f",key=f"lab_budget_{identity}_{formation}_{size}_{objective}")
    budget=round(Decimal(str(budget_m))*1_000_000)
    x,y,z=st.columns([1,1.4,1.5],vertical_alignment="center")
    x.metric("Candidatos reales",len(sample))
    y.metric("Combinaciones por posición",f"{legal_combinations(sample,formation):,}".replace(",","."))
    key=(identity,formation,objective,size,budget,limit)
    with z:
        if st.button("Comparar cinco algoritmos",type="primary",width="stretch"):
            with st.spinner("Midiendo los cinco métodos…"):
                st.session_state["five_methods"]=(key,compare(sample,budget,formation,objective,limit))
    saved=st.session_state.get("five_methods")
    if route_slot is not None:
        route_slot.html(route_guide("Análisis algorítmico",2 if saved and saved[0]==key else 0))
    if not saved or saved[0]!=key:
        st.html('<div class="method-strip">'+"".join(
            '<div><b>'+escape(name)+'</b><span>'+escape(EXPLAIN[name][1])+'</span></div>' for name in ORDER)+'</div>')
        if saved:
            st.caption("Configuración modificada: vuelve a comparar para obtener los resultados actualizados.")
        return
    results=saved[1]
    diagnosis=summarize(results)
    optimum=diagnosis["optimum"]
    if diagnosis["conflict"]:
        st.error("Resultados incompatibles entre métodos. No se publica un óptimo.")
    st.html(lab_verdict(diagnosis))
    max_time=max((elapsed for r,elapsed in results.values() if r.status!="skipped"),default=1.) or 1.
    st.html('<div class="race-grid">'+''.join(race_markup(name,r,elapsed,max_time,optimum)
             for name,(r,elapsed) in results.items())+'</div>')
    left,right=st.columns(2,gap="medium")
    with left:
        st.markdown("#### Puntuaciones obtenidas")
        st.pyplot(lab_score_chart(results,optimum),width="stretch")
        st.caption("Línea discontinua: óptimo certificado. Trama: búsqueda interrumpida.")
    with right:
        st.markdown("#### Exploración y podas")
        counts = [{"Método": name, "Nodos": count, "Decisión": decision}
                  for name in ("Backtracking", "Branch and Bound")
                  for r, _ in [results[name]]
                  if r.nodes is not None and r.pruned is not None
                  for decision, count in (("Podados", r.pruned), ("Otros visitados", r.nodes-r.pruned))]
        if counts:
            st.pyplot(pruning_chart(counts),width="stretch")
            st.caption("Nodos registrados en esta ejecución.")
        else:
            st.caption("No hay contadores de exploración en esta ejecución.")
    st.html(lab_takeaway(results,diagnosis))
    rows=[]
    for name,(r,elapsed) in results.items():
        rows.append({"Método":name,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
                     "Cota":None if r.upper is None else r.upper/100,"Coste (€)":r.cost,
                     "Tiempo total (ms)":round(elapsed*1000,3) if r.status!="skipped" else None,
                     "Nodos":r.nodes,"Podas":r.pruned,
                     "Diferencia en puntos":None if optimum is None or r.score is None else (optimum-r.score)/100})
    editorial_table(rows)
    stream=StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=("formation","objective","budget_eur","candidates","limit_s",*rows[0].keys()))
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(formation=formation,objective=objective,budget_eur=budget,candidates=len(sample),limit_s=limit,**row))
    st.download_button("Descargar comparación (CSV)",stream.getvalue().encode("utf-8-sig"),"cinco-metodos.csv","text/csv")


def scaling_page(players,objective,identity):
    st.subheader("Escalabilidad")
    st.caption("Compara los tiempos al aumentar candidatos. Límite: 0,25 s por método y escenario.")
    if len(players)<11:
        st.info("Se necesitan al menos once candidatos.")
        return
    a,b,c,d=st.columns([1,1,1.1,1.3],vertical_alignment="bottom")
    with a:
        formation=st.selectbox("Formación",tuple(FORMATIONS),key="scaling_formation")
    with b:
        budget=round(Decimal(str(st.number_input("Presupuesto (M€)",min_value=0.,value=100.,step=5.,key="scaling_budget")))*1_000_000)
    with c:
        repeated=st.checkbox("9 repeticiones por tamaño",help="Tres semillas y tres repeticiones por semilla. Sin marcar se realiza una ejecución.")
    key=(identity,objective,formation,budget,repeated)
    with d:
        run=st.button("Medir escalabilidad",width="stretch",type="primary")
    if run:
        rows=[]
        with st.spinner("Midiendo los algoritmos…"):
            for size in sorted({min(n,len(players)) for n in (15,20,40,100,200,len(players))}):
                for seed in ((42, 43, 44) if repeated else (42,)):
                    sample=sample_catalogue(players,formation,objective,size,seed)
                    for repetition in range(1,4 if repeated else 2):
                        for name,(r,elapsed) in compare(sample,budget,formation,objective,.25).items():
                            rows.append({"Candidatos":len(sample),"Método":name,"Estado":STATUS[r.status],
                                         "Semilla":seed,"Repetición":repetition,
                                         "Tiempo (ms)":elapsed*1000 if r.status!="skipped" else None,
                                         "Puntos":None if r.score is None else r.score/100,
                                         "Cota":None if r.upper is None else r.upper/100,"Nodos":r.nodes,"Podas":r.pruned})
        st.session_state["scaling_results"]=(key,rows)
    saved=st.session_state.get("scaling_results")
    if saved and saved[0]==key:
        import pandas as pd
        df=pd.DataFrame(saved[1])
        summary=df.groupby(["Candidatos","Método","Estado"])["Tiempo (ms)"].agg(
            Mediana="median",Mínimo="min",Máximo="max",Ejecuciones="size").reset_index()
        chart,table=st.columns([1.25,1],gap="medium")
        with chart:
            st.pyplot(scaling_chart(saved[1]),width="stretch")
            st.caption("Círculo rojo: límite alcanzado. Cruz: inviable. Los omitidos no se dibujan.")
        with table:
            editorial_table(summary,height=350)
            st.download_button("Descargar todas las ejecuciones (CSV)",df.to_csv(index=False).encode("utf-8-sig"),
                               "escalabilidad.csv","text/csv")
    elif saved:
        st.caption("Configuración modificada: vuelve a medir para actualizar la gráfica.")



PAGES=("Mi equipo","Optimizador","Mercado","Análisis algorítmico")


def navigation():
    if "active_page" not in st.session_state:
        st.session_state["active_page"]="Mi equipo"
    if st.session_state["active_page"] not in PAGES:
        st.session_state["active_page"]="Mercado"
    with st.container(key="v2_nav"):
        for col,page in zip(st.columns([1,1,1,1.4],gap="small"),PAGES):
            with col:
                if st.button(page,key="nav_"+page,width="stretch",
                             type="primary" if st.session_state["active_page"]==page else "secondary"):
                    st.session_state["active_page"]=page
                    st.rerun()
    return st.session_state["active_page"]


def get_catalogue():
    if "real_catalogue" not in st.session_state:
        try:
            st.session_state["real_catalogue"]=load_cache()
        except (OSError,ValueError,RuntimeError,KeyError):
            st.session_state["real_catalogue"]=None
        refresh_catalogue()
    elif time()-st.session_state.get("last_catalogue_attempt",0)>4*3600:
        refresh_catalogue()
    catalog=st.session_state["real_catalogue"]
    with st.container(key="v2_source"):
        a,b=st.columns([3,1],vertical_alignment="center")
        with a:
            if catalog:
                st.html(catalogue_line(catalog))
            else:
                st.caption("LaLiga Fantasy · Sin datos disponibles")
        with b:
            if st.button("Actualizar datos",width="stretch"):
                refresh_catalogue()
                st.rerun()
    if st.session_state.get("catalogue_error"):
        st.warning(st.session_state["catalogue_error"]+
                   (" Se mantiene la última instantánea disponible." if catalog else " Pulsa Actualizar datos para volver a intentar."))
    if catalog is None:
        st.info("Se necesita el catálogo real para utilizar el optimizador. No hay un modo de jugadores ficticios.")
        st.stop()
    age = catalog.age_hours()
    if age == float("inf"):
        st.warning("No se puede verificar la fecha del catálogo. Puedes consultar el mercado, pero actualiza los datos antes de obtener nuevas alineaciones.")
    elif age > 24:
        st.warning("Catálogo de hace más de 24 horas. Puedes consultar el mercado, pero actualiza los datos antes de obtener nuevas alineaciones.")
    return catalog


def refresh_catalogue():
    st.session_state["last_catalogue_attempt"]=time()
    try:
        with st.spinner("Actualizando el mercado de LaLiga Fantasy…"):
            st.session_state["real_catalogue"]=fetch_catalog()
        st.session_state["catalogue_error"]=None
    except (ValueError,OSError) as exc:
        st.session_state["catalogue_error"]=str(exc)


def squad_controls():
    """Editable tactical settings for the personal squad in this session."""
    prefixes = ("reserve_", "sales_ids_", "buy_ids_", "sale_prices_", "buy_prices_", "max_sales_",
                "lock_Mi equipo", "exclude_Mi equipo", "opt_clubs_Mi equipo")
    names = {"squad_mode", "owned_formation", "limit_squad_sales"}
    return {key: st.session_state[key] for key in st.session_state
            if key in names or key.startswith(prefixes)}


def activate_practice(ids, cash_m, seed):
    state = st.session_state
    if "practice_backup" not in state:
        state["practice_backup"] = (list(state.get("squad_ids", [])), state.get("squad_cash", 0.),
                                    list(state.get("squad_missing", [])))
        state["personal_controls"] = {**state.get("personal_controls", {}), **squad_controls()}
    # La simulación no hereda restricciones de otra plantilla.
    for key in squad_controls():
        del state[key]
    state["practice_seed"] = seed
    state["squad_ids"] = state["_squad_ids"] = list(ids)
    state["squad_cash"] = state["_squad_cash"] = cash_m
    state["squad_missing"] = []
    state.pop("v2_result", None)
    state.pop("alternative", None)


def load_personal_squad(saved):
    """Cargar otra plantilla empieza con restricciones propias, no las de una simulación."""
    state = st.session_state
    for key in squad_controls():
        del state[key]
    for key in ("practice_seed", "practice_backup", "personal_controls", "v2_result", "alternative"):
        state.pop(key, None)
    state["squad_missing"] = []
    state["squad_ids"] = state["_squad_ids"] = list(saved.ids)
    state["squad_cash"] = state["_squad_cash"] = saved.cash / 1_000_000


def squad_settings(players,objective,allow_random=True):
    byid={p.id:p for p in players}
    with st.container(key="practice_station"):
        st.html('<div class="practice-copy"><b>Generar plantilla</b><span>Once aleatorio de jugadores disponibles y saldo simulado.</span></div>')
        a,b,right=st.columns([1.2,1,1.1],vertical_alignment="bottom")
        with a:
            cash_range = st.slider("Intervalo de saldo (M€)", 0, 100, (5, 35))
        with b:
            cap = st.number_input("Valor máximo del once (M€, 0 = libre)", 0, 10000, 0)
        with right:
            if st.button("Generar equipo aleatorio",type="primary",width="stretch",disabled=not allow_random):
                try:
                    seed=random.SystemRandom().randrange(1,2**32)
                    trial=random_squad(tuple(p for p in players if p.available), objective, seed, squad_cap=cap*1_000_000 or None, cash_range=cash_range)
                    activate_practice([p.id for p in trial.players], trial.cash / 1_000_000, seed)
                except ValueError as exc:
                    st.error(str(exc))
        if "practice_seed" in st.session_state:
            st.caption(f"Simulación activa · {st.session_state['practice_seed']}. El guardado local está suspendido.")
            st.html(empty_note("Estás practicando", "Puedes cambiar jugadores y presupuesto sin perder tu plantilla personal. Pulsa Volver a mi plantilla anterior para recuperarla."))
            if st.button("Volver a mi plantilla anterior"):
                ids,cash,missing=st.session_state.pop("practice_backup")
                for key in squad_controls():
                    del st.session_state[key]
                st.session_state.update(st.session_state.get("personal_controls", {}))
                st.session_state.pop("practice_seed",None)
                st.session_state["squad_ids"]=ids
                st.session_state["_squad_ids"]=ids
                st.session_state["squad_cash"]=cash
                st.session_state["_squad_cash"]=cash
                st.session_state["squad_missing"]=missing
                st.session_state.pop("v2_result",None)
                st.session_state.pop("alternative",None)
    load_col,import_col=st.columns(2,gap="medium")
    with load_col:
        local=st.checkbox("Guardar automáticamente en este ordenador",key="local_squad",
                          help="Solo actívalo en tu instalación personal. El archivo queda en .fantasy-cache, no en GitHub. No usar en un servidor compartido.")
        if st.button("Recuperar copia local"):
            try:
                saved=read_squad()
                if saved is None:
                    st.info("Todavía no hay una copia guardada.")
                else:
                    load_personal_squad(saved)
            except (OSError,ValueError) as exc:
                st.error(str(exc))
    with import_col:
        upload=st.file_uploader("Importar mi plantilla (JSON)",type=["json"],key="squad_import")
        if upload is not None and st.button("Cargar plantilla"):
            try:
                saved=decode_squad(upload.getvalue())
                load_personal_squad(saved)
            except ValueError as exc:
                st.error(str(exc))
    st.html(section_label("01", "Plantilla de partida", "Selecciona tus jugadores o utiliza el modo entrenamiento."))
    previous=st.session_state.get("_squad_ids",st.session_state.get("squad_ids",[]))
    missing=(set(previous)|set(st.session_state.get("squad_missing",[])))-byid.keys()
    if missing:
        st.warning(f"{len(missing)} jugador(es) ya no figuran en el catálogo. Confirma su retirada antes de optimizar; no se supone que puedas venderlos.")
        if st.button("Confirmar retirada de jugadores sin datos"):
            missing=set()
    st.session_state["squad_missing"]=sorted(missing)
    st.session_state["_squad_ids"]=[i for i in previous if i in byid]
    ids=st.multiselect("Jugadores de mi plantilla",list(byid),format_func=lambda i:label(byid[i]),
                       key="_squad_ids",placeholder="Busca por nombre y añade todos tus jugadores")
    st.session_state["squad_ids"]=ids
    current=tuple(byid[i] for i in ids)
    if not current:
        st.html(empty_note("Todavía no tienes jugadores", "Busca jugadores en el selector o pulsa Generar equipo aleatorio. También puedes construir un once desde cero con el capital que indiques."))
    a,b,c=st.columns([1,1,1])
    with a:
        if "_squad_cash" not in st.session_state:
            st.session_state["_squad_cash"]=float(st.session_state.get("squad_cash",0.))
        cash_m=st.number_input("Dinero disponible (M€)",min_value=0.,max_value=10000.,
                               step=1.,format="%.6f",key="_squad_cash")
        st.session_state["squad_cash"]=cash_m
    cash=round(Decimal(str(cash_m))*1_000_000)
    if local and not missing and "practice_seed" not in st.session_state:
        try:
            stored=read_squad()
            if stored is not None and not ids and stored.ids:
                st.info("Hay una plantilla local anterior. Recupérala antes de sustituirla por una vacía.")
            elif stored!=decode_squad(encode_squad(ids,cash)):
                write_squad(ids,cash)
        except (OSError,ValueError) as exc:
            st.warning("No se pudo guardar la plantilla local: "+str(exc))
    st.download_button("Descargar mi plantilla (JSON)",encode_squad([*ids,*sorted(missing)],cash),"mi-plantilla.json","application/json")
    b.metric("Jugadores actuales",len(current))
    c.metric("Valor de la plantilla",euros(sum(p.price for p in current)))
    st.html(roster_summary(current))
    # La pizarra inicial se completa después de comprobar el escenario entero.
    preview = st.empty()
    st.html(section_label("02", "Estrategia de mercado", "Elige si quieres cambiar jugadores, completar la plantilla o alinear los que ya tienes."))
    mode=st.selectbox("Qué quieres hacer",("Optimizar con fichajes y ventas","Completar sin vender","Solo elegir el once actual"),
                      key="squad_mode")
    settings={"reserves":(),"sale_prices":{},"buy_prices":{},"max_sales":None}
    if mode=="Solo elegir el once actual":
        st.caption("Elige el once de mayor puntuación entre tus jugadores, sin fichajes ni ventas.")
    else:
        st.caption("Maximiza puntos. Se admite un saldo final de 0 €. Los jugadores actuales que no sean titulares ni suplentes protegidos se venden.")
        reserve_col,sale_col,buy_col=st.columns(3,gap="medium")
        with reserve_col:
            reserves=st.multiselect("Suplentes que quiero conservar fuera del once",ids,
                         format_func=lambda i:label(byid[i]),key="reserve_"+str(tuple(ids)),placeholder="Ninguno")
            settings["reserves"]=tuple(reserves)
            if mode=="Completar sin vender":
                settings["max_sales"]=0
                if len(current)-len(reserves)>11:
                    st.warning("Selecciona suficientes suplentes para dejar como máximo once titulares obligatorios.")
            elif st.checkbox("Limitar número de ventas", key="limit_squad_sales"):
                settings["max_sales"]=int(st.number_input("Máximo de ventas",min_value=0,max_value=len(current),value=min(3,len(current)),step=1,key="max_sales_"+str(len(current))))
        with sale_col:
            sales_ids=st.multiselect("Personalizar precio de venta",[i for i in ids if i not in reserves],
                                     format_func=lambda i:label(byid[i]),key="sales_ids_"+str(tuple(ids)),placeholder="Ninguno")
        with buy_col:
            buy_ids=st.multiselect("Personalizar precio de compra",[i for i in byid if i not in ids],
                                   format_func=lambda i:label(byid[i]),key="buy_ids_"+str(tuple(ids)),placeholder="Ninguno")
        for key,selected,title in (("sale_prices",sales_ids,"Venta"),("buy_prices",buy_ids,"Compra")):
            for i in selected:
                settings[key][i]=int(st.number_input(f"{title} · {byid[i].name} (€)",min_value=1,max_value=10**12,
                                                      value=byid[i].price,step=1000,key=f"{key}_{i}"))
        st.caption("Compras y ventas simuladas a los importes indicados.")
        capital=cash+sum(settings["sale_prices"].get(p.id,p.price) for p in current if p.id not in settings["reserves"])
        st.metric("Capital para el once",euros(capital))
    return current,cash,mode,settings,preview


def main():
    st.set_page_config(page_title="Fantasy Optimizer", layout="wide")
    st.html(stylesheet())
    with st.container(key="mast"):
        brand, sections = st.columns([1, 2], vertical_alignment="center")
        with brand:
            masthead()
        with sections:
            page = navigation()
    catalog=get_catalogue()
    players=catalog.players
    identity=sha256(repr(catalog).encode()).hexdigest()
    introductions={"Optimizador":"Construye el once de mayor puntuación, con o sin límite salarial.",
                   "Mi equipo":"Introduce tu plantilla y tu saldo. Descubre a quién vender, fichar y conservar.",
                   "Mercado":"Encuentra y compara posibles fichajes.",
                   "Análisis algorítmico":"Compara cinco métodos con una misma muestra de futbolistas reales."}
    page_heading(page, introductions[page], catalog.week)
    route_slot=st.empty() if page=="Mi equipo" else None
    if route_slot is not None:
        route_slot.html(route_guide(page))
    objectives=[o for o in OBJECTIVES if any(score(p,o) is not None for p in players)]
    if not objectives:
        st.error("No hay puntuaciones utilizables en este catálogo.")
        st.stop()
    with st.container(key="score_settings"):
        if page == "Optimizador":
            scoring, finances, tactics = st.columns([1.25, 1, 1], gap="medium")
        elif page == "Mercado":
            scoring, search_slot = st.columns([1,1.5],gap="medium")
        else:
            scoring, _ = st.columns([1,1])
        with scoring:
            objective = st.selectbox("Objetivo de puntuación", objectives,
                                     format_func=lambda o: OBJECTIVES[o],
                                     help="Estimación combina un 60 % de media de temporada y un 40 % "
                                          "de las últimas cinco jornadas disponibles. Forma reciente "
                                          "da más peso a las últimas jornadas. Sin historial reciente, "
                                          "ambas usan la media de temporada.")
    if page=="Mercado":
        catalogue_page(players,objective,True,search_slot,route_slot)
        return
    if page=="Análisis algorítmico":
        if catalog.age_hours()>24:
            st.info("Actualiza el catálogo para medir algoritmos con los candidatos actuales.")
            return
        players=tuple(p for p in players if p.available and score(p,objective) is not None)
        analysis_page(players,objective,identity,route_slot)
        scaling_page(players,objective,identity)
        st.subheader("Validación histórica de las estimaciones")
        st.caption("Se comparan predicciones de jornadas pasadas usando solo jornadas anteriores consecutivas, sin usar la media actual de temporada (evita fuga de información).")
        latest = max((w for p in players for w, _ in (p.history or p.recent)), default=0)
        holdout = st.checkbox("Evaluar solo las cuatro últimas jornadas observadas")
        validation=validate_recent(players, first_week=max(1, latest-3) if holdout else 1)
        if validation:
            editorial_table(validation,hide_index=True,width="stretch")
            st.caption("MAE mide el error absoluto medio. RMSE penaliza más los errores grandes. Un sesgo positivo indica sobreestimación. La media previa se reconstruye con las jornadas publicadas.")
        else:
            st.info("No hay suficientes jornadas consecutivas para una validación fiable.")
        return
    current=()
    settings={"reserves":(),"sale_prices":{},"buy_prices":{},"max_sales":None}
    cash=0
    transfer=False
    keep_all=False
    owned=False
    mode="Nuevo once"
    if page=="Mi equipo":
        current,cash,mode,settings,preview=squad_settings(players,objective,allow_random=catalog.age_hours()<=24)
        owned=mode=="Solo elegir el once actual"
        transfer=not owned
        keep_all=mode=="Completar sin vender"
        budget=None if owned else transfer_budget(current,cash)
        available=tuple(p for p in (current if owned else players) if p.available)
        formation=st.selectbox("Formación",("Automática",*FORMATIONS),key="owned_formation")
    else:
        with tactics:
            formation = st.selectbox("Formación", ("Automática", *FORMATIONS))
        with finances:
            price_field = st.empty()
            unlimited = st.checkbox("Sin límite salarial", value=False)
            if unlimited:
                budget = None
                st.caption("El once se elige por puntos en cada posición.")
            else:
                amount = price_field.number_input("Presupuesto (M€)", min_value=0., max_value=10000.,
                                         value=100., step=1., format="%.6f")
                budget = round(Decimal(str(amount))*1_000_000)
        available=tuple(p for p in players if p.available)
    if not owned:
        clubs=st.multiselect("Limitar a clubes (opcional)",sorted({p.club for p in available}),key="opt_clubs_"+page,placeholder="Todos los clubes")
        current_ids={p.id for p in current}
        available=tuple(p for p in available if (not clubs or p.club in clubs or (keep_all and p.id in current_ids))
                        and p.id not in settings["reserves"])
    st.caption(f"{len(available)} candidatos disponibles según LaLiga Fantasy. Se excluyen bajas, sanciones, dudas y estados sin confirmar; la titularidad real no está garantizada.")
    byid={p.id:p for p in available if score(p,objective) is not None}
    protected=({p.id for p in current}-set(settings["reserves"])) if keep_all else set()
    lock_col,exclude_col=st.columns(2)
    with lock_col:
        mandatory=st.multiselect("Jugadores obligatorios",[i for i in byid if i not in protected],
                                  format_func=lambda i:label(byid[i]),key="lock_"+page+identity+objective+mode,placeholder="Ninguno")
        locked=tuple(sorted(set(mandatory)|protected))
    with exclude_col:
        excluded=st.multiselect("Jugadores excluidos",[i for i in byid if i not in locked],
                                format_func=lambda i:label(byid[i]),key="exclude_"+page+identity+objective+mode,placeholder="Ninguno")
    if page == "Mi equipo" and "practice_seed" not in st.session_state:
        st.session_state["personal_controls"] = squad_controls()
    method="Branch and Bound"
    limit=3.
    if budget is not None:
        method_col,limit_col=st.columns(2)
        with method_col:
            method=st.selectbox("Motor de optimización",("Branch and Bound","Programación dinámica","Greedy"))
        with limit_col:
            limit=st.slider("Tiempo máximo de búsqueda (s)",0.5,10.,3.,step=0.5)
        st.caption("Branch and Bound: método exacto recomendado. Greedy: aproximado.")
        if transfer and settings["max_sales"] is not None:
            st.caption("Si el motor elegido no obtiene un once que respete el máximo de ventas, interviene la programación dinámica con cupos de retención.")
    formations=tuple(FORMATIONS) if formation=="Automática" else (formation,)
    scenario=(identity,page,mode,tuple(p.id for p in available),tuple(p.id for p in current),cash,budget,
              formation,objective,locked,tuple(excluded),method,limit,repr(settings))
    action="Optimizar mi equipo" if transfer else "Calcular mejor once"
    capital_label=("Sin límite salarial" if budget is None else euros(budget))
    if transfer:
        capital_label=euros(cash+sum(settings["sale_prices"].get(p.id,p.price) for p in current if p.id not in settings["reserves"]))
    if owned:
        capital_label="Sin compras"
    st.html(scenario_ticket(formation,OBJECTIVES[objective],len(byid)-len(excluded),capital_label,len(locked),len(excluded),personal=transfer))
    if page=="Mi equipo":
        st.html(section_label("03", "Ejecutar optimización", "Se respeta la formación, las restricciones y el capital disponible."))
    unavailable_locked=protected-byid.keys()
    if unavailable_locked:
        names=", ".join(p.name for p in current if p.id in unavailable_locked)
        st.warning(f"No pueden ser titulares obligatorios: {names}. Protégelos como suplentes o cambia la estrategia.")
    blocked=bool(unavailable_locked) or catalog.age_hours()>24 or (keep_all and len(current)-len(settings["reserves"])>11) or (page=="Mi equipo" and bool(st.session_state.get("squad_missing")))
    if st.button(action,type="primary",width="stretch",disabled=blocked):
        st.session_state.pop("v2_result",None)
        try:
            with st.spinner("Buscando el once de mayor puntuación…"):
                if transfer:
                    result=optimize_transfers(available,current,cash,formations,objective,
                                              locked,excluded,method,limit,keep_all,**{**settings,"buy_prices":{i:v for i,v in settings["buy_prices"].items() if i in {p.id for p in available}}})
                    baseline=optimize(tuple(p for p in current if p.available),None,tuple(FORMATIONS),objective,owned=True)[0]
                    context=(current,cash,baseline,settings)
                else:
                    result=optimize(available,budget,formations,objective,locked,excluded,method,limit,owned)
                    context=None
                st.session_state["v2_result"]=(scenario,result,context)
        except (ValueError,RuntimeError) as exc:
            st.error(str(exc))
    saved=st.session_state.get("v2_result")
    if route_slot is not None:
        route_slot.html(route_guide(page,2 if saved and saved[0]==scenario else (1 if current and page=="Mi equipo" else 0)))
    if page=="Mi equipo" and current:
        # Solo ocultar la plantilla previa cuando realmente hay una comparación visible.
        comparison_visible = (not blocked and transfer and saved and saved[0]==scenario
                              and saved[1][0] is not None)
        if not comparison_visible:
            with preview.container():
                with st.container(key="current_preview"):
                    pitch(squad_preview(current,objective),objective,"Mi plantilla actual",show_status=False)
    if blocked:
        st.html(empty_note("Revisa tu plantilla antes de continuar", "Resuelve los avisos anteriores para activar el cálculo."))
    elif not saved or saved[0]!=scenario:
        st.html(empty_note("Todo listo para calcular" if not saved else "Configuración modificada",
                           "Pulsa "+action+" para obtener el resultado de estas condiciones. El cálculo no se ejecuta al cambiar los controles."))
    if not blocked and saved and saved[0]==scenario:
        viewed = show_lineup(saved[1],objective,budget,saved[2])
        if transfer and viewed is not None:
            current_ids={p.id for p in current}
            options={p.id:p for p in viewed.players if p.id not in current_ids and p.id not in locked}
            if options:
                st.markdown("#### Alternativa a un fichaje")
                st.caption(f"Alternativa para la formación {viewed.formation} que estás viendo.")
                viewed_key = (viewed.formation, tuple(p.id for p in viewed.players))
                unavailable=st.selectbox("Fichaje que no puedes realizar",list(options),
                                         format_func=lambda i:label(options[i]),key="plan_b_"+str(viewed_key))
                alt_key=(scenario,viewed_key,unavailable)
                if st.button("Calcular alternativa"):
                    with st.spinner("Buscando alternativa…"):
                        alternative=optimize_transfers(available,current,cash,(viewed.formation,),objective,
                            locked,tuple(set(excluded)|{unavailable}),method,limit,keep_all,
                            **{**settings,"buy_prices":{i:v for i,v in settings["buy_prices"].items() if i in {p.id for p in available}}})
                        st.session_state["alternative"]=(alt_key,alternative)
                alt=st.session_state.get("alternative")
                if alt and alt[0]==alt_key:
                    other,proven,_,elapsed=alt[1]
                    if other is None:
                        st.warning("No se encontró una alternativa factible con estas restricciones.")
                    else:
                        plan=build_transfer_plan(current,other.players,cash,**settings)
                        a,b,c=st.columns(3)
                        a.metric("Puntos alternativos",points(other.score))
                        b.metric("Diferencia",f"{(other.score-viewed.score)/100:+.2f} pts")
                        c.metric("Saldo final",euros(plan.cash_after))
                        st.caption("Óptimo certificado" if proven else "Mejor alternativa encontrada, sin garantía de optimalidad")
                        if other.retention_fallback:
                            st.caption("Esta alternativa ha recurrido a programación dinámica con cupos de retención.")
                        editorial_table([{"Acción":action,"Jugador":p.name,"Club":p.club,
                            "Precio (€)":prices.get(p.id,p.price)}
                            for action,group,prices in (("Vender",plan.sold,settings["sale_prices"]),("Comprar",plan.bought,settings["buy_prices"]))
                            for p in group],hide_index=True,width="stretch")
                        pitch(other,objective,"Once alternativo")


if __name__=="__main__":
    main()
