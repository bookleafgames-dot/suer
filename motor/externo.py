"""Mundo exterior: tiempo real, fase lunar y susurros (notas de GitHub)."""
import datetime as dt
import json
import math
import os
import urllib.request

from . import config

CODIGOS = {
    0: ("despejado", "sol"), 1: ("casi despejado", "sol"), 2: ("nubes y claros", "nubes"), 3: ("cubierto", "nubes"),
    45: ("niebla", "niebla"), 48: ("niebla helada", "niebla"),
    51: ("llovizna", "lluvia"), 53: ("llovizna", "lluvia"), 55: ("llovizna intensa", "lluvia"),
    61: ("lluvia débil", "lluvia"), 63: ("lluvia", "lluvia"), 65: ("lluvia fuerte", "lluvia"),
    71: ("nieve débil", "nieve"), 73: ("nieve", "nieve"), 75: ("nevada", "nieve"),
    80: ("chubascos", "lluvia"), 81: ("chubascos", "lluvia"), 82: ("chubascos fuertes", "lluvia"),
    95: ("tormenta", "tormenta"), 96: ("tormenta con granizo", "tormenta"), 99: ("tormenta con granizo", "tormenta"),
}


def tiempo_real():
    url = (
        "https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
        "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day&timezone=Europe%2FMadrid"
    ).format(config.METEO_LAT, config.METEO_LON)
    if os.environ.get("SUER_FALSO") == "1":
        return {"temp": 11, "sensacion": 9, "descripcion": "nubes y claros", "categoria": "nubes", "viento": 12, "real": False}
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            c = json.loads(r.read().decode())["current"]
        desc, cat = CODIGOS.get(c.get("weather_code", 3), ("nubes", "nubes"))
        viento = c.get("wind_speed_10m", 0)
        if viento >= 30 and cat in ("sol", "nubes"):
            cat = "viento"
            desc += ", viento fuerte"
        return {"temp": round(c.get("temperature_2m", 12)), "sensacion": round(c.get("apparent_temperature", 12)),
                "descripcion": desc, "categoria": cat, "viento": round(viento), "real": True}
    except Exception:
        return {"temp": 12, "sensacion": 11, "descripcion": "nubes y claros", "categoria": "nubes", "viento": 8, "real": False}


def texto_tiempo(t):
    return f"{t['descripcion']}, {t['temp']} °C (sensación {t['sensacion']} °C), viento {t['viento']} km/h"


def luna(fecha):
    """Fase lunar aproximada."""
    ref = dt.datetime(2000, 1, 6, 18, 14)
    dias = (dt.datetime(fecha.year, fecha.month, fecha.day, 22) - ref).total_seconds() / 86400
    fase = (dias % 29.530588853) / 29.530588853
    nombres = [(0.03, "luna nueva"), (0.22, "luna creciente"), (0.28, "cuarto creciente"), (0.47, "luna gibosa creciente"),
               (0.53, "luna llena"), (0.72, "luna gibosa menguante"), (0.78, "cuarto menguante"), (0.97, "luna menguante"), (1.01, "luna nueva")]
    for lim, n in nombres:
        if fase < lim:
            return n, round(fase, 3)
    return "luna nueva", round(fase, 3)


def _gh(metodo, ruta, datos=None):
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        return None
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}{ruta}",
        data=json.dumps(datos).encode() if datos is not None else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "suer"},
        method=metodo,
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        cuerpo = r.read().decode()
        return json.loads(cuerpo) if cuerpo else {}


def recoger_susurros(nombres):
    """Lee las notas abiertas cuyo título empieza por 'Susurro para'. Devuelve {id: (texto, autor, numero)}.

    nombres: dict {id: nombre completo}. Cierra cada nota recogida con un comentario.
    """
    res = {}
    try:
        issues = _gh("GET", "/issues?state=open&per_page=50") or []
    except Exception:
        return res
    dueno = os.environ.get("GITHUB_REPOSITORY_OWNER", "")
    for it in sorted(issues, key=lambda x: x.get("created_at", "")):
        if "pull_request" in it:
            continue
        titulo = (it.get("title") or "").strip()
        if not titulo.lower().startswith("susurro"):
            continue
        autor = (it.get("user") or {}).get("login", "")
        if config.SUSURROS_SOLO_DUENO and autor != dueno:
            continue
        destino = None
        for pid, nombre in nombres.items():
            if nombre.split()[0].lower() in titulo.lower() or pid in titulo.lower():
                destino = pid
                break
        texto = (it.get("body") or "").strip().replace("\r", " ")[:220]
        if not destino or not texto:
            continue
        if destino not in res:
            res[destino] = (texto, autor, it["number"])
            try:
                _gh("POST", f"/issues/{it['number']}/comments", {"body": f"Susurro entregado a {nombres[destino]} esta noche. Al despertar decidirá qué hace con él."})
                _gh("PATCH", f"/issues/{it['number']}", {"state": "closed"})
            except Exception:
                pass
    return res
