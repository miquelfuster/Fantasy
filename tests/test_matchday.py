"""Practice scenarios and laboratory UI regressions."""
from collections import Counter
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from fantasy.catalog import Catalogue, Footballer
from fantasy.optimizer import FORMATIONS, optimize
from fantasy.scenarios import random_squad, balanced_sample, legal_combinations, budget_for_experiment
from fantasy.lab import compare, summarize
from fantasy.transfers import optimize_transfers, build_transfer_plan

ROOT=Path(__file__).resolve().parents[1]

def players():
    return tuple(Footballer(i+1,f"Prueba {i}","Club",pos,(i+1)*100_003,
                            i,i*100,(),"ok")
                 for i,pos in enumerate(["POR","DEF","MED","DEL"]*8))

@pytest.mark.parametrize("seed",range(12))
def test_random_legal_squad(seed):
    p=players()
    a=random_squad(p,"Media",seed)
    assert a==random_squad(p,"Media",seed)
    assert len({x.id for x in a.players})==11
    assert set(a.players)<=set(p)
    assert Counter(x.position for x in a.players)==FORMATIONS[a.formation]
    assert 5_000_000<=a.cash<=35_000_000
    winner,cert,_,_=optimize_transfers(p,a.players,a.cash,FORMATIONS,"Media")
    assert winner is not None
    assert build_transfer_plan(a.players,winner.players,a.cash).cash_after>=0

def test_sample_and_lab():
    p=players()
    f="4-3-3"
    a=balanced_sample(p,f,"Media",15)
    b=balanced_sample(p,f,"Media",20)
    assert len(a)==15 and len(b)==20 and set(a)<=set(b)
    assert legal_combinations(a,f)==2*5*4*4
    budget=budget_for_experiment(a,f,"Media")
    result=compare(a,budget,f,"Media",3)
    assert len(result)==5
    summary=summarize(result)
    assert not summary["conflict"]
    assert summary["optimum"] is not None

def test_no_eligible_players():
    with pytest.raises(ValueError):
        random_squad((),"Media",42)
    assert budget_for_experiment((),"4-3-3","Media") is None

def test_practice_ui_restore_and_market():
    p=players()
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30)
    app.session_state["real_catalogue"]=Catalogue(p,"Datos de prueba (no reales)","No aplicable")
    original=[x.id for x in p[:4]]
    app.session_state["squad_ids"]=original
    app.session_state["squad_cash"]=12.
    app.run()
    assert not app.exception
    assert not any(b.label=="Jugadores" for b in app.button)
    next(b for b in app.button if b.label=="Mi equipo").click().run()
    next(b for b in app.selectbox if b.label=="Formación").select("5-3-2").run()
    next(b for b in app.checkbox if b.label=="Limitar número de ventas").check().run()
    next(b for b in app.button if b.label=="Generar equipo aleatorio").click().run()
    assert not app.exception
    assert len(app.session_state["squad_ids"])==11
    assert 5<=app.session_state["squad_cash"]<=35
    next(b for b in app.button if b.label=="Optimizar mi equipo").click().run()
    assert not app.exception and app.session_state["v2_result"][1][0] is not None
    next(b for b in app.button if b.label=="Volver a mi plantilla anterior").click().run()
    assert not app.exception and app.session_state["squad_ids"]==original
    assert app.session_state["owned_formation"]=="5-3-2"
    assert app.session_state["limit_squad_sales"]
    assert app.session_state["squad_cash"]==12.
    next(b for b in app.button if b.label=="Mercado").click().run()
    assert not app.exception
    next(t for t in app.text_input if t.label=="Buscar por jugador o club").set_value("imposible").run()
    assert not app.exception

def test_new_lab_ui():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30)
    app.session_state["real_catalogue"]=Catalogue(players(),"Datos de prueba (no reales)","No aplicable")
    app.run()
    next(b for b in app.button if b.label=="Análisis algorítmico").click().run()
    next(b for b in app.button if b.label=="Comparar cinco algoritmos").click().run()
    assert not app.exception
    result=app.session_state["five_methods"][1]
    assert len(result)==5 and summarize(result)["optimum"] is not None


def test_practice_market_copy_and_restore():
    p = players()
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=30)
    app.session_state["real_catalogue"] = Catalogue(p, "Prueba", "Hoy")
    app.session_state["squad_ids"] = [p[0].id]
    app.session_state["squad_cash"] = 1.25
    app.run()
    def click(label):
        next(b for b in app.button if b.label == label).click().run()
        assert not app.exception
    click("Mercado")
    next(m for m in app.multiselect if m.label.startswith("Comparar fichajes")).set_value([p[1].id]).run()
    click("Añadir a mi plantilla de simulación")
    click("Mi equipo")
    assert app.session_state["squad_ids"] == [p[0].id, p[1].id]
    click("Generar equipo aleatorio")
    click("Volver a mi plantilla anterior")
    assert app.session_state["squad_ids"] == [p[0].id]
    assert app.session_state["squad_cash"] == 1.25


@pytest.mark.parametrize("seed", [4, 17, 91])
def test_practice_cap(seed):
    p = players()
    cap = 22_000_000
    trial = random_squad(p, "Media", seed, squad_cap=cap, cash_range=(0, 0))
    assert trial.cash == 0 and sum(x.price for x in trial.players) <= cap
    assert len({x.id for x in trial.players}) == 11
    assert Counter(x.position for x in trial.players) == FORMATIONS[trial.formation]
    with pytest.raises(ValueError):
        random_squad(p, "Media", seed, squad_cap=1)
