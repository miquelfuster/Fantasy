"""Private, explicitly enabled local squad storage and portable JSON."""
from dataclasses import dataclass
from pathlib import Path
import json
import os
import tempfile

PATH=Path(__file__).resolve().parents[1]/".fantasy-cache"/"squad.json"


@dataclass(frozen=True)
class SavedSquad:
    ids: tuple[int,...]
    cash: int


def decode_squad(raw):
    if len(raw)>100_000:
        raise ValueError("Archivo de plantilla demasiado grande.")
    try:
        data=json.loads(raw)
        if not isinstance(data,dict) or data.get("version")!=1:
            raise ValueError()
        ids=data["ids"]
        cash=data["cash"]
        if not isinstance(ids,list) or len(ids)>2000 or any(type(i) is not int or i<=0 for i in ids):
            raise ValueError()
        if len(set(ids))!=len(ids) or type(cash) is not int or not 0<=cash<=10_000_000_000:
            raise ValueError()
        return SavedSquad(tuple(ids),cash)
    except (ValueError,TypeError,KeyError,UnicodeError) as exc:
        raise ValueError("El archivo de plantilla no tiene un formato válido.") from exc


def encode_squad(ids,cash):
    raw=json.dumps({"version":1,"ids":list(ids),"cash":cash},ensure_ascii=False).encode("utf-8")
    decode_squad(raw)
    return raw


def read_squad(path=PATH):
    return decode_squad(path.read_bytes()) if path.is_file() else None


def write_squad(ids,cash,path=PATH):
    raw=encode_squad(ids,cash)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as handle:
        temp=Path(handle.name)
        try:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
