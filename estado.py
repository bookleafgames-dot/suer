"""Estado persistente de la simulación y registro de eventos (JSONL)."""
import datetime as dt
import json
import threading
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config
from .mundo import RAIZ

REGISTRO = RAIZ / "registro"
F_ESTADO = REGISTRO / "estado.json"
F_EVENTOS = REGISTRO / "eventos.jsonl"
_lock = threading.Lock()
TZ = ZoneInfo(config.ZONA)


def ahora():
    return dt.datetime.now(TZ)


def orden_bloques():
    return [b[0] for b in config.BLOQUES]


def momento(inicio, dia, bloque):
    """Fecha y hora local reales en que toca un bloque."""
    base = dt.date.fromisoformat(inicio) + dt.timedelta(days=dia - 1)
    for bid, hora, desfase in config.BLOQUES:
        if bid == bloque:
            h, m = map(int, hora.split(":"))
            fecha = base + dt.timedelta(days=desfase)
            return dt.datetime(fecha.year, fecha.month, fecha.day, h, m, tzinfo=TZ)
    raise KeyError(bloque)


def weekday(inicio, dia):
    return (dt.date.fromisoformat(inicio) + dt.timedelta(days=dia - 1)).weekday()


def hora(bloque):
    return dict((b[0], b[1]) for b in config.BLOQUES)[bloque]


def estado_inicial(mundo, inicio):
    agentes = {}
    for pid, p in mundo.personajes.items():
        agentes[pid] = {
            "lugar": p["casa"],
            "estado": dict(p["estado"]),
            "diario": [],
            "convicciones": [{"texto": c, "historial": []} for c in p["convicciones"]],
            "relaciones": {},
            "cuaderno": [],
            "leidos": [],
            "aprendido": [],
            "saberes": [],
            "plan": "",
            "sueno": "",
            "contar_sueno": None,
            "susurro": None,
            "ausente_hasta": None,
            "hoy": [],
            "accion": "",
            "pensamiento": "",
        }
    for r in mundo.relaciones_iniciales:
        hecho = f"{r['desde']}. Compartís: {r['comparten'].lower()}."
        agentes[r["a"]]["relaciones"][r["b"]] = {"hecho": hecho, "opinion": ""}
        agentes[r["b"]]["relaciones"][r["a"]] = {"hecho": hecho, "opinion": ""}
    return {
        "version": 1,
        "inicio": inicio,
        "hechos": [],
        "saltados": [],
        "coste": {},
        "agentes": agentes,
        "secundarios_activos": [s for s in mundo.secundarios if not mundo.secundarios[s].get("desde")],
        "desbloqueados": [],
        "lugares": {l: {"carga": 0} for l in mundo.lugares},
        "anomalias": 0,
        "correspondencias": [],
        "desacuerdos": [],
        "libro": [],
        "cuestion": mundo.calendario["cuestion_inicial"],
        "rotacion": 0,
        "noticias": {},
        "tiempo": {},
        "flags": {},
        "pares": {},
        "ultimo_susurro": None,
        "contador_eventos": 0,
    }


def cargar():
    if not F_ESTADO.exists():
        return None
    return json.loads(F_ESTADO.read_text(encoding="utf-8"))


def guardar(E):
    REGISTRO.mkdir(exist_ok=True)
    tmp = F_ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(E, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(F_ESTADO)


def reiniciar_registro():
    REGISTRO.mkdir(exist_ok=True)
    F_EVENTOS.write_text("", encoding="utf-8")
    # Los ensayos de una prueba anterior no deben pasar a la semana real
    carpeta = REGISTRO / "ensayos"
    if carpeta.is_dir():
        for f in carpeta.iterdir():
            if f.is_file() and f.suffix in (".json", ".docx"):
                f.unlink()


class Bitacora:
    """Escribe eventos en registro/eventos.jsonl."""

    def __init__(self, E):
        self.E = E

    def __call__(self, dia, bloque, tipo, **datos):
        with _lock:
            self.E["contador_eventos"] = self.E.get("contador_eventos", 0) + 1
            ev = {"n": self.E["contador_eventos"], "t": f"D{dia}-{bloque}", "dia": dia, "bloque": bloque,
                  "hora": hora(bloque), "tipo": tipo,
                  "real": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
            ev.update(datos)
            REGISTRO.mkdir(exist_ok=True)
            with F_EVENTOS.open("a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
            return ev
