"""Fantasy Optimizer · planificación de plantillas y laboratorio algorítmico."""
from decimal import Decimal
from hashlib import sha256
from html import escape
import random
from io import StringIO
import csv

import streamlit as st

from fantasy.catalog import fetch_catalog, load_cache
from fantasy.optimizer import FORMATIONS, METHODS, optimize, score
from fantasy.transfers import transfer_budget, optimize_transfers, build_transfer_plan
from fantasy.squad import encode_squad, decode_squad, read_squad, write_squad
from fantasy.forecast import validate_recent
from fantasy.scenarios import random_squad, balanced_sample, legal_combinations, budget_for_experiment
from fantasy.lab import GUIDE, EXPLAIN, ORDER, compare, summarize

from ui.editorial import catalogue_line, masthead, page_heading, stylesheet, state_chip, editorial_table
from ui.tactical import pitch_markup
from ui.reporting import (section_label, roster_summary, balance_equation, movement_list,
                          comparison_summary, market_summary, scout_profiles)
from ui.charts import score_comparison, history_chart, scaling_chart, lab_score_chart, pruning_chart
from ui.lab_report import lab_verdict, race_markup, didactic_example
from ui.ux import route_guide, empty_note, scenario_ticket, transfer_overview, active_filters, lab_takeaway
OBJECTIVES={"Estimación":"Estimación de la próxima jornada", "Media":"Media histórica", "Histórico":"Puntos acumulados", "Forma reciente":"Forma reciente ponderada"}
STATUS={"optimal":"Óptimo certificado","feasible":"Factible","timeout":"Límite alcanzado","infeasible":"Inviable","skipped":"Omitido"}
POSITIONS=("POR","DEF","MED","DEL")


def euros(value):
    return f"{value:,}".replace(",",".")+" €"


def points(value):
    return "N/D" if value is None else f"{value/100:.2f}".replace(".",",")


def label(p):
    return f"{p.name} · {p.club} · {p.position} · {euros(p.price)}"


def pitch(lineup, objective, title='Tu mejor once', new_ids=()):
    st.html(pitch_markup(lineup, objective, title, new_ids))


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
        with st.expander("Detalle de la alineación"):
            editorial_table([player_row(p,objective) for p in sorted(viewed.players,key=lambda p:(POSITIONS.index(p.position),p.name.casefold(),p.id))],hide_index=True,width="stretch")
    with st.expander("Resultados por formación y detalle del cálculo"):
        editorial_table([{"Formación":r.formation,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
                       "Valor (€)":r.cost,"Cota":None if r.upper is None else r.upper/100,
                       "Tiempo (ms)":round(r.seconds*1000,3)} for r in all_results],hide_index=True,width="stretch")


