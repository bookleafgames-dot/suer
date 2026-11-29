"""Carga de los datos del mundo y reglas físicas (horarios, accesos, catálogo del archivo)."""
import json
import re
import unicodedata
from pathlib import Path

from . import config

RAIZ = Path(__file__).resolve().parent.parent
MUNDO = RAIZ / "mundo"


def _leer(nombre):
    return json.loads((MUNDO / nombre).read_text(encoding="utf-8"))


def normal(s):
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


class Mundo:
    def __init__(self):
        self.lugares = {l["id"]: l for l in _leer("lugares.json")["lugares"]}
        p = _leer("personajes.json")
        self.personajes = {x["id"]: x for x in p["personajes"]}
        self.relaciones_iniciales = p["relaciones_iniciales"]
        self.secundarios = {x["id"]: x for x in _leer("secundarios.json")["secundarios"]}
        self.calendario = _leer("calendario.json")
        self.documentos = {d["sig"]: d for d in _leer("fondo.json")["documentos"]}
        ac = _leer("acervo.json")
        self.fuentes_acervo = ac["fuentes"]
        self.acervo = {n["id"]: n for n in ac["notas"]}

    # ---------- nombres ----------
    def nombre(self, ident):
        if ident in self.personajes:
            return self.personajes[ident]["nombre"]
        if ident in self.secundarios:
            return self.secundarios[ident]["nombre"]
        if ident in self.lugares:
            return self.lugares[ident]["nombre"]
        return ident

    def corto(self, lugar):
        return self.lugares[lugar]["corto"] if lugar in self.lugares else lugar

    # ---------- horarios ----------
    @staticmethod
    def _cumple(horario, weekday, bloque):
        if horario == "siempre" or horario is None:
            return True
        dias = horario.get("dias")
        if dias is not None and weekday not in dias:
            return False
        bl = horario.get("bloques")
        return bl is None or bloque in bl

    def abierto(self, lugar, weekday, bloque):
        l = self.lugares[lugar]
        return self._cumple(l.get("horario", "siempre"), weekday, bloque)

    def archivo_abierto(self, weekday, bloque):
        return self._cumple(self.lugares["ateneo"]["archivo"], weekday, bloque)

    def accesible(self, lugar, quien, weekday, bloque, flags=None):
        """Devuelve (True, '') o (False, motivo)."""
        flags = flags or {}
        if lugar not in self.lugares:
            return False, "ese lugar no existe en Suer"
        l = self.lugares[lugar]
        if l["tipo"] in ("casa", "masia", "taller", "libreria"):
            if l.get("dueno") == quien:
                return True, ""
            tienda = l.get("tienda")
            if tienda and self._cumple(tienda, weekday, bloque) and weekday != 6:
                return True, ""
            return False, "es una casa particular y nadie le ha invitado"
        if l.get("trabajo") and quien not in l["trabajo"]:
            return False, "es una oficina sin atención al público a esa hora"
        if l.get("socios") and quien not in l["socios"]:
            return False, "el Casino es solo para socios e invitados"
        if lugar == "campanario" and bloque in ("noche",):
            return False, "la iglesia está cerrada de noche"
        if not self.abierto(lugar, weekday, bloque):
            if lugar == "teatro" and flags.get("funcion"):
                return True, ""
            return False, f"{l['corto']} está cerrado a esa hora"
        return True, ""

    def obligacion(self, pid, weekday, bloque):
        for o in self.personajes[pid].get("obligaciones", []):
            if weekday in o["dias"] and bloque in o["bloques"]:
                return o
        return None

    def secundarios_en(self, lugar, bloque, dia, activos):
        res = []
        for s in self.secundarios.values():
            if s["id"] not in activos:
                continue
            desde = s.get("desde")
            if desde:
                d0, b0 = desde
                orden = [b[0] for b in config.BLOQUES]
                if dia < d0 or (dia == d0 and orden.index(bloque) < orden.index(b0)):
                    continue
            if bloque in s.get("donde", {}).get(lugar, []):
                res.append(s["id"])
        return res

    def distancia(self, a, b):
        pa, pb = self.lugares[a]["puerta"], self.lugares[b]["puerta"]
        return abs(pa[0] - pb[0]) + abs(pa[1] - pb[1])

    # ---------- textos ----------
    def franja(self, bloque):
        return {"alba": "alba", "crepusculo": "crepusculo", "noche": "noche", "sueno": "noche"}.get(bloque, "dia")

    def descripcion(self, lugar, bloque):
        l = self.lugares[lugar]
        return l.get("contemplar", {}).get(self.franja(bloque), "")

    def ficha(self, pid):
        p = self.personajes[pid]
        return (
            f"FICHA DE {p['nombre'].upper()} ({p['apodo']}), {p['edad']} años. Linaje literario: {p['linaje']}.\n"
            f"Quién es: {p['frase']}\n"
            f"Vida en Suer: {p['vida']}\n"
            f"Secreto (no lo cuenta salvo que algo le empuje de verdad): {p['secreto']}\n"
            f"Formación de cabecera: {'; '.join(p['formacion'])}.\n"
            f"Rutina: {p['rutina']}\n"
            f"Práctica de mirar: {p['practica']}\n"
            f"Convicciones que no cede: {' '.join(p['convicciones'])}\n"
            f"Dudas abiertas: {' '.join(p['dudas'])}\n"
            f"Vida interior: {p['vida_interior']}\n"
            f"Manera de hablar: {p['voz']}\nEjemplos de cómo habla en un día cualquiera: «{'» «'.join(p['muestras'])}»\n"
            f"Ante un posible acuerdo común: {p['ante_emergente']}\n"
            f"LO QUE SABE DE SÍMBOLOS Y TRADICIONES (de sus lecturas de toda la vida; no lo recita, le sirve para mirar y pensar):\n"
            + "\n".join(f"- {n['voz']}: {n['idea']}" for n in self.acervo_de(pid)) + "\n"
        )

    # ---------- acervo ----------
    def acervo_de(self, pid, n=16):
        propias = [x for x in self.acervo.values() if pid in x["de"]]
        propias.sort(key=lambda x: (bool(x["lugares"]), x["de"].index(pid)))
        return propias[:n]

    def sabe(self, pid, nid, aprendido=()):
        return nid in aprendido or any(x["id"] == nid for x in self.acervo_de(pid))

    def acervo_lugar(self, lugar):
        return [x for x in self.acervo.values() if lugar in x["lugares"]]

    def nota_acervo(self, nid):
        x = self.acervo[nid]
        return f"{x['voz']} ({self.fuentes_acervo.get(x['fuente'], x['fuente'])}): {x['idea']}"

    def buscar_acervo(self, consulta, excluir=(), n=2):
        palabras = [w for w in re.findall(r"[a-z0-9]+", normal(consulta or "")) if len(w) > 2]
        res = []
        for x in self.acervo.values():
            if x["id"] in excluir:
                continue
            claves = " ".join(normal(c) for c in x["claves"] + [x["voz"]])
            puntos = sum(2 if w in claves.split() else 1 for w in palabras if w in claves)
            if puntos:
                res.append((puntos, x))
        res.sort(key=lambda t: -t[0])
        return [x for _, x in res[:n]]

    # ---------- archivo ----------
    def buscar(self, consulta, desbloqueados, excluir=(), n=6):
        consulta = consulta or ""
        sigs_pedidas = [s.upper() for s in re.findall(r"AS-\d+-[A-Z0-9]+", consulta.upper())]
        palabras = [w for w in re.findall(r"[a-z0-9]+", normal(consulta)) if len(w) > 2]
        resultados = []
        for sig in sigs_pedidas:
            d = self.documentos.get(sig)
            if d and (not d.get("bloqueado") or sig in desbloqueados):
                resultados.append((100, d))
        for d in self.documentos.values():
            if d["sig"] in sigs_pedidas or d["sig"] in excluir:
                continue
            if d.get("oculto"):
                continue
            if d.get("bloqueado") and d["sig"] not in desbloqueados:
                continue
            texto = normal(" ".join([d["titulo"], d["descripcion"], d["fecha"], d["serie"]]))
            claves = normal(" ".join(d.get("palabras", [])))
            score = 0
            for w in palabras:
                if w in claves:
                    score += 3
                if w in texto:
                    score += 1
            if score:
                resultados.append((score, d))
        resultados.sort(key=lambda x: -x[0])
        return [d for _, d in resultados[:n]]
