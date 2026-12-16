"""Comprobaciones de usabilidad independientes del motor de optimización."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from fantasy.catalog import Catalogue, Footballer
from fantasy.optimizer import Lineup
from fantasy.transfers import TransferPlan
from ui.ux import route_guide, transfer_overview, active_filters, lab_takeaway, scenario_ticket

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return tuple(Footballer(i+1, f"Prueba {i}", "Club", pos, (i+1)*100_003,
                            i, i*100, (), "ok")
                 for i,pos in enumerate(["POR","DEF","MED","DEL"]*8))


def test_route_and_filters():
    assert 'aria-current="step"' not in route_guide("Mercado")
    assert route_guide("Mi equipo",2).count('aria-current="step"') == 1
    assert "is-past" in route_guide("Mi equipo",2)
    assert "&lt;script&gt;" in active_filters("<script>",[],[],[],None)
    assert "Todo el catálogo" in active_filters("",[],[],[],None)
    assert "1.000 €" in active_filters("",[],[],[],1000)


def test_overview_never_invents_improvement():
    p=fixture()[0]
    plan=TransferPlan((p,),(),(),0,0,0,0)
    before=Lineup("4-3-3","optimal",(),100,1,None,0)
    after=Lineup("4-3-3","feasible",(),0,1,None,0)
    assert "puntúa menos" in transfer_overview(plan,after,before)
    assert "0 €" in transfer_overview(plan,after,before)
    assert "Misma puntuación" in transfer_overview(plan,before,before)
    assert "no tiene un once comparable" in transfer_overview(plan,after,None)


def test_takeaway_respects_certificates():
    result={"Greedy":(Lineup("4-3-3","feasible",(),100,1,None,0),.1),
            "Branch and Bound":(Lineup("4-3-3","timeout",(),200,1,300,0),.2)}
    diagnosis={"conflict":False,"infeasible":False,"optimum":None}
    assert "No se ha demostrado el máximo" in lab_takeaway(result,diagnosis)
    assert "Límites alcanzados: 1" in lab_takeaway(result,diagnosis)
    assert "quedó a" not in lab_takeaway(result,diagnosis)
    diagnosis["optimum"]=200
    assert "1,00 puntos del óptimo" in lab_takeaway(result,diagnosis)
    diagnosis["conflict"]=True
    assert "resultados incompatibles" in lab_takeaway(result,diagnosis)
    assert "quedó a" not in lab_takeaway(result,diagnosis)


def test_market_reset_and_result_recalculation():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=45)
    app.session_state["real_catalogue"]=Catalogue(fixture(),"Datos de prueba (no reales)","No aplicable")
    app.run()
    def click(label):
        next(b for b in app.button if b.label==label).click().run(timeout=45)
        assert not app.exception
    click("Calcular mejor once")
    old=app.session_state["v2_result"]
    next(n for n in app.number_input if n.label=="Presupuesto (M€)").set_value(50.).run()
    assert not app.exception and app.session_state["v2_result"][0]==old[0]
    assert not any(m.label=="Puntuación del once" for m in app.metric)
    click("Calcular mejor once")
    assert app.session_state["v2_result"][0]!=old[0]
    click("Mercado")
    next(t for t in app.text_input if t.label=="Buscar por jugador o club").set_value("imposible").run()
    click("Limpiar filtros")
    assert next(t for t in app.text_input if t.label=="Buscar por jugador o club").value==""
    next(m for m in app.multiselect if m.label.startswith("Comparar fichajes")).set_value([1]).run()
    click("Añadir a mi plantilla de simulación")
    click("Abrir plantilla de simulación")
    assert app.session_state["active_page"]=="Mi equipo"
    assert app.session_state["squad_ids"]==[1]