def show_transfer_plan(current,lineup,cash,baseline,objective,settings):
    plan=build_transfer_plan(current,lineup.players,cash,**settings)
    st.subheader("Plan de fichajes")
    st.caption("Informe de dirección deportiva · simulación, no se ejecutan operaciones.")
    st.html(transfer_overview(plan,lineup,baseline))
    st.html(section_label("01", "El cambio de equipo", "Compara el mejor once inicial con la alineación propuesta."))
    with st.container(key="transfer_statistics"):
        a,b,c,d=st.columns(4)
        a.metric("Saldo inicial",euros(cash))
        b.metric("Ingresos por ventas",euros(plan.sales))
        c.metric("Coste de fichajes",euros(plan.purchases))
        d.metric("Saldo final",euros(plan.cash_after))
    if baseline is not None:
        delta=lineup.score-baseline.score
        st.html(comparison_summary(baseline.score,lineup.score,baseline.cost,lineup.cost,
                                  baseline.formation,lineup.formation))
        st.metric("Puntuación del once final",points(lineup.score),f"{delta/100:+.2f} pts frente al mejor once actual")
        st.caption(f"Mejor once de partida: {baseline.formation} · {points(baseline.score)} pts.")
        with st.expander("Comparación visual antes y después",expanded=True):
            before,after=st.columns(2,gap="medium")
            with before:
                pitch(baseline,objective,"Once actual")
                st.metric("Puntos actuales",points(baseline.score))
            with after:
                pitch(lineup,objective,"Once optimizado",{p.id for p in plan.bought})
                st.metric("Puntos optimizados",points(lineup.score),f"{delta/100:+.2f} pts")
            st.caption("Los jugadores marcados como «Fichaje» se incorporan al once.")
    else:
        st.caption("La plantilla inicial no permite formar un once completo con las formaciones solicitadas; no se calcula una mejora porcentual ficticia.")
        pitch(lineup,objective,"Once optimizado",{p.id for p in plan.bought})
    st.html(section_label("02", "Operaciones de mercado", "Realiza primero las ventas y después las incorporaciones. Los importes son los del escenario."))
    left,right=st.columns(2,gap="medium")
    with left:
        st.html(movement_list(plan.sold,"Vender",objective,settings["sale_prices"],"No necesitas vender jugadores."))
    with right:
        st.html(movement_list(plan.bought,"Comprar",objective,settings["buy_prices"],"No necesitas fichar jugadores."))
    st.html(section_label("03", "Conciliación de caja", "El objetivo es maximizar puntos; un saldo final de cero euros es válido."))
    st.html(balance_equation(plan))
    if plan.sold or plan.bought:
        balance = cash
        journal = []
        for action, players, sign, prices in (("Venta", plan.sold, 1, settings["sale_prices"]),
                                               ("Fichaje", plan.bought, -1, settings["buy_prices"])):
            for p in players:
                change = sign * prices.get(p.id, p.price)
                balance += change
                value = score(p, objective)
                journal.append({"Operación": action, "Jugador": p.name, "Pos.": p.position,
                                "Puntos": None if value is None else value/100,
                                "Movimiento (€)": change, "Saldo (€)": balance})
        with st.expander("Detalle de cada movimiento y saldo exacto"):
            editorial_table(journal, hide_index=True, width="stretch")
    def moves(items,heading,empty,prices=None):
        st.markdown("#### "+heading+f" ({len(items)})")
        if not items:
            st.caption(empty)
            return
        editorial_table([{"Jugador":p.name,"Club":p.club,"Pos.":p.position,"Valor (€)":(prices or {}).get(p.id,p.price),
                       "Puntos":None if score(p,objective) is None else score(p,objective)/100}
                      for p in items],hide_index=True,width="stretch")
    with st.expander(f"Conservar · {len(plan.retained)} jugadores"):
        moves(plan.retained,"Jugadores que permanecen","No permanece ningún jugador de la plantilla original.")
    if plan.reserves:
        with st.expander(f"Suplentes protegidos · {len(plan.reserves)}"):
            moves(plan.reserves,"Suplentes","")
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
            "Estado (fuente)":p.status}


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
            statuses=st.multiselect("Disponibilidad",sorted({p.status for p in players}),key="market_status",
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
    candidates.sort(key=merit,reverse=True)
    st.html(active_filters(raw_query,positions,clubs,statuses,maximum))
    st.html(market_summary(candidates,len(players)))
    st.caption(f"{len(candidates)} jugadores encontrados · La rentabilidad no garantiza el rendimiento futuro.")
    if not candidates:
        st.info("No hay jugadores que coincidan con estos filtros.")
        st.caption("Pulsa Limpiar filtros para volver al catálogo completo.")
        return
    st.html(section_label("01", "Base de scouting", "Todos los resultados filtrados. Las columnas pueden ordenarse; los precios se mantienen en euros exactos."))
    editorial_table([player_row(p,objective) for p in candidates],hide_index=True,width="stretch",
                    column_order=["Jugador","Pos.","Club","Precio (€)","Puntos","Media","Estimación","Pts/M€","Estado (fuente)","Rival","Localía","Últimas jornadas"])
    st.html(section_label("02", "Comparativa de fichajes", "Estudia hasta cuatro candidatos y llévalos a una simulación sin cambiar tu plantilla personal."))
    with st.expander("Comparar hasta cuatro futbolistas",expanded=True):
        byid={p.id:p for p in candidates}
        chosen=st.multiselect("Comparar fichajes (máximo cuatro)",list(byid),
                              format_func=lambda i:label(byid[i]),max_selections=4,placeholder="Selecciona futbolistas")
        if route_slot is not None:
            route_slot.html(route_guide("Mercado",2 if chosen else 1))
        if chosen:
            st.html(scout_profiles([byid[i] for i in chosen],objective))
            with st.expander("Estadísticas completas de los seleccionados"):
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
    st.html(section_label("01", "El problema", "Cinco estrategias sobre exactamente la misma muestra de futbolistas."))
    st.html('<div class="lab-problem"><div><small>OBJETIVO</small><strong>Máximos puntos</strong><span>Maximizar la suma de las puntuaciones de los seleccionados.</span></div>'
            '<div><small>RESTRICCIONES</small><strong>11 plazas</strong><span>Cuotas por posición y coste total no superior al presupuesto.</span></div>'
            '<div><small>COMPARACIÓN</small><strong>5 métodos</strong><span>Misma formación, candidatos, puntuaciones y límite temporal.</span></div></div>')
    a,b,c=st.columns(3)
    with a:
        formation=st.selectbox("Formación de prueba",tuple(FORMATIONS))
    with b:
        size=st.selectbox("Candidatos",tuple(sorted({min(len(players),n) for n in (15,20,40,100,200,len(players))})))
    with c:
        limit=st.number_input("Límite por método (s)",min_value=0.1,max_value=5.,value=1.,step=0.1)
    if size<11:
        st.warning("Se necesitan al menos once candidatos.")
        return
    sample=sample_catalogue(players,formation,objective,size)
    suggested=budget_for_experiment(sample,formation,objective)
    if suggested is None:
        st.warning("No hay suficientes candidatos por posición para esta formación.")
        return
    with st.expander("Personalizar presupuesto de prueba"):
        manual=st.checkbox("Introducir presupuesto manual")
        budget=round(Decimal(str(st.number_input("Presupuesto prueba (M€)",min_value=0.,value=100.,step=5.)))*1_000_000) if manual else suggested
    count=legal_combinations(sample,formation)
    a,b,c=st.columns(3)
    a.metric("Candidatos reales",len(sample))
    b.metric("Presupuesto",euros(budget))
    c.metric("Onces por posiciones",f"{count:,}".replace(",","."))
    st.caption("Presupuesto automático: punto medio entre el once más barato y el de mayor puntuación sin límite. Muestra reproducible, semilla 42.")
    st.html(section_label("02", "Ejecuta el experimento", "El cálculo solo comienza cuando pulses el botón."))
    key=(identity,formation,objective,size,budget,limit)
    if st.button("Comparar cinco algoritmos",type="primary",width="stretch"):
        with st.spinner("Midiendo los cinco métodos…"):
            results=compare(sample,budget,formation,objective,limit)
        st.session_state["five_methods"]=(key,results)
    saved=st.session_state.get("five_methods")
    if route_slot is not None:
        route_slot.html(route_guide("Análisis algorítmico",2 if saved and saved[0]==key else 0))
    if saved and saved[0]==key:
        results=saved[1]
        diagnosis=summarize(results)
        optimum=diagnosis["optimum"]
        if diagnosis["conflict"]:
            st.error("Resultados incompatibles entre métodos. No se publica un óptimo.")
        elif diagnosis["infeasible"]:
            st.warning("No existe un once factible para este escenario.")
        elif optimum is not None:
            st.success(f"Óptimo certificado: {points(optimum)} puntos. "+(f"Método exacto más rápido en esta ejecución: {diagnosis['fastest']}." if diagnosis["fastest"] else "Certificado mediante cotas cruzadas."))
        elif diagnosis["lower"] is not None:
            st.info(f"Mejor resultado encontrado: {points(diagnosis['lower'])} puntos. No se ha certificado el máximo.")
        st.subheader("Marcador de resultados")
        st.html(lab_verdict(diagnosis))
        st.html(lab_takeaway(results,diagnosis))
        max_time=max((elapsed for r,elapsed in results.values() if r.status!="skipped"),default=1.) or 1.
        rows=[]
        for name,(r,elapsed) in results.items():
            gap=None if optimum is None or r.score is None else (optimum-r.score)/100
            st.html(race_markup(name,r,elapsed,max_time,optimum))
            rows.append({"Método":name,"Estado":STATUS[r.status],"Puntos":None if r.score is None else r.score/100,
                         "Cota":None if r.upper is None else r.upper/100,"Coste (€)":r.cost,
                         "Tiempo total (ms)":round(elapsed*1000,3) if r.status!="skipped" else None,
                         "Estados / nodos":r.nodes,"Podas":r.pruned,"Diferencia en puntos":gap})
        st.caption("Las barras muestran tiempo total medido: una barra más corta es más rápida, pero no garantiza una mejor solución. Un método omitido no tiene tiempo ni puntuación; un límite alcanzado conserva una solución factible cuando existe.")
        with st.expander("Puntuaciones obtenidas",expanded=True):
            st.pyplot(lab_score_chart(results,optimum),width="stretch")
            st.caption("La línea discontinua aparece únicamente cuando se demuestra el óptimo. Una barra tramada corresponde a un resultado interrumpido.")
        with st.expander("Exploración y podas"):
            counts = [{"Método": name, "Nodos": count, "Decisión": decision}
                      for name in ("Backtracking", "Branch and Bound")
                      for r, _ in [results[name]]
                      if r.nodes is not None and r.pruned is not None
                      for decision, count in (("Podados", r.pruned), ("Otros visitados", r.nodes-r.pruned))]
            if counts:
                st.pyplot(pruning_chart(counts),width="stretch")
                editorial_table(counts)
                st.caption("Nodos registrados en esta ejecución. Cada poda evita explorar los descendientes de esa rama.")
            else:
                st.caption("La ejecución terminó sin contadores de exploración.")
        with st.expander("Resultados técnicos y exportación"):
            editorial_table(rows,hide_index=True,width="stretch")
            stream=StringIO(newline="")
            writer=csv.DictWriter(stream,fieldnames=("formation","objective","budget_eur","candidates","limit_s",*rows[0].keys()))
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(formation=formation,objective=objective,budget_eur=budget,candidates=len(sample),limit_s=limit,**row))
            st.download_button("Descargar comparación (CSV)",stream.getvalue().encode("utf-8-sig"),"cinco-metodos.csv","text/csv")
    else:
        st.html(empty_note("Tu primera comparación", "Pulsa Comparar cinco algoritmos. Todos recibirán los mismos jugadores y presupuesto. Verás sus puntos, tiempos y si han demostrado el óptimo."))
        if saved:
            st.caption("Has cambiado el escenario. Ejecuta de nuevo la comparación para actualizar los resultados.")
    st.html(section_label("03", "Entender las estrategias", "Por qué los métodos exactos y aproximados pueden tener resultados diferentes."))
    st.html('<div class="method-strip">'+"".join('<div><b>'+escape(name)+'</b><span>'+escape(EXPLAIN[name][0])+'</span></div>' for name in ORDER)+'</div>')
    with st.expander("Ejemplo didáctico de optimización",expanded=not (saved and saved[0]==key)):
        st.html(didactic_example())
    with st.expander("Cómo funciona cada algoritmo"):
        selected = st.selectbox("Método que quieres estudiar",ORDER,key="lab_guide")
        verb,explanation,complexity=EXPLAIN[selected]
        st.markdown(f"**{selected} — {verb}**")
        st.write(explanation)
        st.code(GUIDE[selected][0], language=None)
        st.caption(complexity + ". " + GUIDE[selected][1])
        st.caption("Óptimo certificado = no existe otro once con más puntos. Factible = cumple las restricciones, pero no necesariamente es el mejor.")

