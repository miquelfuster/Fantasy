"""Regresiones v2: datos, precios reales exactos, restricciones y Pareto."""
from pathlib import Path
from itertools import combinations
import random

import pytest
from streamlit.testing.v1 import AppTest
from fantasy.catalog import Catalogue, parse_catalog, Footballer, import_json
from fantasy.optimizer import FORMATIONS, optimize, score
from algorithms import pareto, brute_force
from models import POSITIONS, Player, Problem, validate_solution

ROOT=Path(__file__).resolve().parents[1]


def fixture():
    rng=random.Random(42)
    players=[]
    for pos in POSITIONS:
        for i in range(7):
            players.append(Footballer(len(players)+1,f"Prueba {pos} {i}","Club de prueba",pos,
                              rng.randint(1,10)*1_000_000+i,rng.randint(-5,40),rng.randint(-200,800),(),"ok"))
    return tuple(players)


def test_parser_exact_prices_negative_points_and_recent():
    p={"id":"7","nickname":"Jugador de prueba","positionId":"3","teamId":"9","marketValue":"12345678",
       "points":-2,"averagePoints":-0.25,"lastStats":[{"weekNumber":3,"totalPoints":5},
       {"weekNumber":2,"totalPoints":-1}],"playerStatus":"ok"}
    c=parse_catalog({"elements":[p,{"positionId":5},dict(p,id=8,points=None,averagePoints=None)]},
                    [{"id":"9","name":"Club de prueba"}])
    assert c.omitted==1 and len(c.players)==2
    a,b=c.players
    assert a.price==12345678 and a.points==-2 and a.average==-25
    assert a.projection()==65
    assert b.average is None and b.points is None and b.projection() is None


def test_import_missing_format_and_duplicate():
    with pytest.raises(ValueError):
        import_json(b'{"message":"Unauthorized"}')
    p={"id":1,"name":"A","positionId":1,"team":{"name":"T"},"marketValue":1000,"points":4}
    with pytest.raises(RuntimeError):
        parse_catalog([p,dict(p,marketValue=2000)])


@pytest.mark.parametrize("seed",range(25))
def test_pareto_exact_independent(seed):
    rng=random.Random(seed)
    players=[Player(i+1,str(i),pos,"C",rng.randint(1,30)*100003,rng.randint(0,30))
             for i,pos in enumerate(POSITIONS*3)]
    p=Problem(players,rng.randint(10,65)*100003,{pos:1 for pos in POSITIONS})
    expected=brute_force.solve(p)
    actual=pareto.solve(p)
    assert actual.status==expected.status
    assert actual.total_points==expected.total_points
    if actual.players is not None:
        assert actual.upper_bound==expected.total_points
        assert validate_solution(p,actual.players)


@pytest.mark.parametrize("method",["Branch and Bound","Programación dinámica"])
def test_locked_excluded_exact_price_and_negative(method):
    players=fixture()
    q=FORMATIONS["4-3-3"]
    # Independent exhaustive enumeration by position on a small reduced catalogue.
    groups=[[p for p in players if p.position==pos][:n+1] for pos,n in q.items()]
    players=tuple(p for group in groups for p in group)
    locked=groups[0][0].id
    excluded=groups[1][0].id
    from itertools import product
    combos=[list(combinations(g,q[pos])) for g,pos in zip(groups,POSITIONS)]
    eligible=[tuple(p for group in parts for p in group) for parts in product(*combos)]
    eligible=[t for t in eligible if locked in {p.id for p in t} and excluded not in {p.id for p in t}]
    budget=min(sum(p.price for p in t) for t in eligible)+5_000_003
    best=max(sum(score(p,"Media") for p in t) for t in eligible if sum(p.price for p in t)<=budget)
    winner,certified,_,_=optimize(players,budget,("4-3-3",),"Media",(locked,),(excluded,),method,5)
    assert certified and winner.score==best and winner.cost<=budget
    assert locked in {p.id for p in winner.players} and excluded not in {p.id for p in winner.players}


def test_auto_owned_and_zero_budget():
    players=fixture()
    winner,certified,rows,_=optimize(players,0,FORMATIONS,"Histórico",owned=True)
    assert certified and len(rows)==7 and len(winner.players)==11
    expected=max(sum(sum(sorted((p.points for p in players if p.position==pos),reverse=True)[:q])
                     for pos,q in quotas.items()) for quotas in FORMATIONS.values())*100
    assert winner.score==expected
    winner,certified,rows,_=optimize(players,0,FORMATIONS,"Histórico")
    assert winner is None and all(r.status=="infeasible" for r in rows)


def test_all_locked_and_timeout():
    players=fixture()
    q=FORMATIONS["4-3-3"]
    fixed=tuple(p.id for pos,n in q.items() for p in [x for x in players if x.position==pos][:n])
    winner,certified,_,_=optimize(players,10**9,("4-3-3",),"Histórico",fixed,limit=0)
    assert certified and set(fixed)=={p.id for p in winner.players}
    winner,certified,_,_=optimize(players,10**9,("4-3-3",),"Histórico",limit=0)
    assert winner and len(winner.players)==11
    assert winner.upper>=winner.score


def app_fixture():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30)
    app.session_state["real_catalogue"]=Catalogue(fixture(),"Datos de prueba (no reales)","No aplicable")
    app.run()
    assert not app.exception
    assert not app.radio
    assert not any("Demostración sintética" in str(x.value) for x in app.markdown)
    return app


def test_new_app_live_only():
    app=app_fixture()
    next(b for b in app.button if b.label=="Calcular mejor once").click().run(timeout=35)
    assert not app.exception
    winner,certified,rows,_=app.session_state["v2_result"][1]
    assert len(winner.players)==11 and winner.cost<=100_000_000 and len(rows)==7
    next(b for b in app.button if b.label=="Jugadores").click().run()
    assert not app.exception


def test_calendar_matches_teams_and_absence():
    payload=[{"id":1,"name":"A","positionId":1,"teamId":10,"marketValue":123,"points":1},
             {"id":2,"name":"B","positionId":2,"teamId":20,"marketValue":456,"points":2}]
    teams=[{"id":10,"name":"Local"},{"id":20,"name":"Visitante"}]
    c=parse_catalog(payload,teams,calendar={"matches":[{"localId":10,"visitorId":20}]},week=17)
    assert c.week==17 and c.players[0].opponent=="Visitante" and c.players[0].venue=="Casa"
    assert c.players[1].opponent=="Local" and c.players[1].venue=="Fuera"
    assert parse_catalog(payload,teams).players[0].opponent is None


def test_five_method_comparator():
    app=app_fixture()
    next(b for b in app.button if b.label=="Análisis algorítmico").click().run()
    next(b for b in app.button if b.label=="Comparar cinco algoritmos").click().run(timeout=35)
    assert not app.exception
    values=app.session_state["five_methods"][1]
    assert len(values)==5 and values["Branch and Bound"][0].score is not None


def test_unlimited_ui():
    app=app_fixture()
    next(c for c in app.checkbox if c.label=="Sin límite salarial").check().run()
    assert not app.exception
    next(b for b in app.button if b.label=="Calcular mejor once").click().run()
    assert not app.exception
    winner,certified,rows,_=app.session_state["v2_result"][1]
    expected=optimize(fixture(),None,FORMATIONS,"Estimación")[0]
    assert certified and winner.score==expected.score
    assert not any(n.label=="Presupuesto (M€)" for n in app.number_input)
