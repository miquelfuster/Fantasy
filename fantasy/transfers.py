"""Planificación de fichajes y ventas a valor de mercado, sin ejecutar operaciones."""
from dataclasses import dataclass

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


def build_transfer_plan(current,final,cash):
    """Cuadra la caja sin cobrar de nuevo los futbolistas que se conservan."""
    current,final=tuple(current),tuple(final)
    budget=transfer_budget(current,cash)
    old,new=_index(current),_index(final)
    if len(final)!=11:
        raise ValueError("El destino debe ser un once de once jugadores distintos.")
    if any(old[i].price!=new[i].price for i in old.keys() & new.keys()):
        raise ValueError("Los precios deben proceder de la misma instantánea.")
    kept=tuple(p for p in final if p.id in old)
    sold=tuple(p for p in current if p.id not in new)
    bought=tuple(p for p in final if p.id not in old)
    sales=sum(p.price for p in sold)
    purchases=sum(p.price for p in bought)
    balance=cash+sales-purchases
    if balance<0 or balance!=budget-sum(p.price for p in final):
        raise ValueError("La operación no cabe en el saldo disponible.")
    return TransferPlan(kept,sold,bought,cash,sales,purchases,balance)


def optimize_transfers(players,current,cash,formations,objective="Estimación",
                       locked=(),excluded=(),method="Branch and Bound",limit=3.,keep_all=False):
    """Maximiza puntos del once final, vendiendo los actuales no seleccionados.

    Equivalencia exacta: coste del once <= saldo + valor de la plantilla inicial.
    No se premia el dinero sobrante ni se exige gastar todo; solo se maximiza
    la puntuación. Las compras y ventas se valoran al precio de la instantánea.
    """
    players,current=tuple(players),tuple(current)
    budget=transfer_budget(current,cash)
    lookup=_index(players)
    old=_index(current)
    if any(lookup[i].price!=old[i].price for i in lookup.keys() & old.keys()):
        raise ValueError("Actualiza los precios de la plantilla antes de optimizar.")
    if keep_all:
        if len(current)>11:
            raise ValueError("Para conservarlos todos, la plantilla no puede superar once jugadores.")
        locked=tuple(set(locked)|old.keys())
        if not set(locked)<=lookup.keys():
            raise ValueError("Un jugador que quieres conservar no está en los candidatos permitidos.")
    result=optimize(players,budget,formations,objective,locked,excluded,method,limit)
    for row in result[2]:
        if row.players:
            build_transfer_plan(current,row.players,cash)
    return result