def scaling_page(players,objective,identity):
    st.html(section_label("04", "Escalabilidad", "Cómo cambia el esfuerzo al aumentar el número de candidatos."))
    with st.expander("Experimento de escalabilidad"):
        st.caption("Muestras reproducibles del catálogo, misma formación y presupuesto. Los métodos tienen 0,25 s por escenario. Las ejecuciones interrumpidas se conservan como tales.")
        formation=st.selectbox("Formación del experimento",tuple(FORMATIONS),key="scaling_formation")
        budget=round(Decimal(str(st.number_input("Presupuesto del experimento (M€)",min_value=0.,value=100.,step=5.,key="scaling_budget")))*1_000_000)
        repeated = st.checkbox("Repetir con semillas 42, 43 y 44 (tres repeticiones por semilla)")
        key=(identity,objective,formation,budget,repeated)
        if st.button("Medir escalabilidad"):
            rows=[]
            with st.spinner("Midiendo los algoritmos…"):
                for size in sorted({min(n,len(players)) for n in (15,20,40,100,200,len(players))}):
                    for seed in ((42, 43, 44) if repeated else (42,)):
                        sample = sample_catalogue(players, formation, objective, size, seed)
                        for repetition in range(1, 4 if repeated else 2):
                            for name, (r, elapsed) in compare(sample, budget, formation, objective, .25).items():
                                rows.append({"Candidatos":len(sample), "Método":name, "Estado":STATUS[r.status],
                                             "Semilla":seed, "Repetición":repetition,
                                             "Tiempo (ms)": elapsed*1000 if r.status!="skipped" else None,
                                             "Puntos":None if r.score is None else r.score/100,
                                             "Cota":None if r.upper is None else r.upper/100,
                                             "Nodos":r.nodes, "Podas":r.pruned})
            st.session_state["scaling_results"]=(key,rows)
        saved=st.session_state.get("scaling_results")
        if saved and saved[0]==key:
            import pandas as pd
            df=pd.DataFrame(saved[1])
            grouped = df.groupby(["Candidatos", "Método", "Estado"])["Tiempo (ms)"]
            summary = grouped.agg(Mediana="median", Mínimo="min", Máximo="max", Ejecuciones="size").reset_index()
            st.pyplot(scaling_chart(saved[1]),width="stretch")
            st.caption("Líneas: medianas de ejecuciones con solución que terminaron. Marcadores huecos rojos: límites alcanzados; cruces: problemas inviables. Las omisiones no se dibujan. La tabla agrupa por estado y conserva el número de intentos.")
            editorial_table(summary, hide_index=True, width="stretch")
            with st.expander("Todas las ejecuciones del experimento"):
                editorial_table(df,hide_index=True,width="stretch")
            st.download_button("Descargar experimento (CSV)",df.to_csv(index=False).encode("utf-8-sig"),"escalabilidad.csv","text/csv")
            st.caption("Tiempo total medido, incluida la preparación del problema; los timeouts no son óptimos. Los métodos omitidos no tienen tiempo registrado.")



