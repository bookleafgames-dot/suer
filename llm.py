"""Llamadas a la API de Anthropic con caché, reintentos, JSON y contador de gasto.

Sin dependencias externas: usa urllib. Si la variable de entorno SUER_FALSO=1 está activa,
no llama a la API y devuelve respuestas inventadas (para probar la mecánica gratis).
"""
import json
import os
import random
import threading
import time
import urllib.error
import urllib.request

from . import config

API_URL = "https://api.anthropic.com/v1/messages"
_lock = threading.Lock()


class SinPresupuesto(Exception):
    pass


class Contador:
    """Lleva el gasto acumulado; se guarda en el estado."""

    def __init__(self, datos=None):
        datos = datos or {}
        self.usd = float(datos.get("usd", 0.0))
        self.llamadas = int(datos.get("llamadas", 0))
        self.por_tipo = dict(datos.get("por_tipo", {}))
        self.tokens = dict(datos.get("tokens", {"entrada": 0, "salida": 0, "cache_leida": 0, "cache_escrita": 0}))

    def a_dict(self):
        return {"usd": round(self.usd, 4), "llamadas": self.llamadas, "por_tipo": self.por_tipo, "tokens": self.tokens}

    def sumar(self, modelo, tipo, uso):
        p_in, p_out, p_cw, p_cr = config.PRECIOS.get(modelo, (3.0, 15.0, 3.75, 0.3))
        ent = uso.get("input_tokens", 0)
        sal = uso.get("output_tokens", 0)
        cw = uso.get("cache_creation_input_tokens", 0) or 0
        cr = uso.get("cache_read_input_tokens", 0) or 0
        coste = (ent * p_in + sal * p_out + cw * p_cw + cr * p_cr) / 1_000_000
        with _lock:
            self.usd += coste
            self.llamadas += 1
            self.por_tipo[tipo] = round(self.por_tipo.get(tipo, 0.0) + coste, 4)
            self.tokens["entrada"] += ent
            self.tokens["salida"] += sal
            self.tokens["cache_leida"] += cr
            self.tokens["cache_escrita"] += cw
        return coste


CONTADOR = Contador()


def _modelo(nivel):
    if CONTADOR.usd >= config.TOPE_PARAR:
        raise SinPresupuesto(f"Gasto {CONTADOR.usd:.2f} $ ≥ tope {config.TOPE_PARAR} $")
    if CONTADOR.usd >= config.TOPE_DEGRADAR:
        nivel = "rapido"
    return config.MODELOS[nivel]


def extraer_json(texto):
    texto = texto.strip()
    if texto.startswith("```"):
        texto = texto.strip("`")
        if texto.lower().startswith("json"):
            texto = texto[4:]
    i, j = texto.find("{"), texto.rfind("}")
    if i < 0 or j < 0:
        raise ValueError("sin JSON: " + texto[:160].replace("\n", " "))
    try:
        # strict=False admite saltos de línea dentro de los textos
        return json.loads(texto[i:j + 1], strict=False)
    except json.JSONDecodeError:
        obj, _ = json.JSONDecoder(strict=False).raw_decode(texto[i:])
        return obj


def _post(payload, clave):
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-api-key": clave,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def llamar(nivel, sistema, usuario, tipo, max_tokens=1200, pista=None, crudo=False):
    """Devuelve un dict con la respuesta JSON del modelo.

    nivel: 'rapido' o 'literario'. sistema: lista de textos (se cachean). tipo: nombre para el contador.
    pista: datos que usa el modo falso para inventar una respuesta coherente.
    crudo: devuelve {"_texto": ...} sin pedir JSON (para prosa larga).
    """
    if os.environ.get("SUER_FALSO") == "1":
        from . import falso
        time.sleep(0.01)
        CONTADOR.sumar(config.MODELOS[nivel], tipo, {"input_tokens": 2000, "output_tokens": 300})
        return falso.responder(tipo, pista or {})

    clave = os.environ.get("ANTHROPIC_API_KEY")
    if not clave:
        raise RuntimeError("Falta ANTHROPIC_API_KEY")
    modelo = _modelo(nivel)
    bloques = [{"type": "text", "text": s} for s in sistema if s]
    if bloques:
        bloques[-1]["cache_control"] = {"type": "ephemeral"}
    mensajes = [{"role": "user", "content": usuario}]
    ultimo_error = None
    for intento in range(4):
        payload = {"model": modelo, "max_tokens": max_tokens, "system": bloques, "messages": mensajes}
        try:
            r = _post(payload, clave)
            CONTADOR.sumar(modelo, tipo, r.get("usage", {}))
            texto = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
            if r.get("stop_reason") == "max_tokens" and max_tokens < 8000:
                # la respuesta se cortó: se repite con más margen en vez de pedir que arregle un JSON a medias
                max_tokens = min(8000, max_tokens * 2)
                mensajes = [{"role": "user", "content": usuario}]
                ultimo_error = "respuesta cortada por longitud"
                continue
            if crudo:
                if texto.strip():
                    return {"_texto": texto.strip()}
                ultimo_error = "respuesta vacía"
                continue
            try:
                return extraer_json(texto)
            except (ValueError, json.JSONDecodeError) as e:
                ultimo_error = e
                mensajes = [
                    {"role": "user", "content": usuario},
                    {"role": "assistant", "content": texto[:4000] or "(vacío)"},
                    {"role": "user", "content": "Tu respuesta no era JSON válido. Devuelve SOLO el objeto JSON pedido, sin texto alrededor."},
                ]
        except urllib.error.HTTPError as e:
            cuerpo = e.read().decode("utf-8", "ignore")[:300]
            ultimo_error = f"HTTP {e.code}: {cuerpo}"
            if e.code in (429, 500, 502, 503, 504, 529):
                time.sleep(5 * (intento + 1) + random.random() * 3)
                continue
            raise RuntimeError(ultimo_error)
        except (urllib.error.URLError, TimeoutError) as e:
            ultimo_error = str(e)
            time.sleep(5 * (intento + 1))
    raise RuntimeError(f"Llamada fallida ({tipo}): {ultimo_error}")
