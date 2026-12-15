"""Independent regressions for advanced squad optimization and persistence."""
from itertools import combinations, product
from pathlib import Path
import random

import pytest

from fantasy.catalog import Footballer
from fantasy.optimizer import FORMATIONS, score
from fantasy.transfers import optimize_transfers, build_transfer_plan
from fantasy.squad import encode_squad, decode_squad, read_squad, write_squad
from fantasy.forecast import validate_recent
from algorithms import brute_force
from models import Player, Problem

F=("4-3-3",)


def market(seed):
    rng=random.Random(seed)
    current=[]
    players=[]
    for pos,q in FORMATIONS[F[0]].items():
        for i in range(q+2):
            p=Footballer(len(players)+1,f"Prueba {len(players)}","Club",pos,
                        rng.randint(1,12)*1_000_003,rng.randint(-5,15),rng.randint(-300,1400),(),"ok")
            players.append(p)
            if i<q:
                current.append(p)
    return tuple(players),tuple(current)


@pytest.mark.parametrize("seed",range(16))
def test_retention_and_custom_prices_against_exhaustive(seed):
    players,current=market(seed)
    old={p.id for p in current}
    sales={current[0].id:current[0].price+2_000_001}
    external=next(p for p in players if p.id not in old)
    purchases={external.id:max(1,external.price-1_000_001)}
    cash=3_000_000
    max_sales=seed%4
    groups=[list(combinations([p for p in players if p.position==pos],q))
            for pos,q in FORMATIONS[F[0]].items()]
    expected=None
    for parts in product(*groups):
        team=tuple(p for part in parts for p in part)
        ids={p.id for p in team}
        sold=[p for p in current if p.id not in ids]
        bought=[p for p in team if p.id not in old]
        balance=cash+sum(sales.get(p.id,p.price) for p in sold)-sum(purchases.get(p.id,p.price) for p in bought)
        if len(sold)<=max_sales and balance>=0:
            value=sum(score(p,"Media") for p in team)
            expected=value if expected is None else max(expected,value)
    winner,certified,rows,_=optimize_transfers(players,current,cash,F,"Media",limit=10,
                    max_sales=max_sales,sale_prices=sales,buy_prices=purchases)
    assert winner is not None and certified and winner.score==expected
    plan=build_transfer_plan(current,winner.players,cash,max_sales=max_sales,sale_prices=sales,buy_prices=purchases)
    assert plan.cash_after>=0 and len(plan.sold)<=max_sales
    assert winner.cost==sum(p.price for p in winner.players)


def test_reserves_and_no_sales():
    players,current=market(1)
    extra=next(p for p in players if p.id not in {q.id for q in current})
    current=(*current,extra)
    winner,certified,_,_=optimize_transfers(players,current,0,F,"Media",
                                reserves=(extra.id,),max_sales=0,keep_all=True)
    assert certified and winner is not None
    plan=build_transfer_plan(current,winner.players,0,reserves=(extra.id,),max_sales=0)
    assert plan.reserves==(extra,) and not plan.sold and not plan.bought and plan.cash_after==0
    assert extra not in winner.players


def test_invalid_overrides():
    players,current=market(2)
    with pytest.raises(ValueError):
        optimize_transfers(players,current,0,F,sale_prices={current[0].id:0})
    with pytest.raises(ValueError):
        optimize_transfers(players,current,0,F,max_sales=-1)


def test_squad_roundtrip(tmp_path):
    path=tmp_path/"local"/"squad.json"
    assert read_squad(path) is None
    write_squad([1,4,19],1234567,path)
    saved=read_squad(path)
    assert saved.ids==(1,4,19) and saved.cash==1234567
    assert decode_squad(encode_squad(saved.ids,saved.cash))==saved
    with pytest.raises(ValueError):
        decode_squad(b'{"version":1,"ids":[1,1],"cash":0}')
    assert read_squad(path)==saved


def test_temporal_validation_uses_past_only():
    p=Footballer(1,"A","C","POR",1,100,10000,((4,8),(3,4),(2,2),(1,0)),"ok")
    rows=validate_recent((p,))
    assert len(rows)==3 and all(r["Predicciones"]==2 for r in rows)
    assert score(p,"Forma reciente")==480
    assert validate_recent((Footballer(2,"B","C","POR",1,0,0,((5,1),(3,2),(1,4))),))==[]


def test_brute_only_enumerates_legal_position_counts():
    players=[Player(i+1,str(i),pos,"C",1,i) for i,pos in enumerate(["POR"]*3+["DEF"]*4+["MED"]*2+["DEL"]*2)]
    problem=Problem(players,4,{"POR":1,"DEF":2,"MED":1,"DEL":0})
    assert brute_force.combination_count(problem)==36
    r=brute_force.solve(problem)
    assert r.status=="optimal" and r.nodes_explored==36