PAGES=("Mi equipo","Optimizador","Mercado","Análisis algorítmico")


def navigation():
    if "active_page" not in st.session_state:
        st.session_state["active_page"]="Optimizador"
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
        if st.session_state["real_catalogue"] is None:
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
    return catalog


def refresh_catalogue():
    try:
        with st.spinner("Actualizando el mercado de LaLiga Fantasy…"):
            st.session_state["real_catalogue"]=fetch_catalog()
        st.session_state["catalogue_error"]=None
    except (ValueError,OSError) as exc:
        st.session_state["catalogue_error"]=str(exc)


def squad_controls():
    """Editable tactical settings for the personal squad in this session."""
    prefixes = ("reserve_", "sales_ids_", "buy_ids_", "sale_prices_", "buy_prices_", "max_sales_",
                "lock_Mi equipo", "exclude_Mi equipo", "opt_clubs_Mi equipo", "statuses_Mi equipo")
    names = {"healthy_Mi equipo", "squad_mode", "owned_formation", "limit_squad_sales"}
    return {key: st.session_state[key] for key in st.session_state
            if key in names or key.startswith(prefixes)}


def activate_practice(ids, cash_m, seed):
    state = st.session_state
    if "practice_backup" not in state:
        state["practice_backup"] = (list(state.get("squad_ids", [])), state.get("squad_cash", 0.),
                                    list(state.get("squad_missing", [])))
    state["practice_seed"] = seed
    state["squad_ids"] = state["_squad_ids"] = list(ids)
    state["squad_cash"] = state["_squad_cash"] = cash_m
    state["squad_missing"] = []
    state.pop("v2_result", None)
    state.pop("alternative", None)


