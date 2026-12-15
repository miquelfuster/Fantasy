"""Regresiones independientes del presupuesto neto, transferencias y pantalla Mi equipo."""
from itertools import combinations, product
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from fantasy.catalog import Footballer, Catalogue
from fantasy.optimizer import optimize, FORMATIONS, score
from fantasy.transfers import transfer_budget, optimize_transfers, build_transfer_plan

ROOT=Path(__file__).resolve().parents[1]
F=("4-3-3",)


def market():
    """Fixture artificial, solo para tests: dos ventas financian al delantero estrella."""
    players=[]
    for pos,q in FORMATIONS[F[0]].items():
        for i in range(q):
            players.append(Footballer(len(players)+1,f"Prueba {pos} {i}","Club de prueba",
                                      pos,10_000_000,1,100,(),"ok"))
    current=tuple(players)
    cheap=Footballer(50,"Defensa barato","Club de prueba","DEF",1_000_000,0,0,(),"ok")
    star=Footballer(51,"Delantero estrella","Club de prueba","DEL",19_000_000,100,10000,(),"ok")
    return (*current,cheap,star),current


def independent_best(players,budget):
    groups=[list(combinations([p for p in players if p.position==pos],q))
            for pos,q in FORMATIONS[F[0]].items()]
    teams=[tuple(p for group in combination for p in group) for combination in product(*groups)]
    return max(sum(score(p,"Media") for p in team) for team in teams
               if sum(p.price for p in team)<=budget)


@pytest.mark.parametrize("method",["Branch and Bound","Programación dinámica"])
def test_sell_and_buy_to_zero(method):
    players,current=market()
    result=optimize_transfers(players,current,0,F,"Media",method=method)
    winner,certified,_,_=result
    plan=build_transfer_plan(current,winner.players,0)
    assert certified and winner.score==independent_best(players,transfer_budget(current,0))
    assert {p.id for p in plan.bought}=={50,51}
    assert len(plan.sold)==2 and len(plan.retained)==9
    assert plan.purchases==plan.sales==20_000_000
    assert plan.cash_after==0
    assert winner.score>sum(score(p,"Media") for p in current)


def test_complete_without_selling():
    players,current=market()
    current=current[:-1]
    winner,certified,_,_=optimize_transfers(players,current,10_000_000,F,"Media",keep_all=True)
    plan=build_transfer_plan(current,winner.players,10_000_000)
    assert certified and not plan.sold and len(plan.retained)==10
    assert len(plan.bought)==1 and plan.cash_after==0
    assert optimize_transfers(players,current,0,F,"Media",keep_all=True)[0] is None
    with pytest.raises(ValueError):
        optimize_transfers(players,players,100_000_000,F,"Media",keep_all=True)


def test_extra_bench_player_can_be_sold_and_filtered_player_is_not_lost():
    players,current=market()
    extra=Footballer(52,"Suplente","Club de prueba","POR",7_000_000,-2,-200,(),"ok")
    current=(*current,extra)
    winner,certified,_,_=optimize_transfers(players,current,0,F,"Media")
    plan=build_transfer_plan(current,winner.players,0)
    assert certified and extra in plan.sold
    assert len(winner.players)==11
    assert plan.cash_after==sum(p.price for p in plan.sold)-sum(p.price for p in plan.bought)


def test_unrestricted_maximizes_points_not_price():
    players,current=market()
    winner,certified,_,_=optimize(players,None,F,"Media",locked=(51,),excluded=(50,))
    assert certified and winner.score==11000
    assert winner.cost==119_000_000
    assert 51 in {p.id for p in winner.players}
    assert 50 not in {p.id for p in winner.players}
    assert optimize(players,None,F,"Media",excluded=tuple(p.id for p in players if p.position=="POR"))[0] is None


def test_transfer_validation():
    players,current=market()
    with pytest.raises(ValueError):
        transfer_budget(current,-1)
    with pytest.raises(ValueError):
        transfer_budget((*current,current[0]),0)
    with pytest.raises(ValueError):
        build_transfer_plan(current,current[:-1],0)
    expensive=optimize(players,None,F,"Media")[0]
    with pytest.raises(ValueError):
        build_transfer_plan(current,expensive.players,0)


def test_team_workflow_and_persistence_across_pages():
    players,current=market()
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30)
    app.session_state["real_catalogue"]=Catalogue(players,"Datos de prueba (no reales)","No aplicable")
    app.session_state["squad_ids"]=[p.id for p in current]
    app.run()
    next(b for b in app.button if b.label=="Mi equipo").click().run()
    assert not app.exception
    assert len(next(m for m in app.multiselect if m.label=="Jugadores de mi plantilla").value)==11
    next(s for s in app.selectbox if s.label=="Formación").select("4-3-3").run()
    next(b for b in app.button if b.label=="Optimizar mi equipo").click().run(timeout=35)
    assert not app.exception
    result=app.session_state["v2_result"][1]
    winner=result[0]
    assert {50,51}<={p.id for p in winner.players}
    assert any(m.label=="Saldo final" and m.value=="0 €" for m in app.metric)
    next(b for b in app.button if b.label=="Mercado").click().run()
    next(b for b in app.button if b.label=="Mi equipo").click().run()
    assert not app.exception
    assert len(next(m for m in app.multiselect if m.label=="Jugadores de mi plantilla").value)==11
