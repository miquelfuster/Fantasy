"""Adaptador de lectura pública, importación local y datos con procedencia."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError
from urllib.parse import urlencode
import json

BASE = "https://fantasy-api.llt-services.com/api"
CACHE = Path(__file__).resolve().parents[1] / ".fantasy-cache" / "market.json"
POSITION_MAP = {1:"POR", 2:"DEF", 3:"MED", 4:"DEL"}
MAX_BYTES = 16_000_000


@dataclass(frozen=True)
class Footballer:
    id: int
    name: str
    club: str
    position: str
    price: int  # euros exactos
    points: int | None
    average: int | None  # centésimas de punto
    recent: tuple[tuple[int,int], ...] = ()
    status: str = "desconocido"
    opponent: str | None = None
    venue: str | None = None

    def projection(self):
        """Estimación transparente: 60% media, 40% últimas 5 jornadas disponibles."""
        if self.average is None:
            return None
        if not self.recent:
            return self.average
        recent = Decimal(sum(p for _,p in self.recent)) * 100 / len(self.recent)
        return int((Decimal(self.average)*Decimal(".6") + recent*Decimal(".4")).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Catalogue:
    players: tuple[Footballer, ...]
    source: str
    captured_at: str
    omitted: int = 0
    week: int | None = None


def _integer(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("entero ausente")
    d = Decimal(str(value))
    if not d.is_finite() or d != d.to_integral_value() or abs(d)>10**12:
        raise ValueError("entero inválido")
    return int(d)


def _optional_int(value):
    try:
        return _integer(value)
    except (ValueError, InvalidOperation, TypeError):
        return None


def _average(value):
    try:
        if isinstance(value,bool) or value is None:
            return None
        d = Decimal(str(value))
        if not d.is_finite() or abs(d)>100_000:
            return None
        return int((d*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _entries(payload, keys):
    if isinstance(payload,list):
        return payload
    if isinstance(payload,dict):
        for key in keys:
            if isinstance(payload.get(key),list):
                return payload[key]
        if isinstance(payload.get("data"),(list,dict)):
            return _entries(payload["data"], keys)
    raise ValueError("La fuente ha cambiado de formato o no contiene un catálogo.")


def parse_catalog(payload, teams=None, source="LaLiga Fantasy · lectura pública", captured_at=None,
                  calendar=None, week=None):
    """No sustituye campos ausentes por puntos o precios inventados."""
    lookup = {}
    if teams is not None:
        for team in _entries(teams, ("teams","elements")):
            if isinstance(team,dict) and team.get("id") is not None and team.get("name"):
                lookup[str(team["id"])] = str(team["name"])
    fixtures={}
    if calendar is not None:
        try:
            for match in _entries(calendar, ("matches","elements")):
                if not isinstance(match,dict):
                    continue
                home=match.get("local") or {}
                away=match.get("visitor") or {}
                if not isinstance(home,dict) or not isinstance(away,dict):
                    continue
                hid=str(match.get("localId",home.get("id")))
                aid=str(match.get("visitorId",away.get("id")))
                hn=home.get("name") or lookup.get(hid)
                an=away.get("name") or lookup.get(aid)
                if hn and an and hid!=aid:
                    fixtures[hid]=(an,"Casa")
                    fixtures[aid]=(hn,"Fuera")
                    fixtures[hn]=(an,"Casa")
                    fixtures[an]=(hn,"Fuera")
        except ValueError:
            pass  # El calendario es complementario; nunca inventar rivales.
    result = {}
    omitted = 0
    for entry in _entries(payload, ("players","elements")):
        try:
            if not isinstance(entry,dict):
                raise ValueError()
            p = entry.get("playerMaster",entry)
            if not isinstance(p,dict):
                raise ValueError()
            pos = POSITION_MAP.get(_integer(p.get("positionId")))
            if pos is None:  # no incluir entrenadores
                omitted += 1
                continue
            pid = _integer(p.get("id"))
            price = _integer(p.get("marketValue"))
            name = p.get("nickname") or p.get("name")
            team = p.get("team") or {}
            if not isinstance(team,dict):
                team = {"id":team}
            club = team.get("name") or lookup.get(str(team.get("id",p.get("teamId"))))
            if pid<=0 or price<=0 or not isinstance(name,str) or not name.strip() or not isinstance(club,str) or not club.strip():
                raise ValueError()
            points = _optional_int(p.get("points"))
            average = _average(p.get("averagePoints"))
            if points is None and average is None:
                # Jugador real, pero no se puede optimizar sin puntuación.
                pass
            recent = {}
            for stat in p.get("lastStats") or []:
                if isinstance(stat,dict):
                    week = _optional_int(stat.get("weekNumber"))
                    value = _optional_int(stat.get("totalPoints",stat.get("points",stat.get("weekPoints"))))
                    if week is not None and 1<=week<=38 and value is not None:
                        recent[week]=value
            rival,venue=fixtures.get(str(team.get("id",p.get("teamId"))),
                                      fixtures.get(club,(None,None)))
            record = Footballer(pid,name.strip(),club.strip(),pos,price,points,average,
                                tuple(sorted(recent.items(),reverse=True)[:5]),
                                str(p.get("playerStatus") or "desconocido"),rival,venue)
            if pid in result and result[pid]!=record:
                raise RuntimeError("La fuente contiene identificadores duplicados incompatibles.")
            result[pid]=record
        except (ValueError, InvalidOperation, TypeError, AttributeError):
            omitted+=1
    if not result:
        raise ValueError("No hay jugadores con identidad, club, posición y precio válidos.")
    return Catalogue(tuple(sorted(result.values(),key=lambda p:p.id)),source,
                     captured_at or datetime.now(timezone.utc).isoformat(),omitted,week)


def _get(path, **params):
    request = Request(BASE+path+"?"+urlencode({"x-lang":"es",**params}), headers={
        "Accept":"application/json","x-lang":"es","User-Agent":"FantasyOptimizer/2.0 (academic read-only)"})
    with urlopen(request,timeout=10) as response:
        raw = response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Respuesta demasiado grande.")
    return json.loads(raw)


def fetch_catalog(cache=CACHE):
    """Consulta explícita, sin credenciales ni operaciones sobre cuentas."""
    try:
        payload = _get("/v1/competition/1/players")
        try:
            teams = _get("/v3/teams-master")
        except (URLError, OSError, ValueError):
            teams = None
        calendar=None
        week=None
        try:
            current=_get("/v1/competition/1/week/current")
            week=_optional_int(current.get("weekNumber"))
            next_week=_optional_int(current.get("nextWeek"))
            # Si se juega la jornada actual, interesa preparar la siguiente.
            if current.get("isLive") is True and next_week is not None:
                week=next_week
            if week is not None and 1<=week<=38:
                calendar=_get("/v1/competition/1/calendar",weekNumber=week)
            else:
                week=None
        except (URLError,OSError,ValueError,TypeError,AttributeError):
            calendar=None
        catalog = parse_catalog(payload,teams,calendar=calendar,week=week)
    except (URLError,OSError,ValueError,RuntimeError) as exc:
        raise ValueError(f"No se pudo cargar el catálogo de LaLiga Fantasy: {exc}") from exc
    # Nunca reemplazar una instantánea completa por una respuesta parcial inesperada.
    if len(catalog.players)<200 or len({p.club for p in catalog.players})<10:
        raise ValueError("Respuesta incompleta: menos de 200 jugadores o 10 clubes. Se conserva la copia anterior.")
    if not any(p.points is not None or p.average is not None for p in catalog.players):
        raise ValueError("La fuente no proporcionó puntuaciones de la temporada.")
    if cache is not None:
        cache.parent.mkdir(parents=True,exist_ok=True)
        tmp = cache.with_suffix(".tmp")
        tmp.write_text(json.dumps({"captured_at":catalog.captured_at,"players":payload,"teams":teams,"calendar":calendar,"week":week},
                                  ensure_ascii=False),encoding="utf-8")
        tmp.replace(cache)
    return catalog


def load_cache(cache=CACHE):
    if not cache.is_file():
        return None
    data = json.loads(cache.read_text(encoding="utf-8"))
    return parse_catalog(data["players"],data.get("teams"),captured_at=data["captured_at"],
                         calendar=data.get("calendar"),week=data.get("week"))


def import_json(raw):
    if len(raw)>MAX_BYTES:
        raise ValueError("Archivo demasiado grande.")
    data=json.loads(raw)
    if isinstance(data,dict) and "captured_at" in data and "players" in data:
        return parse_catalog(data["players"],data.get("teams"),source="Archivo importado · procedencia declarada",
                             captured_at=str(data["captured_at"]),calendar=data.get("calendar"),week=data.get("week"))
    return parse_catalog(data,source="Archivo importado · fecha de datos no verificada",
                         captured_at="No indicada")