def squad_settings(players,objective):
    byid={p.id:p for p in players}
    with st.container(key="practice_station"):
        left,right=st.columns([2,1],vertical_alignment="center")
        with left:
            st.html('<div class="practice-copy"><b>Modo entrenamiento</b><span>Un once aleatorio de futbolistas del catálogo y saldo simulado. No modifica tu cuenta Fantasy.</span></div>')
            with st.expander("Configurar escenario"):
                cash_range = st.slider("Intervalo de saldo (M€)", 0, 100, (5, 35))
                cap = st.number_input("Valor máximo del once (M€, 0 = libre)", 0, 10000, 0)
        with right:
            if st.button("Generar equipo aleatorio",type="primary",width="stretch"):
                try:
                    seed=random.SystemRandom().randrange(1,2**32)
                    trial=random_squad(players, objective, seed, squad_cap=cap*1_000_000 or None, cash_range=cash_range)
                    activate_practice([p.id for p in trial.players], trial.cash / 1_000_000, seed)
                    for key in squad_controls():
                        del st.session_state[key]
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
    with st.expander("Guardar o recuperar mi plantilla"):
        local=st.checkbox("Guardar automáticamente en este ordenador",key="local_squad",
                          help="Solo actívalo en tu instalación personal. El archivo queda en .fantasy-cache, no en GitHub. No usar en un servidor compartido.")
        if st.button("Recuperar copia local"):
            try:
                saved=read_squad()
                if saved is None:
                    st.info("Todavía no hay una copia guardada.")
                else:
                    st.session_state.pop("practice_seed",None)
                    st.session_state.pop("practice_backup",None)
                    st.session_state["squad_missing"]=[]
                    st.session_state["squad_ids"]=list(saved.ids)
                    st.session_state["_squad_ids"]=list(saved.ids)
                    st.session_state["squad_cash"]=saved.cash/1_000_000
                    st.session_state["_squad_cash"]=saved.cash/1_000_000
            except (OSError,ValueError) as exc:
                st.error(str(exc))
        upload=st.file_uploader("Importar mi plantilla (JSON)",type=["json"],key="squad_import")
        if upload is not None and st.button("Cargar plantilla"):
            try:
                saved=decode_squad(upload.getvalue())
                st.session_state.pop("practice_seed",None)
                st.session_state.pop("practice_backup",None)
                st.session_state["squad_missing"]=[]
                st.session_state["squad_ids"]=list(saved.ids)
                st.session_state["_squad_ids"]=list(saved.ids)
                st.session_state["squad_cash"]=saved.cash/1_000_000
                st.session_state["_squad_cash"]=saved.cash/1_000_000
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
        cash_m=st.number_input("Dinero disponible (M€)",min_value=0.,max_value=10000.,
                               value=float(st.session_state.get("squad_cash",0.)),step=1.,format="%.6f",key="_squad_cash")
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
    st.html(section_label("02", "Estrategia de mercado", "Elige si quieres cambiar jugadores, completar la plantilla o alinear los que ya tienes."))
    mode=st.selectbox("Qué quieres hacer",("Optimizar con fichajes y ventas","Completar sin vender","Solo elegir el once actual"),
                      key="squad_mode")
    settings={"reserves":(),"sale_prices":{},"buy_prices":{},"max_sales":None}
    if mode=="Solo elegir el once actual":
        st.caption("Elige el once de mayor puntuación entre tus jugadores, sin fichajes ni ventas.")
    else:
        st.caption("Maximiza puntos. Se admite un saldo final de 0 €. Los jugadores actuales que no sean titulares ni suplentes protegidos se venden.")
        with st.expander("Suplentes, límite de ventas y precios",expanded=False):
            reserves=st.multiselect("Suplentes que quiero conservar fuera del once",ids,
                         format_func=lambda i:label(byid[i]),key="reserve_"+str(tuple(ids)),placeholder="Ninguno")
            settings["reserves"]=tuple(reserves)
            if mode=="Completar sin vender":
                settings["max_sales"]=0
                if len(current)-len(reserves)>11:
                    st.warning("Selecciona suficientes suplentes para dejar como máximo once titulares obligatorios.")
            elif st.checkbox("Limitar número de ventas", key="limit_squad_sales"):
                settings["max_sales"]=int(st.number_input("Máximo de ventas",min_value=0,max_value=len(current),value=min(3,len(current)),step=1,key="max_sales_"+str(len(current))))
            sales_ids=st.multiselect("Personalizar precio de venta",[i for i in ids if i not in reserves],
                                     format_func=lambda i:label(byid[i]),key="sales_ids_"+str(tuple(ids)),placeholder="Ninguno")
            buy_ids=st.multiselect("Personalizar precio de compra",[i for i in byid if i not in ids],
                                   format_func=lambda i:label(byid[i]),key="buy_ids_"+str(tuple(ids)),placeholder="Ninguno")
            for key,selected,title in (("sale_prices",sales_ids,"Venta"),("buy_prices",buy_ids,"Compra")):
                for i in selected:
                    settings[key][i]=int(st.number_input(f"{title} · {byid[i].name} (€)",min_value=1,max_value=10**12,
                                                          value=byid[i].price,step=1000,key=f"{key}_{i}"))
            st.caption("Los precios deben ser positivos. Las ofertas son hipotéticas; la aplicación no puja ni vende en tu cuenta.")
        capital=cash+sum(settings["sale_prices"].get(p.id,p.price) for p in current if p.id not in settings["reserves"])
        st.metric("Capital para el once",euros(capital))
    if current:
        with st.expander("Ver mi plantilla",expanded="practice_seed" in st.session_state):
            editorial_table([player_row(p,objective) for p in current],hide_index=True,width="stretch")
    return current,cash,mode,settings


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
    route_slot=st.empty()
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
            scoring = st.container()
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
        analysis_page(players,objective,identity,route_slot)
        scaling_page(players,objective,identity)
        st.html(section_label("05", "Validación de los puntos esperados", "La optimización depende de la calidad de la puntuación que recibe."))
        with st.expander("Validación histórica de las estimaciones"):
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
        current,cash,mode,settings=squad_settings(players,objective)
        owned=mode=="Solo elegir el once actual"
        transfer=not owned
        keep_all=mode=="Completar sin vender"
        budget=None if owned else transfer_budget(current,cash)
        available=current if owned else players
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
        available=players
    if not owned:
        with st.expander("Filtros y restricciones"):
            clubs=st.multiselect("Equipos considerados",sorted({p.club for p in players}),key="opt_clubs_"+page+identity,placeholder="Todos los clubes")
            healthy=st.checkbox("Solo estado OK según la fuente",value=False,key="healthy_"+page)
            statuses=st.multiselect("Estados que quieres excluir",sorted({p.status for p in players}),key="statuses_"+page+identity,placeholder="Ninguno")
            current_ids={p.id for p in current}
            available=tuple(p for p in players if
                            (keep_all and p.id in current_ids) or
                            ((not clubs or p.club in clubs) and (not healthy or p.status.casefold()=="ok") and p.status not in statuses))
            available=tuple(p for p in available if p.id not in settings["reserves"])
            if transfer:
                st.caption("Los filtros limitan los candidatos del once final; los jugadores de tu plantilla que queden fuera podrán venderse. En Completar sin vender se mantienen todos los actuales.")
    byid={p.id:p for p in available if score(p,objective) is not None}
    protected=({p.id for p in current}-set(settings["reserves"])) if keep_all else set()
    with st.expander("Jugadores obligatorios y excluidos"):
        mandatory=st.multiselect("Jugadores obligatorios",[i for i in byid if i not in protected],
                                  format_func=lambda i:label(byid[i]),key="lock_"+page+identity+objective+mode,placeholder="Ninguno")
        locked=tuple(sorted(set(mandatory)|protected))
        excluded=st.multiselect("Jugadores excluidos",[i for i in byid if i not in locked],
                                format_func=lambda i:label(byid[i]),key="exclude_"+page+identity+objective+mode,placeholder="Ninguno")
    if page == "Mi equipo" and "practice_seed" not in st.session_state:
        st.session_state["personal_controls"] = squad_controls()
    method="Branch and Bound"
    limit=3.
    if budget is not None:
        with st.expander("Opciones avanzadas del cálculo"):
            method=st.selectbox("Motor de optimización",("Branch and Bound","Programación dinámica","Greedy"))
            limit=st.slider("Tiempo máximo de búsqueda (s)",0.5,10.,3.,step=0.5)
            st.caption("Branch and Bound es el motor exacto recomendado. Greedy es aproximado. Los métodos exhaustivos se estudian en Análisis algorítmico.")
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
    blocked=(keep_all and len(current)-len(settings["reserves"])>11) or (page=="Mi equipo" and bool(st.session_state.get("squad_missing")))
    if st.button(action,type="primary",width="stretch",disabled=blocked):
        st.session_state.pop("v2_result",None)
        try:
            with st.spinner("Buscando el once de mayor puntuación…"):
                if transfer:
                    result=optimize_transfers(available,current,cash,formations,objective,
                                              locked,excluded,method,limit,keep_all,**{**settings,"buy_prices":{i:v for i,v in settings["buy_prices"].items() if i in {p.id for p in available}}})
                    baseline=optimize(current,None,formations,objective,owned=True)[0]
                    context=(current,cash,baseline,settings)
                else:
                    result=optimize(available,budget,formations,objective,locked,excluded,method,limit,owned)
                    context=None
                st.session_state["v2_result"]=(scenario,result,context)
        except (ValueError,RuntimeError) as exc:
            st.error(str(exc))
    saved=st.session_state.get("v2_result")
    route_slot.html(route_guide(page,2 if saved and saved[0]==scenario else (1 if current and page=="Mi equipo" else 0)))
    if blocked:
        st.html(empty_note("Revisa tu plantilla antes de continuar", "Resuelve los avisos de jugadores sin datos o suplentes protegidos para activar el cálculo."))
    elif not saved or saved[0]!=scenario:
        st.html(empty_note("Todo listo para calcular" if not saved else "Configuración modificada",
                           "Pulsa "+action+" para obtener el resultado de estas condiciones. El cálculo no se ejecuta al cambiar los controles."))
    if saved and saved[0]==scenario:
        show_lineup(saved[1],objective,budget,saved[2])
        if transfer and saved[1][0] is not None:
            winner=saved[1][0]
            current_ids={p.id for p in current}
            options={p.id:p for p in winner.players if p.id not in current_ids and p.id not in locked}
            if options:
                with st.expander("Plan B: si un fichaje no está disponible"):
                    unavailable=st.selectbox("Fichaje que no puedes realizar",list(options),
                                             format_func=lambda i:label(options[i]),key="plan_b_"+str(winner.score)+str(tuple(options)))
                    alt_key=(scenario,unavailable)
                    if st.button("Calcular alternativa"):
                        with st.spinner("Buscando alternativa…"):
                            alternative=optimize_transfers(available,current,cash,formations,objective,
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
                            b.metric("Diferencia",f"{(other.score-winner.score)/100:+.2f} pts")
                            c.metric("Saldo final",euros(plan.cash_after))
                            st.caption("Óptimo certificado" if proven else "Mejor alternativa encontrada, sin garantía de optimalidad")
                            editorial_table([{"Acción":action,"Jugador":p.name,"Club":p.club,
                                "Precio (€)":prices.get(p.id,p.price)}
                                for action,group,prices in (("Vender",plan.sold,settings["sale_prices"]),("Comprar",plan.bought,settings["buy_prices"]))
                                for p in group],hide_index=True,width="stretch")
                            pitch(other,objective,"Once alternativo")


if __name__=="__main__":
    main()
