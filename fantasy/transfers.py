"""Planificación de fichajes y ventas a valor de mercado, sin ejecutar operaciones."""
from dataclasses import dataclass, replace
from time import perf_counter

from fantasy.catalog import Footballer
from fantasy.optimizer import optimize


@dataclass(frozen=True)
class TransferPlan:
    retained: tuple[Footballer,...]
    sold: tuple[Footballer,...]
    bought: tuple[Footballer,...]
    cash_before: int
    sales: int
    purchases: int
    cash_after: int
    reserves: tuple[Footballer,...] = ()


def _index(players):
    lookup={p.id:p for p in players}
    if len(lookup)!=len(players):
        raise ValueError("La plantilla contiene jugadores repetidos.")
    if any(not isinstance(p.price,int) or isinstance(p.price,bool) or p.price<=0 for p in players):
        raise ValueError("Los valores de mercado deben ser euros enteros positivos.")
    return lookup


def transfer_budget(current,cash):
    if not isinstance(cash,int) or isinstance(cash,bool) or cash<0:
        raise ValueError("El saldo debe ser un importe no negativo en euros.")
    current=tuple(current)
    _index(current)
    return cash+sum(p.price for p in current)


def _prices(overrides, allowed):
    values=dict(overrides or {})
    if not values.keys()<=allowed or any(type(v) is not int or not 1<=v<=10**12 for v in values.values()):
        raise ValueError("Precios personalizados inválidos.")
    return values


def build_transfer_plan(current,final,cash,*,reserves=(),sale_prices=None,buy_prices=None,max_sales=None):
    """The final squad contains the starting eleven plus explicitly protected reserves."""
    current,final=tuple(current),tuple(final)
    transfer_budget(current,cash)
    old,new=_index(current),_index(final)
    reserve_ids=set(reserves)
    if not reserve_ids<=old.keys() or reserve_ids & new.keys():
        raise ValueError("Los suplentes protegidos deben estar en la plantilla inicial y fuera del once.")
    if len(final)!=11:
        raise ValueError("El destino debe ser un once de once jugadores distintos.")
    if any(old[i].price!=new[i].price for i in old.keys() & new.keys()):
        raise ValueError("Los precios deben proceder de la misma instantánea.")
    sale=_prices(sale_prices,old.keys())
    # Other valid purchase overrides may belong to unselected candidates.
    buy=_prices(buy_prices,set((buy_prices or {}).keys()))
    kept=tuple(p for p in final if p.id in old)
    bench=tuple(p for p in current if p.id in reserve_ids)
    sold=tuple(p for p in current if p.id not in new and p.id not in reserve_ids)
    bought=tuple(p for p in final if p.id not in old)
    sales=sum(sale.get(p.id,p.price) for p in sold)
    purchases=sum(buy.get(p.id,p.price) for p in bought)
    balance=cash+sales-purchases
    if balance<0 or (max_sales is not None and len(sold)>max_sales):
        raise ValueError("La operación no cumple las restricciones de saldo o ventas.")
    return TransferPlan(kept,sold,bought,cash,sales,purchases,balance,bench)


def optimize_transfers(players,current,cash,formations,objective="Estimación",
                       locked=(),excluded=(),method="Branch and Bound",limit=3.,keep_all=False,
                       *,reserves=(),sale_prices=None,buy_prices=None,max_sales=None):
    """Optimize exact net financing, optional retained count and protected reserves.

    For a retained starter its optimization cost is the forgone sale price.
    For an external starter it is the proposed purchase price. Protected
    reserves never supply sale proceeds. The returned players keep market prices.
    """
    from math import isfinite
    from fantasy.optimizer import FORMATIONS, METHODS
    from fantasy.constrained import solve_retention
    started=perf_counter()
    players,current=tuple(players),tuple(current)
    transfer_budget(current,cash)
    lookup=_index(players)
    old=_index(current)
    if any(lookup[i].price!=old[i].price for i in lookup.keys() & old.keys()):
        raise ValueError("Actualiza los precios de la plantilla antes de optimizar.")
    if max_sales is not None and (type(max_sales) is not int or max_sales<0):
        raise ValueError("El máximo de ventas debe ser un entero no negativo.")
    if not isfinite(limit) or limit<0 or method not in METHODS:
        raise ValueError("Método o límite inválido.")
    formations=tuple(dict.fromkeys(formations))
    if not formations or any(f not in FORMATIONS for f in formations):
        raise ValueError("Formación inválida.")
    reserves=set(reserves)
    if not reserves<=old.keys() or reserves & set(locked):
        raise ValueError("Suplentes protegidos incompatibles con la alineación obligatoria.")
    sales=_prices(sale_prices,old.keys())
    buys=_prices(buy_prices,lookup.keys()-old.keys())
    if keep_all:
        if len(current)-len(reserves)>11:
            raise ValueError("Para conservarlos todos, selecciona los suplentes que quedarán fuera del once.")
        locked=tuple(set(locked)|(old.keys()-reserves))
    if not set(locked)<=lookup.keys():
        raise ValueError("Un jugador obligatorio no está en los candidatos permitidos.")
    budget=cash+sum(sales.get(p.id,p.price) for p in current if p.id not in reserves)
    candidates=tuple(replace(p,price=sales.get(p.id,p.price) if p.id in old else buys.get(p.id,p.price))
                     for p in players if p.id not in reserves)
    excluded=tuple(set(excluded)-reserves)
    retained=old.keys()-reserves
    minimum=0 if max_sales is None else max(0,len(retained)-max_sales)
    # First try the unconstrained optimum; if it respects the cap it also
    # solves the constrained problem. Otherwise use the count-aware Pareto DP.
    result=optimize(candidates,budget,formations,objective,locked,excluded,method,limit*0.4 if minimum else limit)
    needs_retention = bool(minimum and any(
        r.status != "infeasible" and (not r.players or sum(p.id in retained for p in r.players) < minimum)
        for r in result[2]
    ))
    if needs_retention:
        remaining=max(0.,limit-(perf_counter()-started))
        result=solve_retention(candidates,budget,formations,objective,locked,excluded,retained,minimum,remaining,result[2])
    for row in result[2]:
        row.retention_fallback = needs_retention
        if row.players:
            row.players=tuple(lookup[p.id] for p in row.players)
            row.cost=sum(p.price for p in row.players)
            build_transfer_plan(current,row.players,cash,reserves=reserves,sale_prices=sales,buy_prices=buys,max_sales=max_sales)
    return result[0],result[1],result[2],perf_counter()-started
