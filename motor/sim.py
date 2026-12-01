"""Lógica de cada bloque: mundo, decisiones, árbitro, encuentros, archivo, tertulia y noche."""
import concurrent.futures as cf
import random
import re
import threading

import json
import unicodedata

from . import config, docx_simple, externo, prompts
from .estado import F_EVENTOS, REGISTRO, hora as hora_de, momento, weekday as weekday_de
from .llm import CONTADOR, SinPresupuesto, llamar

ACCIONES = {"caminar", "contemplar", "buscar", "visitar", "archivo", "obra", "trabajar", "retirarse",
            "tertulia", "excursion", "faltar", "iniciativa"}
_lock = threading.Lock()


def _clamp(v, lo=0, hi=10):
    try:
        return max(lo, min(hi, int(round(float(v)))))
    except (TypeError, ValueError):
        return 5


class Sim:
    def __init__(self, M, E, log):
        self.M, self.E, self.log = M, E, log
        self.rng = random.Random()
        # gente que ha aparecido durante la semana
        for nuevo in E.get("nuevos", {}).values():
            M.secundarios.setdefault(nuevo["id"], nuevo)
        for a in E["agentes"].values():
            a.setdefault("aprendido", [])
            a.setdefault("saberes", [])
        E.setdefault("iniciativas", [])
        E.setdefault("locales", {})
        for lid in M.lugares:
            E["lugares"].setdefault(lid, {"carga": 0})
        for lid, v in E["locales"].items():
            self._abrir_local(lid, v)

    # ------------------------------------------------------------------ contexto
    def contexto(self, dia, bloque):
        M, E = self.M, self.E
        wd = weekday_de(E["inicio"], dia)
        t = E.get("tiempo") or {}
        ctx = {
            "dia": dia, "bloque": bloque, "bloque_nombre": config.NOMBRE_BLOQUE[bloque], "hora": hora_de(bloque),
            "weekday": wd, "dia_semana": config.DIAS_SEMANA[wd], "tiempo": t,
            "tiempo_texto": externo.texto_tiempo(t) if t else "templado",
            "archivo_abierto": M.archivo_abierto(wd, bloque) and not E["flags"].get("archivo_cerrado"),
            "noticias": E["noticias"].get(str(dia), []),
            "agenda": [f"{config.NOMBRE_BLOQUE[e['bloque']]}: {e['titulo']}" for e in M.calendario["eventos"] if e["dia"] == dia],
            "obligaciones": {pid: M.obligacion(pid, wd, bloque) for pid in M.personajes},
        }
        if bloque in ("crepusculo", "noche", "sueno", "alba"):
            fecha = momento(E["inicio"], dia, bloque).date()
            nombre, _ = externo.luna(fecha)
            ctx["luna"] = f"Esta noche hay {nombre}." if bloque != "alba" else ""
        rut = []
        for s in M.secundarios.values():
            if s["id"] not in E["secundarios_activos"]:
                continue
            donde = [M.corto(l) for l, bl in s.get("donde", {}).items() if bloque in bl and not l.startswith("casa_")]
            if donde:
                rut.append(f"{s['nombre']}: {', '.join(donde)}")
        for pid, ob in ctx["obligaciones"].items():
            if ob:
                rut.append(f"{M.nombre(pid)}: {ob['que']}")
        ctx["rutinas"] = "; ".join(rut) or "nadie en particular"
        return ctx

    def hoy(self, pid, texto, ctx):
        self.E["agentes"][pid]["hoy"].append(f"({ctx['hora']}) {texto}")

    # ------------------------------------------------------------------ bloque
    def ejecutar_bloque(self, dia, bloque):
        E, M = self.E, self.M
        E["tiempo"] = externo.tiempo_real()
        for f in ("funcion", "apagon"):
            E["flags"].pop(f, None)
        ctx = self.contexto(dia, bloque)
        self.log(dia, bloque, "bloque", tiempo=E["tiempo"], semana=ctx["dia_semana"], luna=ctx.get("luna", ""),
                 archivo_abierto=ctx["archivo_abierto"])
        if bloque == "sueno":
            self.fase_nocturna(dia, ctx)
        else:
            if bloque == "alba":
                self.amanecer(dia, ctx)
            self.calendario(dia, bloque, ctx)
            self.aleatorios(dia, bloque, ctx)
            decisiones = self.decidir(dia, bloque, ctx)
            self.resolver(dia, bloque, ctx, decisiones)
        self.posiciones(dia, bloque, ctx)
        E["coste"] = CONTADOR.a_dict()
        self.log(dia, bloque, "coste", usd=E["coste"]["usd"], llamadas=E["coste"]["llamadas"])

    def posiciones(self, dia, bloque, ctx):
        E, M = self.E, self.M
        agentes = {pid: {"lugar": a["lugar"], "accion": a.get("accion", ""), "estado": a["estado"]} for pid, a in E["agentes"].items()}
        sec = {}
        for s in M.secundarios.values():
            if s["id"] not in E["secundarios_activos"]:
                continue
            for l, bl in s.get("donde", {}).items():
                if bloque in bl:
                    sec[s["id"]] = l
                    break
        self.log(dia, bloque, "posiciones", agentes=agentes, secundarios=sec)

    # ------------------------------------------------------------------ mundo
    def amanecer(self, dia, ctx):
        E, M = self.E, self.M
        eventos_dia = [f"{e['titulo']}: {e['texto']}" for e in M.calendario["eventos"] if e["dia"] == dia]
        ayer = ""
        if E["libro"]:
            ayer += f"- En la tertulia del Ateneo: {E['libro'][-1]['nota']}\n"
        for c in E["correspondencias"][-2:]:
            ayer += f"- Se habla de una idea: {c['afirma']}\n"
        for i in E.get("iniciativas", []):
            if i.get("dia_inauguracion") == dia - 1:
                ayer += f"- Se ha inaugurado «{i['nombre']}», impulsada por {M.nombre(i['impulsa'])}.\n"
            elif i["estado"] == "en marcha" and i["dia_inicio"] == dia - 1:
                ayer += f"- Se comenta que {M.nombre(i['impulsa'])} quiere poner en marcha «{i['nombre']}».\n"
        for n in E.get("nuevos", {}).values():
            if n.get("dia_llegada") == dia - 1:
                ayer += f"- Se ha visto por Suer a {n['nombre']}, {n['papel']}. {n.get('motivo', '')}\n"
        try:
            sis, usu = prompts.noticias(M, E, ctx, eventos_dia, ayer)
            r = llamar("rapido", sis, usu, "noticias", 1600, pista={"eventos": eventos_dia})
            items = [n for n in r.get("noticias", []) if n.get("titulo")][:4]
        except Exception as e:
            items = [{"seccion": "Ciudad", "titulo": x.split(":")[0], "texto": x} for x in eventos_dia] or \
                    [{"seccion": "Ciudad", "titulo": "Un día tranquilo en Suer", "texto": "Sin novedades en la ciudad."}]
            self.log(dia, "alba", "aviso", texto=f"Noticias por defecto ({type(e).__name__}: {str(e)[:120]})")
        E["noticias"][str(dia)] = items
        ctx["noticias"] = items
        self.log(dia, "alba", "noticias", noticias=items)
        self._obstaculos(dia, ctx)
        agenda = [{"bloque": e["bloque"], "hora": hora_de(e["bloque"]), "titulo": e["titulo"], "texto": e["texto"], "lugar": e["lugar"]}
                  for e in M.calendario["eventos"] if e["dia"] == dia]
        self.log(dia, "alba", "agenda", eventos=agenda)

    def calendario(self, dia, bloque, ctx):
        E, M = self.E, self.M
        for e in M.calendario["eventos"]:
            if e["dia"] != dia or e["bloque"] != bloque:
                continue
            ef = e.get("efecto", {})
            for sig in ef.get("desbloquear", []):
                if sig not in E["desbloqueados"]:
                    E["desbloqueados"].append(sig)
            if ef.get("activar") and ef["activar"] not in E["secundarios_activos"]:
                E["secundarios_activos"].append(ef["activar"])
            for k in ("multitud", "funcion", "torre_abierta", "apagon"):
                if ef.get(k):
                    E["flags"][k] = ef[k]
            E["lugares"][e["lugar"]]["carga"] += 2
            self.log(dia, bloque, "evento", id=e["id"], titulo=e["titulo"], texto=e["texto"], lugar=e["lugar"])
            for pid in E["agentes"]:
                self.hoy(pid, f"Se comenta en la ciudad: {e['titulo']}.", ctx)

    def aleatorios(self, dia, bloque, ctx):
        E = self.E
        for a in self.M.calendario["aleatorios"]:
            if bloque in a["bloques"] and self.rng.random() < a["prob"]:
                E["lugares"][a["lugar"]]["carga"] += 3
                self.log(dia, bloque, "evento", id=a["id"], titulo="Suceso", texto=a["texto"], lugar=a["lugar"], aleatorio=True)

    # ------------------------------------------------------------------ decisiones
    def _durmiendo(self, pid, ctx):
        ob = ctx["obligaciones"].get(pid)
        return ob and ob["lugar"] == self.M.personajes[pid]["casa"] and "duerme" in ob["que"]

    def por_defecto(self, pid, ctx):
        ob = ctx["obligaciones"].get(pid)
        if ob:
            return {"accion": "trabajar", "lugar": ob["lugar"], "pensamiento": ""}
        if ctx["bloque"] in ("noche",):
            return {"accion": "retirarse", "lugar": self.M.personajes[pid]["casa"], "pensamiento": ""}
        return {"accion": "caminar", "lugar": self.rng.choice(["mercado", "juderia", "cafe", "ateneo"]), "pensamiento": ""}

    def _decidir_uno(self, pid, ctx):
        sis, usu = prompts.decision(self.M, self.E, pid, ctx)
        abiertos = [l for l in self.M.lugares if self.M.accesible(l, pid, ctx["weekday"], ctx["bloque"], self.E["flags"])[0]]
        return llamar("rapido", sis, usu, "decision", 700,
                      pista={"pid": pid, "abiertos": abiertos, "bloque": ctx["bloque"], "personajes": list(self.M.personajes),
                             "obligacion": ctx["obligaciones"].get(pid), "archivo": ctx["archivo_abierto"]})

    def decidir(self, dia, bloque, ctx):
        E = self.E
        decisiones, pendientes = {}, []
        for pid, a in E["agentes"].items():
            if a.get("ausente_hasta"):
                orden = [b[0] for b in config.BLOQUES]
                if orden.index(bloque) < orden.index(a["ausente_hasta"]):
                    decisiones[pid] = {"accion": "excursion", "lugar": "sanmiguel", "pensamiento": a.get("pensamiento", ""), "_fijo": True}
                    continue
                a["ausente_hasta"] = None
            if self._durmiendo(pid, ctx):
                decisiones[pid] = {"accion": "duerme", "lugar": self.M.personajes[pid]["casa"], "pensamiento": "", "_fijo": True}
                continue
            pendientes.append(pid)
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            futuros = {ex.submit(self._decidir_uno, pid, ctx): pid for pid in pendientes}
            for f in cf.as_completed(futuros):
                pid = futuros[f]
                try:
                    d = f.result()
                    if not isinstance(d, dict):
                        raise ValueError("decisión no válida")
                    decisiones[pid] = d
                except SinPresupuesto:
                    decisiones[pid] = self.por_defecto(pid, ctx)
                    self.log(dia, bloque, "arbitro", quien=pid, texto="Sin presupuesto: hace lo de siempre.")
                except Exception as e:
                    decisiones[pid] = self.por_defecto(pid, ctx)
                    self.log(dia, bloque, "aviso", quien=pid, texto=f"Decisión por defecto ({type(e).__name__}: {str(e)[:120]})")
        return decisiones

    # ------------------------------------------------------------------ árbitro
    def arbitrar(self, dia, bloque, ctx, pid, d):
        M, E = self.M, self.E
        a = E["agentes"][pid]
        accion = str(d.get("accion", "caminar")).lower().strip()
        if accion not in ACCIONES | {"duerme"}:
            accion = "caminar"
        lugar = d.get("lugar") or a["lugar"]
        if lugar not in M.lugares:
            lugar = a["lugar"] if a["lugar"] in M.lugares else M.personajes[pid]["casa"]
        nota = None
        ob = ctx["obligaciones"].get(pid)
        if d.get("_fijo"):
            return accion, lugar
        if ob and accion != "faltar":
            if lugar != ob["lugar"]:
                nota = f"Tiene que estar en {M.corto(ob['lugar'])}: {ob['que']}."
                self.log(dia, bloque, "arbitro", quien=pid, texto=nota)
            if accion not in ("obra", "contemplar"):
                accion = "trabajar"
            return accion, ob["lugar"]
        elif ob and accion == "faltar":
            nota = f"Falta a su obligación ({ob['que']})."
        if accion == "excursion":
            if bloque in ("alba", "manana"):
                lugar = "sanmiguel"
                a["ausente_hasta"] = "crepusculo"
            else:
                nota = "Ya es tarde para subir a San Miguel del Arenal: no volvería antes de la noche."
                accion, lugar = "caminar", "mercado"
        if accion == "tertulia":
            if bloque == "crepusculo":
                lugar = "ateneo"
            else:
                accion = "caminar"
        if accion == "archivo":
            if not ctx["archivo_abierto"]:
                nota = "El archivo del Ateneo está cerrado a esta hora; se queda en la biblioteca."
                accion = "contemplar"
            lugar = "ateneo"
        if accion in ("buscar", "visitar"):
            pass  # se resuelve después
        else:
            ok, motivo = M.accesible(lugar, pid, ctx["weekday"], bloque, E["flags"])
            if not ok:
                nota = f"No puede ir a {M.corto(lugar)}: {motivo}."
                lugar = M.personajes[pid]["casa"] if bloque == "noche" else "mercado"
                if bloque == "noche":
                    accion = "retirarse"
        if nota:
            self.log(dia, bloque, "arbitro", quien=pid, texto=nota)
            self.hoy(pid, nota, ctx)
        return accion, lugar

    # ------------------------------------------------------------------ resolución
    def resolver(self, dia, bloque, ctx, decisiones):
        M, E = self.M, self.E
        finales = {}
        for pid, d in decisiones.items():
            accion, lugar = self.arbitrar(dia, bloque, ctx, pid, d)
            finales[pid] = {"accion": accion, "lugar": lugar, "persona": d.get("persona"), "consulta": d.get("consulta"),
                            "pensamiento": str(d.get("pensamiento") or "")[:400], "d": d}
        # buscar / visitar
        citas = []
        for pid, f in finales.items():
            if f["accion"] not in ("buscar", "visitar"):
                continue
            otro = f["persona"]
            if otro in finales and otro != pid:
                fo = finales[otro]
                if fo["accion"] == "duerme" or fo["lugar"] == "sanmiguel" and f["lugar"] != "sanmiguel":
                    f["lugar"] = "mercado" if bloque != "noche" else M.personajes[pid]["casa"]
                    self.log(dia, bloque, "arbitro", quien=pid, texto=f"Busca a {M.nombre(otro)}, pero no lo encuentra.")
                    self.hoy(pid, f"Buscó a {M.nombre(otro)} y no lo encontró.", ctx)
                    continue
                destino = fo["lugar"]
                ok, motivo = M.accesible(destino, pid, ctx["weekday"], bloque, E["flags"])
                es_casa = M.lugares[destino].get("dueno") == otro
                if ok or (es_casa and self.rng.random() < 0.75):
                    f["lugar"] = destino
                    citas.append((pid, otro))
                else:
                    f["lugar"] = "mercado" if bloque != "noche" else M.personajes[pid]["casa"]
                    self.log(dia, bloque, "arbitro", quien=pid, texto=f"Va a buscar a {M.nombre(otro)} a {M.corto(destino)}, pero no puede entrar: {motivo}.")
                    self.hoy(pid, f"Fue a buscar a {M.nombre(otro)} a {M.corto(destino)} y no pudo entrar.", ctx)
            elif otro in M.secundarios and otro in E["secundarios_activos"]:
                donde = [l for l, bl in M.secundarios[otro].get("donde", {}).items() if bloque in bl]
                donde = [l for l in donde if M.accesible(l, pid, ctx["weekday"], bloque, E["flags"])[0]]
                if donde:
                    f["lugar"] = donde[0]
                    citas.append((pid, otro))
                else:
                    f["lugar"] = "mercado" if bloque != "noche" else M.personajes[pid]["casa"]
                    self.log(dia, bloque, "arbitro", quien=pid, texto=f"Busca a {M.nombre(otro)}, que no está localizable ahora.")
            else:
                f["accion"] = "caminar"
                ok, _ = M.accesible(f["lugar"], pid, ctx["weekday"], bloque, E["flags"])
                if not ok:
                    f["lugar"] = "mercado"
        # mover
        for pid, f in finales.items():
            a = E["agentes"][pid]
            if f["lugar"] != a["lugar"]:
                self.log(dia, bloque, "movimiento", quien=pid, de=a["lugar"], a=f["lugar"])
            a["lugar"], a["accion"], a["pensamiento"] = f["lugar"], f["accion"], f["pensamiento"]
            a["consulta"] = f["consulta"]
            if bloque == "alba":
                cs = f["d"].get("contar_sueno")
                a["contar_sueno"] = cs if cs and cs != "nadie" else None
                if a.get("susurro"):
                    dec = str(f["d"].get("susurro") or "guardar")
                    self.log(dia, bloque, "susurro_decision", quien=pid, decision=dec, susurro=a["susurro"])
                    if dec != "ignorar":
                        self.hoy(pid, f"Te ronda una frase del sueño: «{a['susurro']}» (decides {dec}la).", ctx)
                    a["susurro"] = None
            self.log(dia, bloque, "accion", quien=pid, accion=f["accion"], lugar=f["lugar"], pensamiento=f["pensamiento"],
                     persona=f.get("persona"), consulta=f.get("consulta"))
            self.hoy(pid, f"{self._texto_accion(f)} en {M.corto(f['lugar'])}. Piensas: {f['pensamiento']}", ctx)
            E["lugares"][f["lugar"]]["carga"] += 0.5 if f["accion"] in ("duerme", "trabajar") else 1
        # acciones
        notas = 0
        asistentes = []
        for pid, f in finales.items():
            acc = f["accion"]
            if acc == "archivo" and ctx["archivo_abierto"]:
                self.archivo(dia, bloque, ctx, pid)
            elif acc == "tertulia":
                asistentes.append(pid)
            elif acc == "iniciativa":
                self.iniciativa(dia, bloque, ctx, pid, f["d"].get("iniciativa"))
            elif acc in ("contemplar", "obra") or (acc == "caminar" and self.rng.random() < 0.35) or \
                    (acc == "excursion" and bloque == "mediodia"):
                if notas < config.MAX_NOTAS_LITERARIAS:
                    notas += 1
                    if acc == "obra":
                        self.obra(dia, bloque, ctx, pid)
                    else:
                        self.contemplar(dia, bloque, ctx, pid)
            elif acc == "trabajar":
                ob = ctx["obligaciones"].get(pid)
                if ob:
                    self.log(dia, bloque, "trabajo", quien=pid, texto=ob["que"], lugar=f["lugar"])
        if bloque == "crepusculo":
            self.tertulia(dia, bloque, ctx, asistentes)
        self.encuentros(dia, bloque, ctx, finales, citas, excluir=set(asistentes))
        self.anomalias(dia, bloque, ctx)
        self.visiones(dia, bloque, ctx)

    @staticmethod
    def _texto_accion(f):
        return {"caminar": "Caminas", "contemplar": "Te quedas mirando", "buscar": "Buscas a alguien", "visitar": "Haces una visita",
                "archivo": "Consultas el archivo", "obra": "Trabajas en lo tuyo", "trabajar": "Trabajas", "retirarse": "Te retiras",
                "tertulia": "Vas a la tertulia", "excursion": "Subes a la sierra", "faltar": "Faltas a tu obligación",
                "duerme": "Duermes"}.get(f["accion"], "Estás")

    # ------------------------------------------------------------------ notas
    def contemplar(self, dia, bloque, ctx, pid):
        M, E = self.M, self.E
        a = E["agentes"][pid]
        lugar = a["lugar"]
        l = M.lugares[lugar]
        detalle = None
        afin = set(M.personajes[pid].get("afinidades", [])) & set(l.get("temas", []))
        if l.get("detalles") and self.rng.random() < 0.35 + 0.15 * len(afin):
            detalle = self.rng.choice(l["detalles"])
        try:
            sis, usu = prompts.contemplacion(M, E, pid, lugar, detalle, ctx)
            r = llamar("literario", sis, usu, "contemplacion", 900, pista={"pid": pid, "lugar": lugar, "detalle": detalle})
            nota = str(r.get("nota", ""))[:1200]
        except Exception as e:
            self.log(dia, bloque, "aviso", quien=pid, texto=f"Nota no generada ({type(e).__name__}: {str(e)[:120]})")
            return
        a["estado"]["inquietud"] = _clamp(a["estado"]["inquietud"] + _clamp(r.get("inquietud", 0), -1, 2))
        E["lugares"][lugar]["carga"] += 2
        self.log(dia, bloque, "nota", quien=pid, lugar=lugar, detalle=detalle, texto=nota)
        self.hoy(pid, f"Anotas en {M.corto(lugar)}: {r.get('recuerdo') or nota[:120]}", ctx)

    def obra(self, dia, bloque, ctx, pid):
        M, E = self.M, self.E
        try:
            sis, usu = prompts.obra(M, E, pid, ctx)
            r = llamar("literario", sis, usu, "obra", 900, pista={"pid": pid})
        except Exception as e:
            self.log(dia, bloque, "aviso", quien=pid, texto=f"Obra no generada ({type(e).__name__}: {str(e)[:120]})")
            return
        self.log(dia, bloque, "obra", quien=pid, lugar=E["agentes"][pid]["lugar"], titulo=r.get("titulo", ""), texto=str(r.get("texto", ""))[:900])
        self.hoy(pid, f"Trabajas en tu obra: «{r.get('titulo', '')}».", ctx)

    # ------------------------------------------------------------------ archivo
    def archivo(self, dia, bloque, ctx, pid):
        M, E = self.M, self.E
        a = E["agentes"][pid]
        res = M.buscar(a.get("consulta") or " ".join(M.personajes[pid]["afinidades"][:3]), E["desbloqueados"], excluir=a["leidos"], n=6)
        leer, fichas = res[:3], res[3:6]
        remei = None
        if self.rng.random() < 0.35:
            afin = M.personajes[pid]["afinidades"]
            sugeridas = [d for d in M.buscar(" ".join(self.rng.sample(afin, min(2, len(afin)))), E["desbloqueados"], excluir=a["leidos"], n=4)
                         if d not in leer]
            if sugeridas:
                d = sugeridas[0]
                remei = f"«Si le interesa eso, pida el {d['sig']}, {d['titulo'].lower()}. Poca gente lo pide.»"
                fichas = [d] + [x for x in fichas if x["sig"] != d["sig"]]
        if not leer and not M.buscar_acervo(a.get("consulta") or "", n=1):
            self.log(dia, bloque, "archivo", quien=pid, consulta=a.get("consulta"), leidos=[], notas=[],
                     impresion="El catálogo no devuelve nada con esas palabras.", remei=remei)
            self.hoy(pid, "En el archivo no encuentras nada con lo que buscabas.", ctx)
            return
        consulta = M.buscar_acervo(a.get("consulta") or "", excluir=set(a["aprendido"]) | {x["id"] for x in M.acervo_de(pid)}, n=2)
        if not leer and not consulta:
            self.hoy(pid, "En el Ateneo no encuentras nada nuevo con lo que buscabas.", ctx)
            return
        try:
            sis, usu = prompts.archivo(M, E, pid, leer, fichas, remei, ctx, consulta)
            r = llamar("literario", sis, usu, "archivo", 1600, pista={"pid": pid, "sigs": [d["sig"] for d in leer]})
        except Exception as e:
            self.log(dia, bloque, "aviso", quien=pid, texto=f"Lectura no generada ({type(e).__name__})")
            return
        notas = []
        validas = {d["sig"] for d in leer}
        for n in r.get("notas", []):
            sig = str(n.get("sig", "")).upper()
            if sig in validas:
                notas.append({"sig": sig, "nota": str(n.get("nota", ""))[:600]})
        for d in leer:
            if d["sig"] not in a["leidos"]:
                a["leidos"].append(d["sig"])
            if not any(n["sig"] == d["sig"] for n in notas):
                notas.append({"sig": d["sig"], "nota": "(leído sin anotar)"})
            for l in d.get("lugares", []):
                if l in E["lugares"]:
                    E["lugares"][l]["carga"] += 1
        for n in notas:
            a["cuaderno"].append({"sig": n["sig"], "nota": n["nota"], "dia": dia})
        for x in consulta:
            if x["id"] not in a["aprendido"]:
                a["aprendido"].append(x["id"])
        self.log(dia, bloque, "archivo", quien=pid, consulta=a.get("consulta"), leidos=[d["sig"] for d in leer],
                 titulos={d["sig"]: d["titulo"] for d in leer}, fichas_vistas=[d["sig"] for d in fichas], notas=notas,
                 impresion=r.get("impresion", ""), pregunta=r.get("pregunta", ""), pedira=r.get("pedira", ""), remei=remei,
                 consulta_biblioteca=[{"id": x["id"], "voz": x["voz"], "fuente": M.fuentes_acervo.get(x["fuente"], "")} for x in consulta])
        leido = ", ".join(d["sig"] for d in leer)
        hojeado = ", ".join(x["voz"] for x in consulta)
        self.hoy(pid, (f"Lees en el archivo {leido}. " if leido else "") + (f"Hojeas en la biblioteca de consulta: {hojeado}. " if hojeado else "")
                 + f"Te quedas con esta pregunta: {r.get('pregunta', '')}", ctx)

    # ------------------------------------------------------------------ encuentros
    def encuentros(self, dia, bloque, ctx, finales, citas, excluir):
        M, E = self.M, self.E
        ocupados = set(excluir)
        escenas = []
        for pid, otro in citas:
            if pid in ocupados or otro in ocupados:
                continue
            if otro in M.personajes:
                if E["agentes"][otro]["lugar"] != E["agentes"][pid]["lugar"]:
                    continue
                escenas.append(([pid, otro], None))
                ocupados |= {pid, otro}
            else:
                escenas.append(([pid], otro))
                ocupados.add(pid)
        por_lugar = {}
        for pid, f in finales.items():
            if pid in ocupados or f["accion"] == "duerme":
                continue
            por_lugar.setdefault(E["agentes"][pid]["lugar"], []).append(pid)
        lugares = list(por_lugar.items())
        self.rng.shuffle(lugares)
        for lugar, ids in lugares:
            ids = [i for i in ids if i not in ocupados]
            while len(ids) >= 2:
                prob = 0.55 + (0.25 if E["flags"].get("multitud") == lugar else 0) + (0.15 if lugar in ("cafe", "ateneo", "mercado") else 0)
                if self.rng.random() > prob:
                    break
                n = 3 if len(ids) >= 3 and self.rng.random() < 0.3 else 2
                grupo = self.rng.sample(ids, n)
                escenas.append((grupo, None))
                ocupados |= set(grupo)
                ids = [i for i in ids if i not in ocupados]
            for i in ids:
                if i in ocupados:
                    continue
                presentes = M.secundarios_en(lugar, bloque, dia, E["secundarios_activos"])
                if presentes and self.rng.random() < 0.22:
                    escenas.append(([i], self.rng.choice(presentes)))
                    ocupados.add(i)
        trabajos = []
        for ids, sec in escenas[:config.MAX_CONVERSACIONES]:
            if sec is None and len(ids) < 2:
                continue
            lugar = E["agentes"][ids[0]]["lugar"]
            if sec is None:
                presentes = M.secundarios_en(lugar, bloque, dia, E["secundarios_activos"])
                if presentes and self.rng.random() < 0.3:
                    sec = self.rng.choice(presentes)
            trabajos.append((ids, sec, lugar))
        # Las conversaciones son de grupos distintos: pueden ocurrir a la vez
        with cf.ThreadPoolExecutor(max_workers=3) as ex:
            for f in [ex.submit(self.conversacion, dia, bloque, ctx, ids, sec, lugar) for ids, sec, lugar in trabajos]:
                try:
                    f.result()
                except Exception as e:
                    self.log(dia, bloque, "aviso", texto=f"Conversación interrumpida ({type(e).__name__}: {str(e)[:100]})")

    # Cada intervención la decide quien habla, con su memoria y nada más.
    def _hablar(self, sis, usu, tipo, quien, pista):
        r = llamar("literario", sis, usu, tipo, 700, pista=pista)
        texto = str(r.get("texto") or "").strip()
        gesto = str(r.get("gesto") or "").strip()
        if gesto.lower() in ("null", "none", "ninguno", "-"):
            gesto = ""
        return r, texto[:700], gesto[:160]

    def _saber(self, pid, texto):
        t = str(texto or "").strip()
        if t and t.lower() not in ("null", "none", "nada") and len(t) > 12:
            s = self.E["agentes"][pid].setdefault("saberes", [])
            s.append(t[:300])
            del s[:-14]

    @staticmethod
    def _leer_libro(r):
        if "_texto" not in r:
            return r
        t = r["_texto"].replace("\r", "")
        partes, clave = {"NOTA": [], "DESACUERDOS": [], "CUESTION": []}, None
        for linea in t.splitlines():
            k = unicodedata.normalize("NFD", linea).encode("ascii", "ignore").decode().strip().upper().strip("*# ")
            if k.startswith("NOTA:"):
                clave = "NOTA"; linea = linea.split(":", 1)[1]
            elif k.startswith("DESACUERDOS:"):
                clave = "DESACUERDOS"; linea = linea.split(":", 1)[1]
            elif k.startswith("CUESTION PARA MANANA:"):
                clave = "CUESTION"; linea = linea.split(":", 1)[1]
            linea = linea.strip().strip("*").strip()
            if clave and linea:
                partes[clave].append(linea)
        return {"nota": " ".join(partes["NOTA"]).strip(),
                "desacuerdos": [x.lstrip("-•* ").strip() for x in partes["DESACUERDOS"] if x.lstrip("-•* ").strip()],
                "cuestion_manana": " ".join(partes["CUESTION"]).strip()}

    def _siguiente(self, hablantes, actual, destino, ultimo):
        candidatos = [h for h in hablantes if h != actual]
        if destino in candidatos:
            return destino
        # quien lleva más rato sin hablar, con algo de azar entre empatados
        return min(candidatos, key=lambda h: (ultimo.get(h, -1), self.rng.random()))

    def _linea(self, dia, bloque, quien, texto, gesto):
        if not texto and not gesto:
            return None
        linea = {"quien": quien, "texto": (f"({gesto}) " if gesto else "") + (texto or "…")}
        self._comprobar_citas(dia, bloque, quien, linea)
        return linea

    def conversacion(self, dia, bloque, ctx, ids, sec, lugar):
        M, E = self.M, self.E
        hablantes = list(ids) + ([sec] if sec else [])
        maximo = config.MAX_TURNOS_CONVERSACION
        actual, lineas, ultimo, silencios = ids[0], [], {}, 0
        confidencias = []
        n = fallos = 0
        while n < maximo:
            try:
                sis, usu = prompts.turno(M, E, actual, hablantes, lugar, ctx, lineas, n, maximo)
                r, texto, gesto = self._hablar(sis, usu, "conversacion", actual,
                                               {"pid": actual, "n": n, "muestras": M.personajes.get(actual, {}).get("muestras")})
            except SinPresupuesto:
                break
            except Exception as e:
                fallos += 1
                self.log(dia, bloque, "aviso", quien=actual, texto=f"Una intervención no salió ({type(e).__name__}: {str(e)[:100]})")
                if fallos >= 2:
                    break
                n += 1
                actual = self._siguiente(hablantes, actual, None, ultimo)
                continue
            linea = self._linea(dia, bloque, actual, texto, gesto)
            if linea:
                lineas.append(linea)
            silencios = 0 if texto else silencios + 1
            ultimo[actual] = n
            n += 1
            if r.get("confidencia") and texto and actual in E["agentes"]:
                confidencias.append((actual, str(r["confidencia"])[:80]))
            if silencios >= len(hablantes):
                break
            siguiente = self._siguiente(hablantes, actual, r.get("a"), ultimo)
            if r.get("terminar") and len(lineas) >= 3:
                try:
                    sis, usu = prompts.turno(M, E, siguiente, hablantes, lugar, ctx, lineas, n, maximo, ultima=True)
                    _, texto, gesto = self._hablar(sis, usu, "conversacion", siguiente, {"pid": siguiente, "n": n})
                    linea = self._linea(dia, bloque, siguiente, texto, gesto)
                    if linea:
                        lineas.append(linea)
                except Exception:
                    pass
                break
            actual = siguiente
        if len(lineas) < 2:
            return
        # Después, cada uno de los ocho se queda con lo suyo
        recuerdos = {}

        def pensar(pid):
            sis, usu = prompts.tras_conversacion(M, E, pid, hablantes, lugar, lineas)
            return llamar("literario", sis, usu, "conversacion", 900, pista={"pid": pid, "otros": [x for x in hablantes if x != pid], "tras": True})
        with cf.ThreadPoolExecutor(max_workers=3) as ex:
            futuros = {ex.submit(pensar, pid): pid for pid in ids}
            reflexiones = {}
            for f in cf.as_completed(futuros):
                try:
                    reflexiones[futuros[f]] = f.result() or {}
                except Exception:
                    reflexiones[futuros[f]] = {}
        for pid in ids:
            r = reflexiones.get(pid, {})
            recuerdos[pid] = str(r.get("recuerdo") or "")[:400]
            self._aplicar_relaciones({pid: r.get("opiniones") or {}}, hablantes)
            e = E["agentes"][pid]["estado"]
            e["animo"] = _clamp(e["animo"] + _clamp(r.get("animo", 0), -1, 1))
            e["soledad"] = _clamp(e["soledad"] - 1)
            if r.get("plan") and str(r["plan"]).lower() not in ("null", "none"):
                E["agentes"][pid]["plan"] = str(r["plan"])[:200]
            self._saber(pid, r.get("aprendido"))
            if r.get("apoya"):
                self._apoyar(dia, bloque, ctx, pid, str(r["apoya"]), "después de una conversación")
            otros = [M.nombre(x) for x in hablantes if x != pid]
            self.hoy(pid, f"Conversación con {', '.join(otros)} en {M.corto(lugar)}. Te quedas con esto: {recuerdos[pid] or 'nada en particular'}", ctx)
            k = "|".join(sorted(ids))
            E["pares"][k] = f"D{dia}-{bloque}"
            prop = r.get("propuesta")
            if isinstance(prop, dict) and prop.get("afirma"):
                prop["propone"] = pid
                with _lock:
                    hoy_n = sum(1 for c in E["correspondencias"] if c["dia"] == dia)
                if hoy_n < 3:
                    self._propuesta(dia, bloque, prop, ids)
        for de, tema in confidencias:
            for pid in ids:
                if pid != de:
                    self.hoy(pid, f"{M.nombre(de)} te ha confiado algo en privado ({tema}); no lo lleves a la tertulia sin su permiso.", ctx)
        self.log(dia, bloque, "conversacion", lugar=lugar, quienes=ids, secundario=sec, lineas=lineas,
                 resumen="", recuerdos=recuerdos)
        with _lock:
            E["lugares"][lugar]["carga"] += 1
            texto = " ".join(l["texto"] for l in lineas).lower()
            for l in M.lugares.values():
                if l["corto"].lower() in texto and l["id"] in E["lugares"]:
                    E["lugares"][l["id"]]["carga"] += 1

    def _comprobar_citas(self, dia, bloque, quien, linea):
        if quien not in self.E["agentes"]:
            return
        for sig in set(re.findall(r"AS-\d+-[A-Z0-9]+", linea["texto"].upper())):
            if sig not in self.M.documentos:
                linea["conjetura"] = True
                self.log(dia, bloque, "arbitro", quien=quien, texto=f"Cita {sig}, que no existe en el fondo: queda como conjetura.")
            elif sig not in self.E["agentes"][quien]["leidos"]:
                linea["conjetura"] = True
                self.log(dia, bloque, "arbitro", quien=quien, texto=f"Cita {sig} sin haberlo leído: queda como conjetura.")

    def _aplicar_relaciones(self, rel, ids):
        E = self.E
        for pid, ops in (rel or {}).items():
            if pid not in E["agentes"] or not isinstance(ops, dict):
                continue
            for otro, op in ops.items():
                if otro == pid or (otro not in E["agentes"] and otro not in self.M.secundarios):
                    continue
                r = E["agentes"][pid]["relaciones"].setdefault(otro, {"hecho": "Os conocisteis esta semana.", "opinion": ""})
                r["opinion"] = str(op)[:250]

    def _propuesta(self, dia, bloque, p, ids):
        E, M = self.E, self.M
        lugares = [l for l in (p.get("lugares") or []) if l in M.lugares]
        if not p.get("afirma") or not lugares:
            return
        with _lock:
            cid = f"C{len(E['correspondencias']) + 1}"
            c = {"id": cid, "afirma": str(p["afirma"])[:400], "lugares": lugares[:4], "apoyo": str(p.get("apoyo", ""))[:300],
                 "deja_fuera": str(p.get("deja_fuera", ""))[:300], "propone": p.get("propone") if p.get("propone") in E["agentes"] else ids[0],
                 "dia": dia, "bloque": bloque, "estado": "propuesta", "adhesiones": {}}
            E["correspondencias"].append(c)
        self.log(dia, bloque, "correspondencia", correspondencia=c)

    # ------------------------------------------------------------------ tertulia
    def tertulia(self, dia, bloque, ctx, asistentes):
        M, E = self.M, self.E
        if not asistentes:
            self.log(dia, bloque, "tertulia", asistentes=[], cuestion=E["cuestion"], vacia=True, nota="Nadie acude hoy a la tertulia.")
            return
        if len(asistentes) == 1:
            pid = asistentes[0]
            self.log(dia, bloque, "tertulia", asistentes=asistentes, cuestion=E["cuestion"], vacia=True,
                     nota=f"{M.nombre(pid)} espera solo en el café del Ateneo y acaba hablando con Fermín, el conserje, de otra cosa.")
            self.hoy(pid, "Fuiste a la tertulia y no vino nadie.", ctx)
            return
        n = len(asistentes)
        asistentes = sorted(asistentes)
        objetor = asistentes[E["rotacion"] % n]
        escribano = asistentes[(E["rotacion"] + 1) % n]
        E["rotacion"] += 1
        lineas, ultimo, n = [], {}, 0

        def habla(pid, fase, extra=""):
            nonlocal n
            sis, usu = prompts.turno_tertulia(M, E, pid, asistentes, fase, objetor, escribano, ctx, lineas, extra)
            try:
                r, texto, gesto = self._hablar(sis, usu, "tertulia", pid, {"pid": pid, "fase": fase, "muestras": M.personajes[pid]["muestras"],
                                                                           "otros": [x for x in asistentes if x != pid]})
            except SinPresupuesto:
                raise
            except Exception as e:
                self.log(dia, bloque, "aviso", quien=pid, texto=f"Una intervención no salió ({type(e).__name__}: {str(e)[:100]})")
                n += 1
                return {}
            linea = self._linea(dia, bloque, pid, texto, gesto)
            if linea:
                lineas.append(linea)
            ultimo[pid] = n
            n += 1
            return r

        try:
            # 1. llegada: unos cuantos cuentan algo, o no
            ronda = self.rng.sample(asistentes, min(len(asistentes), 5))
            for pid in ronda:
                habla(pid, "ronda")
            # 2. cada uno sobre la cuestión; el objetor, el último
            orden = [x for x in asistentes if x != objetor]
            self.rng.shuffle(orden)
            for pid in orden + [objetor]:
                habla(pid, "cuestion")
            # 3. réplicas cruzadas, siguiendo a quién se dirige cada uno
            actual = self._siguiente(asistentes, objetor, None, ultimo)
            r = {}
            for k in range(min(6, 2 + len(asistentes))):
                r = habla(actual, "replica")
                actual = self._siguiente(asistentes, actual, r.get("a"), ultimo)
            # 4. el escribano escribe y lee el Libro
            sis, usu = prompts.escribano(M, E, escribano, asistentes, ctx, lineas)
            rl = {}
            for _ in range(2):
                try:
                    rl = self._leer_libro(llamar("literario", sis, usu, "tertulia", 1200, crudo=True, pista={"pid": escribano, "escribano": True}))
                except SinPresupuesto:
                    raise
                except Exception as e:
                    self.log(dia, bloque, "aviso", quien=escribano, texto=f"El Libro no salió ({type(e).__name__}: {str(e)[:100]})")
                if rl.get("nota"):
                    break
        except SinPresupuesto:
            rl = {}
        except Exception as e:
            self.log(dia, bloque, "aviso", texto=f"Tertulia cortada ({type(e).__name__}: {str(e)[:100]})")
            rl = {}
        if len(lineas) < 2:
            return
        if not rl.get("nota"):
            # sin resumen no se inventa uno: la tertulia queda registrada tal cual
            self.log(dia, bloque, "tertulia", asistentes=asistentes, cuestion=E["cuestion"], objetor=objetor, escribano=escribano,
                     lineas=lineas, nota="", valoraciones={}, desacuerdos=[], adhesiones=[], cuestion_manana=E["cuestion"])
            for pid in asistentes:
                self.hoy(pid, f"Tertulia en el Ateneo sobre «{E['cuestion']}».", ctx)
            return
        nota = str(rl["nota"])[:1500]
        if rl.get("nota"):
            lineas.append({"quien": escribano, "texto": f"(lee en voz alta lo que ha escrito en el Libro) {nota}"})
        desac = [str(x)[:300] for x in (rl.get("desacuerdos") or [])][:5]
        for d in desac:
            E["desacuerdos"].append({"dia": dia, "texto": d})
        cuestion = E["cuestion"]
        # 5. cada uno, por su cuenta, valora el resumen y lo que ha oído
        def valorar(pid):
            sis, usu = prompts.valoracion(M, E, pid, asistentes, lineas, nota, escribano)
            return llamar("literario", sis, usu, "tertulia", 1000,
                          pista={"pid": pid, "valoracion": True, "correspondencias": [c["id"] for c in E["correspondencias"]],
                                 "otros": [x for x in asistentes if x != pid]})
        vals = {}
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            futuros = {ex.submit(valorar, pid): pid for pid in asistentes}
            for f in cf.as_completed(futuros):
                try:
                    vals[futuros[f]] = f.result() or {}
                except Exception:
                    vals[futuros[f]] = {}
        cmap = {c["id"]: c for c in E["correspondencias"]}
        val, adh, recuerdos = {}, [], {}
        for pid in asistentes:
            v = vals.get(pid, {})
            if v.get("valoracion"):
                val[pid] = str(v["valoracion"])[:250]
            recuerdos[pid] = str(v.get("recuerdo") or "")[:400]
            for x in v.get("adhesiones") or []:
                c = cmap.get(str(x.get("correspondencia")))
                if c:
                    c["adhesiones"][pid] = str(x.get("postura", ""))[:40]
                    adh.append({"correspondencia": c["id"], "quien": pid, "postura": c["adhesiones"][pid]})
            self._aplicar_relaciones({pid: v.get("opiniones") or {}}, asistentes)
            self._saber(pid, v.get("aprendido"))
            if v.get("apoya"):
                self._apoyar(dia, bloque, ctx, pid, str(v["apoya"]), "después de la tertulia")
            prop = v.get("propuesta")
            if isinstance(prop, dict) and prop.get("afirma"):
                prop["propone"] = pid
                self._propuesta(dia, bloque, prop, asistentes)
        E["cuestion"] = str(rl.get("cuestion_manana") or cuestion)[:300]
        E["libro"].append({"dia": dia, "cuestion": cuestion, "objetor": objetor, "escribano": escribano, "asistentes": asistentes,
                           "nota": nota, "valoraciones": val, "desacuerdos": desac})
        self.log(dia, bloque, "tertulia", asistentes=asistentes, cuestion=cuestion, objetor=objetor, escribano=escribano,
                 lineas=lineas, nota=nota, valoraciones=val, desacuerdos=desac, adhesiones=adh, cuestion_manana=E["cuestion"],
                 recuerdos=recuerdos)
        for pid in asistentes:
            self.hoy(pid, f"Tertulia en el Ateneo sobre «{cuestion}». Te llevas esto: {recuerdos.get(pid) or nota[:200]}", ctx)
            E["agentes"][pid]["estado"]["soledad"] = _clamp(E["agentes"][pid]["estado"]["soledad"] - 2)

    # ------------------------------------------------------------------ anomalías
    def anomalias(self, dia, bloque, ctx):
        M, E = self.M, self.E
        if E["anomalias"] >= config.MAX_ANOMALIAS_SEMANA or E.get("anomalia_dia") == dia:
            return
        for lugar, info in sorted(E["lugares"].items(), key=lambda x: -x[1]["carga"]):
            if info["carga"] < config.UMBRAL_CARGA:
                break
            rep = M.lugares[lugar].get("anomalias") or []
            presentes = [p for p, a in E["agentes"].items() if a["lugar"] == lugar and a.get("accion") != "duerme"]
            if not rep or not presentes or self.rng.random() > 0.25:
                continue
            try:
                sis, usu = prompts.anomalia(M, E, lugar, presentes, rep, ctx)
                r = llamar("literario", sis, usu, "anomalia", 1300, pista={"ids": presentes, "rep": rep})
            except Exception:
                return
            E["anomalias"] += 1
            E["anomalia_dia"] = dia
            info["carga"] = 0
            perc = {k: str(v)[:400] for k, v in (r.get("percepciones") or {}).items() if k in presentes}
            self.log(dia, bloque, "anomalia", lugar=lugar, presentes=presentes, descripcion=str(r.get("descripcion", ""))[:800], percepciones=perc)
            for p in presentes:
                e = E["agentes"][p]["estado"]
                e["inquietud"] = _clamp(e["inquietud"] + 2)
                e["apertura"] = _clamp(e["apertura"] + 1)
                self.hoy(p, f"En {M.corto(lugar)} ocurre algo que no sabes explicar: {perc.get(p, r.get('descripcion', ''))}", ctx)
            return

    # ------------------------------------------------------------------ noche
    def _noche_uno(self, pid, ctx):
        sis, usu = prompts.noche(self.M, self.E, pid, ctx)
        return llamar("literario", sis, usu, "noche", 2800, pista={"pid": pid, "personajes": list(self.M.personajes)})

    def fase_nocturna(self, dia, ctx):
        M, E = self.M, self.E
        try:
            sus = externo.recoger_susurros({pid: p["nombre"] for pid, p in M.personajes.items()})
        except Exception:
            sus = {}
        for pid, (texto, autor, num) in sus.items():
            E["agentes"][pid]["susurro"] = texto
            self.log(dia, "sueno", "susurro", quien=pid, texto=texto, autor=autor, nota_github=num)
        resultados = {}
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            futuros = {ex.submit(self._noche_uno, pid, ctx): pid for pid in E["agentes"]}
            for f in cf.as_completed(futuros):
                pid = futuros[f]
                try:
                    resultados[pid] = f.result()
                except Exception as e:
                    self.log(dia, "sueno", "aviso", quien=pid, texto=f"Noche sin diario ({type(e).__name__})")
        for pid, a in E["agentes"].items():
            r = resultados.get(pid)
            if r:
                diario = str(r.get("diario", ""))[:2500]
                a["diario"].append({"dia": dia, "texto": diario})
                self.log(dia, "sueno", "diario", quien=pid, texto=diario)
                for k, v in (r.get("estado") or {}).items():
                    if k in a["estado"]:
                        a["estado"][k] = _clamp(v)
                for c in r.get("convicciones") or []:
                    texto, cambio = str(c.get("texto", ""))[:300], str(c.get("cambio", ""))
                    if not texto:
                        continue
                    existente = next((x for x in a["convicciones"] if x["texto"][:40] == texto[:40]), None)
                    if existente is None:
                        existente = {"texto": texto, "historial": []}
                        a["convicciones"].append(existente)
                    existente["historial"].append({"dia": dia, "cambio": cambio, "motivo": str(c.get("motivo", ""))[:300]})
                    if cambio == "abandonada":
                        existente["abandonada"] = True
                    self.log(dia, "sueno", "conviccion", quien=pid, texto=texto, cambio=cambio, motivo=c.get("motivo", ""))
                for otro, op in (r.get("relaciones") or {}).items():
                    if otro in E["agentes"] and otro != pid:
                        rel = a["relaciones"].setdefault(otro, {"hecho": "Os conocisteis esta semana.", "opinion": ""})
                        rel["opinion"] = str(op)[:250]
                a["sueno"] = str(r.get("sueno", ""))[:1500]
                a["plan"] = str(r.get("plan", ""))[:250]
                self.log(dia, "sueno", "sueno", quien=pid, texto=a["sueno"], susurro=bool(a.get("susurro")))
            else:
                a["sueno"] = ""
            a["hoy"] = []
            a["contar_sueno"] = None
            a["pensamiento"] = ""
            a["accion"] = "duerme"
            a["lugar"] = M.personajes[pid]["casa"]
            a["ausente_hasta"] = None
        self.llegadas(dia)
        self._revisar_iniciativas(dia)
        self.cronica(dia, ctx)
        for info in E["lugares"].values():
            info["carga"] = round(info["carga"] * 0.7, 2)
        for f in ("multitud", "torre_abierta"):
            E["flags"].pop(f, None)
        if dia >= config.DIAS:
            self.ensayos_finales(dia)
            E["terminado"] = True
            self.log(dia, "sueno", "fin", texto="Termina la semana en Suer.")

    # ------------------------------------------------------------------ ensayos
    # ------------------------------------------------------------------ visiones
    def visiones(self, dia, bloque, ctx):
        M, E = self.M, self.E
        log_v = E.setdefault("visiones", [])
        if len(log_v) >= config.MAX_VISIONES_SEMANA or sum(1 for v in log_v if v["dia"] == dia) >= config.MAX_VISIONES_DIA:
            return
        candidatos = []
        for pid, a in E["agentes"].items():
            if a.get("accion") == "duerme" or a["lugar"] not in M.lugares:
                continue
            if sum(1 for v in log_v if v["quien"] == pid) >= config.MAX_VISIONES_PERSONA or any(v["quien"] == pid and v["dia"] == dia for v in log_v):
                continue
            st = a["estado"]
            prob = config.VISION_PROB * max(0.2, 1 + 0.12 * (st["inquietud"] - 5) + 0.12 * (st["apertura"] - 5))
            if bloque in ("alba", "crepusculo", "noche"):
                prob *= 1.6
            if a.get("accion") in ("contemplar", "excursion"):
                prob *= 1.5
            prob *= 1 + min(E["lugares"].get(a["lugar"], {}).get("carga", 0), 20) / 20
            if self.rng.random() < prob:
                candidatos.append(pid)
        if not candidatos:
            return
        pid = self.rng.choice(candidatos)
        lugar = E["agentes"][pid]["lugar"]
        previas = [v["titulo"] for v in log_v]
        try:
            sis, usu = prompts.vision(M, E, pid, lugar, ctx, previas)
            r = llamar("literario", sis, usu, "vision", 1400, pista={"pid": pid})
        except Exception as e:
            self.log(dia, bloque, "aviso", quien=pid, texto=f"Visión no generada ({type(e).__name__})")
            return
        texto = str(r.get("texto") or "").strip()
        if not texto:
            return
        titulo, huella = str(r.get("titulo") or "Sin nombre")[:80], str(r.get("huella") or "")[:300]
        st = E["agentes"][pid]["estado"]
        ef = r.get("efecto") or {}
        for k, lo, hi in (("inquietud", -2, 3), ("apertura", -1, 3), ("energia", -3, 1)):
            st[k] = _clamp(st[k] + _clamp(ef.get(k, 0), lo, hi))
        log_v.append({"dia": dia, "bloque": bloque, "quien": pid, "titulo": titulo})
        if lugar in E["lugares"]:
            E["lugares"][lugar]["carga"] += 2
        self.log(dia, bloque, "vision", quien=pid, lugar=lugar, titulo=titulo, texto=texto[:2000], huella=huella)
        self.hoy(pid, f"En {M.corto(lugar)} has vivido algo que nadie más ha visto: {texto[:500]} Te queda esto: {huella} "
                      "Decides tú si lo cuentas, a quién y cómo.", ctx)

    # ------------------------------------------------------------------ llegadas
    def llegadas(self, dia):
        M, E = self.M, self.E
        nuevos = E.setdefault("nuevos", {})
        if len(nuevos) >= config.MAX_LLEGADAS or dia >= config.DIAS - 1 or E.get("ensayo") and dia > 1:
            return
        partes = self._resumen_dia(dia)
        publicos = [l["id"] for l in M.lugares.values() if l.get("publico") and l["tipo"] not in ("casa", "masia", "montana") and not l.get("vacio")]
        try:
            sis, usu = prompts.llegada(M, E, dia, "\n".join(partes[-25:]) or "Un día tranquilo.", publicos)
            r = llamar("literario", sis, usu, "llegada", 1300, pista={})
        except Exception as e:
            self.log(dia, "sueno", "aviso", texto=f"Sin decisión sobre llegadas ({type(e).__name__})")
            return
        p = r.get("persona") if r.get("llega") else None
        if not isinstance(p, dict) or not p.get("nombre"):
            return
        bloques = {b[0] for b in config.BLOQUES} - {"sueno"}
        donde = {}
        for l, bl in (p.get("donde") or {}).items():
            if l in publicos and isinstance(bl, list):
                ok = [b for b in bl if b in bloques]
                if ok:
                    donde[l] = ok
        if not donde:
            donde = {"cafe": ["manana", "tarde"]}
        base = unicodedata.normalize("NFD", p["nombre"].split()[0].lower())
        base = "".join(c for c in base if c.isalnum() and unicodedata.category(c) != "Mn") or "forastero"
        sid, k = base, 2
        while sid in M.secundarios or sid in M.personajes or sid in M.lugares:
            sid, k = f"{base}{k}", k + 1
        hexa = re.compile(r"^#[0-9a-fA-F]{6}$")
        asp = p.get("aspecto") or {}
        por_defecto = {"capa": "#7a6a9a", "pelo": "#4a3a2a", "piel": "#e2b694"}
        aspecto = {c: (asp.get(c) if isinstance(asp.get(c), str) and hexa.match(asp.get(c)) else por_defecto[c]) for c in por_defecto}
        nuevo = {"id": sid, "nombre": str(p["nombre"])[:60], "papel": str(p.get("papel") or "")[:140], "motivo": str(p.get("motivo") or "")[:300],
                 "sabe": str(p.get("sabe") or "")[:500], "voz": str(p.get("voz") or "")[:200], "donde": donde, "aspecto": aspecto,
                 "dia_llegada": dia, "desde": [dia + 1, "alba"], "nuevo": True}
        nuevos[sid] = nuevo
        M.secundarios[sid] = nuevo
        E["secundarios_activos"].append(sid)
        self.log(dia, "sueno", "llegada", quien=sid, persona=nuevo)

    def _resumen_dia(self, dia, diarios=False):
        M = self.M
        partes = []
        try:
            eventos = [json.loads(l) for l in F_EVENTOS.read_text(encoding="utf-8").splitlines() if l.strip()]
        except FileNotFoundError:
            eventos = []
        for e in eventos:
            if e.get("dia") != dia:
                continue
            t = e.get("tipo")
            if t == "conversacion":
                rec = "; ".join(f"{M.nombre(k).split()[0]}: {v}" for k, v in (e.get("recuerdos") or {}).items() if v)[:400]
                partes.append(f"- Conversación en {M.corto(e['lugar'])} entre {', '.join(M.nombre(x) for x in e['quienes'] + ([e['secundario']] if e.get('secundario') else []))}. {rec}")
            elif t == "tertulia" and e.get("nota"):
                partes.append(f"- Tertulia sobre «{e.get('cuestion', '')}»: {e['nota']} Desacuerdos: {'; '.join(e.get('desacuerdos') or [])}")
            elif t == "anomalia":
                partes.append(f"- Algo extraño en {M.corto(e['lugar'])}: {e.get('descripcion', '')[:300]}")
            elif t == "vision":
                partes.append(f"- Visión de {M.nombre(e['quien'])} en {M.corto(e['lugar'])} («{e.get('titulo', '')}»): {e.get('huella', '')}")
            elif t == "correspondencia":
                partes.append(f"- Idea que circula: {e['correspondencia']['afirma']} (la propone {M.nombre(e['correspondencia']['propone'])})")
            elif t == "evento":
                partes.append(f"- {e.get('titulo', '')}: {e.get('texto', '')}")
            elif t == "archivo" and e.get("pregunta"):
                partes.append(f"- {M.nombre(e['quien'])} lee en el archivo {', '.join(e.get('leidos') or [])} y se queda con: {e['pregunta']}")
            elif t in ("iniciativa", "inauguracion"):
                partes.append(f"- {e.get('texto', '')[:300]}")
            elif t == "llegada":
                partes.append(f"- Aparece en Suer {e['persona']['nombre']}, {e['persona']['papel']}.")
            elif t == "diario" and diarios:
                partes.append(f"- Diario de {M.nombre(e['quien'])}: {e.get('texto', '')[:500]}")
        return partes

    # ------------------------------------------------------------------ crónica del día (para quien mira, no para ellos)
    def cronica(self, dia, ctx):
        partes = self._resumen_dia(dia, diarios=True)
        if not partes:
            return
        try:
            sis, usu = prompts.cronica(self.M, self.E, dia, ctx, "\n".join(partes)[:16000])
            r = llamar("literario", sis, usu, "cronica", 2200, pista={"dia": dia})
        except Exception as e:
            self.log(dia, "sueno", "aviso", texto=f"Crónica del día no escrita ({type(e).__name__}: {str(e)[:100]})")
            return
        texto = str(r.get("texto") or "").strip()
        if texto:
            self.log(dia, "sueno", "cronica", titulo=str(r.get("titulo") or f"Día {dia}")[:160], texto=texto[:4000],
                     destacados=[str(x)[:200] for x in (r.get("destacados") or [])][:5])

    # ------------------------------------------------------------------ iniciativas
    def _ini(self, iid):
        return next((i for i in self.E["iniciativas"] if i["id"] == iid), None)

    def _abrir_local(self, lid, v):
        l = self.M.lugares.get(lid)
        if not l:
            return
        l.update({"nombre": v["nombre"], "corto": v["corto"], "vacio": False, "funcion": v.get("funcion", l["funcion"]),
                  "horario": {"bloques": ["manana", "mediodia", "comida", "tarde", "crepusculo"]}, "temas": ["iniciativa", v["corto"]],
                  "detalles": (v.get("piezas") or []) + l.get("detalles", [])[:1]})

    def iniciativa(self, dia, bloque, ctx, pid, d):
        M, E = self.M, self.E
        if not isinstance(d, dict):
            return
        paso = str(d.get("paso") or "").strip()[:300]
        ini = self._ini(str(d.get("id") or ""))
        if ini and ini["estado"] in ("en marcha",):
            if pid != ini["impulsa"] and pid not in ini["apoyos"]:
                self._apoyar(dia, bloque, ctx, pid, ini["id"], paso or "se suma")
            else:
                self._avanzar(dia, bloque, ctx, ini, pid, paso or "trabaja en ella")
            return
        # nueva
        activas = [i for i in E["iniciativas"] if i["estado"] == "en marcha"]
        if any(i["impulsa"] == pid for i in activas):
            ini = next(i for i in activas if i["impulsa"] == pid)
            self._avanzar(dia, bloque, ctx, ini, pid, paso or "sigue con lo suyo")
            return
        if len(activas) >= config.MAX_INICIATIVAS_ACTIVAS or not d.get("nombre"):
            return
        parecida = next((i for i in activas if i["nombre"].strip().lower() == str(d["nombre"]).strip().lower()), None)
        if parecida:
            self._apoyar(dia, bloque, ctx, pid, parecida["id"], paso or "se suma")
            return
        local = d.get("local") if d.get("local") in M.lugares and M.lugares[d.get("local")].get("vacio") else None
        if local and any(i.get("local") == local and i["estado"] != "abandonada" for i in E["iniciativas"]):
            local = None
        ini = {"id": f"I{len(E['iniciativas']) + 1}", "nombre": str(d["nombre"])[:120], "que": str(d.get("que") or "")[:400],
               "impulsa": pid, "apoyos": [], "local": local, "progreso": 1, "objetivo": 3 + (1 if local else 0) + self.rng.randint(0, 1),
               "estado": "en marcha", "dia_inicio": dia, "ultimo_avance": dia, "obstaculo": None, "historial": []}
        E["iniciativas"].append(ini)
        texto = f"{M.nombre(pid)} se propone crear «{ini['nombre']}»{' en ' + M.corto(local) if local else ''}: {ini['que']} {paso}".strip()
        ini["historial"].append({"dia": dia, "bloque": bloque, "texto": texto, "quien": pid})
        self.log(dia, bloque, "iniciativa", quien=pid, iniciativa=ini["id"], fase="nueva", nombre=ini["nombre"], texto=texto)
        self.hoy(pid, f"Has decidido poner en marcha «{ini['nombre']}». {paso}", ctx)

    def _avanzar(self, dia, bloque, ctx, ini, pid, paso):
        M = self.M
        if any(h.get("quien") == pid and h["dia"] == dia for h in ini["historial"]):
            return  # una vez al día por persona
        ini["progreso"] += 1
        ini["ultimo_avance"] = dia
        if ini.get("obstaculo") and pid == ini["impulsa"]:
            paso += f" (y se ocupa de esto: {ini['obstaculo']})"
            ini["obstaculo"] = None
        texto = f"{M.nombre(pid)} trabaja en «{ini['nombre']}»: {paso}"
        ini["historial"].append({"dia": dia, "bloque": bloque, "texto": texto, "quien": pid})
        self.log(dia, bloque, "iniciativa", quien=pid, iniciativa=ini["id"], fase="avance", nombre=ini["nombre"], texto=texto,
                 progreso=ini["progreso"], objetivo=ini["objetivo"])
        self.hoy(pid, f"Dedicas un rato a «{ini['nombre']}»: {paso}", ctx)
        if ini["progreso"] >= ini["objetivo"] and not ini.get("obstaculo"):
            self._inaugurar(dia, bloque, ctx, ini)

    def _apoyar(self, dia, bloque, ctx, pid, iid, como):
        M, E = self.M, self.E
        ini = self._ini(iid)
        if not ini or ini["estado"] != "en marcha" or pid == ini["impulsa"] or pid in ini["apoyos"] or pid not in E["agentes"]:
            return
        ini["apoyos"].append(pid)
        texto = f"{M.nombre(pid)} se suma a «{ini['nombre']}» ({como})."
        ini["historial"].append({"dia": dia, "bloque": bloque, "texto": texto, "quien": pid})
        ini["progreso"] += 1
        ini["ultimo_avance"] = dia
        self.log(dia, bloque, "iniciativa", quien=pid, iniciativa=ini["id"], fase="apoyo", nombre=ini["nombre"], texto=texto,
                 progreso=ini["progreso"], objetivo=ini["objetivo"])
        self.hoy(pid, f"Te has sumado a «{ini['nombre']}», que impulsa {M.nombre(ini['impulsa'])}.", ctx)
        self.hoy(ini["impulsa"], f"{M.nombre(pid)} se ha sumado a «{ini['nombre']}».", ctx)
        if ini["progreso"] >= ini["objetivo"] and not ini.get("obstaculo"):
            self._inaugurar(dia, bloque, ctx, ini)

    def _obstaculos(self, dia, ctx):
        M, E = self.M, self.E
        for ini in E.get("iniciativas", []):
            if ini["estado"] != "en marcha" or ini.get("obstaculo") or self.rng.random() > (0.3 if ini.get("local") else 0.15):
                continue
            opciones = ["Falta dinero: hay que poner algo de cada uno o buscarlo.", "Alguien tiene que hablar con el Ayuntamiento: Xavier Prats dice que «lo mirará»."]
            if ini.get("local"):
                opciones += [f"El dueño de {M.corto(ini['local'])} quiere cobrar más de lo hablado.", f"Hay una gotera en {M.corto(ini['local'])} y hay que arreglarla antes de abrir.",
                             "Piden un papel del Registro que nadie tiene."]
            else:
                opciones += ["Nadie se pone de acuerdo en el nombre.", "La imprenta tarda más de lo previsto."]
            ini["obstaculo"] = self.rng.choice(opciones)
            ini["objetivo"] += 1
            texto = f"Un problema con «{ini['nombre']}»: {ini['obstaculo']}"
            ini["historial"].append({"dia": dia, "bloque": "alba", "texto": texto})
            self.log(dia, "alba", "iniciativa", quien=ini["impulsa"], iniciativa=ini["id"], fase="obstaculo", nombre=ini["nombre"], texto=texto)
            self.hoy(ini["impulsa"], texto, ctx)

    def _revisar_iniciativas(self, dia):
        for ini in self.E.get("iniciativas", []):
            if ini["estado"] == "en marcha" and dia - ini["ultimo_avance"] >= 2:
                ini["estado"] = "abandonada"
                texto = f"«{ini['nombre']}» se queda en nada: hace días que nadie la mueve."
                ini["historial"].append({"dia": dia, "bloque": "sueno", "texto": texto})
                self.log(dia, "sueno", "iniciativa", quien=ini["impulsa"], iniciativa=ini["id"], fase="abandonada", nombre=ini["nombre"], texto=texto)

    def _inaugurar(self, dia, bloque, ctx, ini):
        M, E = self.M, self.E
        if sum(1 for i in E["iniciativas"] if i["estado"] == "inaugurada") >= config.MAX_INAUGURACIONES:
            return
        try:
            sis, usu = prompts.inauguracion(M, E, ini, ctx)
            r = llamar("literario", sis, usu, "inauguracion", 1400, pista={"nombre": ini["nombre"]})
        except Exception as e:
            self.log(dia, bloque, "aviso", texto=f"Inauguración aplazada ({type(e).__name__}: {str(e)[:100]})")
            return
        ini["estado"] = "inaugurada"
        ini["dia_inauguracion"] = dia
        piezas = [str(x)[:160] for x in (r.get("piezas") or [])][:5]
        interior = r.get("interior") if r.get("interior") in ("museo", "sala", "taller", "club") else "sala"
        corto = str(r.get("nombre_corto") or ini["nombre"])[:40]
        texto = str(r.get("texto") or "")[:1500]
        if ini.get("local"):
            v = {"nombre": ini["nombre"], "corto": corto, "interior": interior, "piezas": piezas, "iniciativa": ini["id"],
                 "funcion": f"{ini['que']} (lo impulsa {M.nombre(ini['impulsa'])})"}
            E["locales"][ini["local"]] = v
            self._abrir_local(ini["local"], v)
            if ini["local"] in E["lugares"]:
                E["lugares"][ini["local"]]["carga"] += 3
        ini["historial"].append({"dia": dia, "bloque": bloque, "texto": f"Se inaugura «{ini['nombre']}»."})
        self.log(dia, bloque, "inauguracion", quien=ini["impulsa"], iniciativa=ini["id"], nombre=ini["nombre"], corto=corto, local=ini.get("local"),
                 interior=interior, piezas=piezas, texto=texto, apoyos=ini["apoyos"])
        for p in [ini["impulsa"]] + ini["apoyos"]:
            self.hoy(p, f"Hoy se inaugura «{ini['nombre']}», en lo que has puesto tu tiempo. {texto[:300]}", ctx)
            E["agentes"][p]["estado"]["animo"] = _clamp(E["agentes"][p]["estado"]["animo"] + 1)

    def _material(self, pid):
        notas, convs, terts, anom = [], [], [], []
        try:
            eventos = [json.loads(l) for l in F_EVENTOS.read_text(encoding="utf-8").splitlines() if l.strip()]
        except FileNotFoundError:
            eventos = []
        for e in eventos:
            t = e.get("tipo")
            if t == "nota" and e.get("quien") == pid:
                notas.append(f"- Día {e['dia']}, {self.M.corto(e['lugar'])}: {e['texto']}")
            elif t == "obra" and e.get("quien") == pid:
                notas.append(f"- Día {e['dia']}, obra «{e.get('titulo', '')}»: {e['texto']}")
            elif t == "conversacion" and pid in e.get("quienes", []):
                otros = [self.M.nombre(x) for x in e["quienes"] if x != pid] + ([self.M.nombre(e["secundario"])] if e.get("secundario") else [])
                suyas = [l["texto"] for l in e["lineas"] if l["quien"] == pid][:2]
                rec = (e.get("recuerdos") or {}).get(pid) or e.get("resumen", "")
                convs.append(f"- Día {e['dia']}, con {', '.join(otros)} en {self.M.corto(e['lugar'])}: {rec} (dijo: «{' / '.join(suyas)}»)")
            elif t == "tertulia" and pid in e.get("asistentes", []) and not e.get("vacia"):
                terts.append(f"- Día {e['dia']}: «{e.get('cuestion', '')}». {e.get('nota', '')} Se llevó: {(e.get('recuerdos') or {}).get(pid, '')}")
            elif t == "anomalia" and pid in e.get("presentes", []):
                anom.append(f"- Día {e['dia']}, {self.M.corto(e['lugar'])}: {e.get('percepciones', {}).get(pid) or e.get('descripcion', '')}")
            elif t == "vision" and e.get("quien") == pid:
                anom.append(f"- Día {e['dia']}, {self.M.corto(e['lugar'])}, una experiencia que solo vivió {self.M.nombre(pid)}: {e.get('texto', '')} Le quedó: {e.get('huella', '')}")
        return {"notas": "\n".join(notas[-18:]), "conversaciones": "\n".join(convs[-16:]),
                "tertulias": "\n".join(terts), "anomalias": "\n".join(anom)}

    @staticmethod
    def _archivo_nombre(nombre):
        s = unicodedata.normalize("NFD", nombre)
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        return "Suer_ensayo_" + "_".join(s.split())

    @staticmethod
    def _leer_ensayo(r):
        if "_texto" not in r:
            return r
        t = r["_texto"].replace("\r", "")
        cab, _, cuerpo = t.partition("\n---")
        if not cuerpo.strip():
            cab, cuerpo = "", t
        d = {"ensayo": cuerpo.strip("-\n ")}
        for linea in cab.splitlines():
            k, _, v = linea.partition(":")
            k = unicodedata.normalize("NFD", k).encode("ascii", "ignore").decode().strip().upper()
            if k == "TITULO":
                d["titulo"] = v.strip().strip("«»\"*")
            elif k == "SUBTITULO":
                d["subtitulo"] = v.strip().strip("«»\"*")
            elif k == "LUGARES":
                d["lugares"] = [x.strip() for x in v.split(",") if x.strip()]
        return d

    def _ensayo_uno(self, pid):
        sis, usu = prompts.ensayo(self.M, self.E, pid, self._material(pid))
        ultimo = None
        for _ in range(2):
            try:
                r = self._leer_ensayo(llamar("literario", sis, usu, "ensayo", 5000, crudo=True,
                                              pista={"pid": pid, "nombre": self.M.personajes[pid]["nombre"]}))
                if len(str(r.get("ensayo", "")).split()) > 150:
                    return r
                ultimo = RuntimeError("ensayo demasiado corto")
            except SinPresupuesto:
                raise
            except Exception as e:
                ultimo = e
        raise ultimo

    def ensayos_finales(self, dia):
        M, E = self.M, self.E
        carpeta = REGISTRO / "ensayos"
        carpeta.mkdir(parents=True, exist_ok=True)
        resultados = {}
        with cf.ThreadPoolExecutor(max_workers=4) as ex:
            futuros = {ex.submit(self._ensayo_uno, pid): pid for pid in E["agentes"]}
            for f in cf.as_completed(futuros):
                pid = futuros[f]
                try:
                    resultados[pid] = f.result()
                except Exception as e:
                    self.log(dia, "sueno", "aviso", quien=pid, texto=f"Ensayo no generado ({type(e).__name__}: {str(e)[:120]})")
        todos = [("Title", "Ensayos de Suer", False),
                 ("Subtitle", "Ocho psicogeógrafos escriben la ciudad al final de una semana", False),
                 ("Autor", f"Semana que empezó el {E['inicio']}", False)]
        for pid in M.personajes:
            r = resultados.get(pid)
            if not r:
                continue
            p = M.personajes[pid]
            titulo = str(r.get("titulo") or "Sin título")[:160]
            sub = str(r.get("subtitulo") or "")[:240]
            parrafos = [x.strip() for x in str(r.get("ensayo", "")).replace("\r", "").split("\n") if x.strip()]
            palabras = sum(len(x.split()) for x in parrafos)
            nombre = self._archivo_nombre(p["nombre"])
            autor = f"{p['nombre']}, {p['apodo']} · {p['oficio']} · Suer"
            bloques = [("Title", titulo, False), ("Subtitle", sub, False), ("Autor", autor, False)]
            bloques += [("Cuerpo", x, False) for x in parrafos]
            bloques.append(("Nota", "Ensayo escrito por un personaje de ficción en la simulación Suer, generado con inteligencia artificial a partir de lo que vivió durante la semana.", False))
            docx_simple.escribir(carpeta / f"{nombre}.docx", bloques, titulo=titulo, autor=p["nombre"])
            todos += [("Title", titulo, True), ("Subtitle", sub, False), ("Autor", autor, False)] + [("Cuerpo", x, False) for x in parrafos]
            datos = {"quien": pid, "titulo": titulo, "subtitulo": sub, "parrafos": parrafos, "palabras": palabras,
                     "lugares": [l for l in (r.get("lugares") or []) if l in M.lugares], "word": f"registro/ensayos/{nombre}.docx"}
            (carpeta / f"{pid}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
            self.log(dia, "sueno", "ensayo", **{k: v for k, v in datos.items() if k != "parrafos"})
        if resultados:
            todos.append(("Nota", "Ensayos escritos por personajes de ficción en la simulación Suer, generados con inteligencia artificial.", False))
            docx_simple.escribir(carpeta / "Suer_ensayos_completos.docx", todos, titulo="Ensayos de Suer", autor="Suer")
