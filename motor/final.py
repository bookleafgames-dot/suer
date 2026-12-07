"""La mañana final de Suer: sesión de clausura en el Ateneo, un suceso y el epílogo.

Se ejecuta una sola vez, después de la semana: python -m motor.main final
Ocurre el lunes siguiente (día 8), en el momento de la mañana, y no hay más.
"""
import concurrent.futures as cf
import json

from . import config, docx_simple, prompts
from .estado import F_EVENTOS, REGISTRO
from .llm import SinPresupuesto, llamar
from .sim import _clamp

DIA, BLOQUE = 8, "manana"

NOTICIAS = [
    {"seccion": "Ciudad", "titulo": "Urbanismo aplaza el derribo del pabellón 6",
     "texto": "El Ayuntamiento suspende las obras del Sanatorio hasta tener un informe técnico. Una prueba con georradar ha encontrado un hueco "
              "bajo la galería de poniente que no figura en ningún plano. El concejal Xavier Prats habla de «un trámite» y de «semanas, no meses»."},
    {"seccion": "Cultura", "titulo": "El Ateneo cierra la semana con una sesión abierta",
     "texto": "La archivera Remei Gual convoca esta mañana a los habituales de la tertulia para devolver las cajas consultadas estos días "
              "y cerrar el Libro de la semana. Habrá café."},
    {"seccion": "Rumores", "titulo": "Trece campanadas, otra vez",
     "texto": "Varios vecinos aseguran que el reloj de Santa María volvió a dar trece campanadas anoche. El padre Joaquín dice que es el viento."},
]

HECHOS_SUCESO = (
    "Lo que pasa, y que no se puede cambiar: hacia las once, como el miércoles y el jueves, vuelve el ruido detrás de la puerta de las calderas, "
    "parecido a un aplauso o a lluvia sobre chapa. Hoy dura más. Remei se acuerda del inventario de llaves de 1950 (AS-1-14): la llave de la "
    "escalera de las calderas no consta desde 1936, pero en el cajón del secretario se guardaba, en una caja de lata, una llave grande de hierro "
    "sin destino conocido, hallada en 1913. Va a buscarla y la caja sigue allí. Dentro está la llave y una hoja doblada: la hoja que faltaba en el "
    "informe de 1913 (AS-7-05), con una misma palabra escrita muchas veces en letras que nadie reconoce, y en una esquina el dibujo pequeño de una "
    "torre con seis caras, una de ellas sombreada. La llave entra en la cerradura de las calderas y gira. Detrás hay una escalera que baja; sube un "
    "aire frío que huele a agua de río, aunque la rambla está seca. El ruido ha parado."
)


def _sistema_narrador(M):
    return prompts.sistema(M)


def _semana_de(sim, pid):
    """Lo que cada uno se lleva de la semana, para que sus conclusiones sean suyas."""
    E = sim.E
    a = E["agentes"][pid]
    diarios = [d["texto"] for d in a.get("diario", [])][-2:]
    conv = a.get("convicciones") or sim.M.personajes[pid].get("convicciones", [])
    return (f"Lo último de tu diario:\n" + "\n".join(f"- {d[:600]}" for d in diarios) + "\n"
            f"Tus convicciones ahora: {'; '.join(c if isinstance(c, str) else str(c) for c in conv[:6])}\n"
            f"Lo que has leído en el archivo:\n{prompts.fmt_cuaderno(sim.M, a, 10)}")


def _turno(sim, pid, asistentes, fase, lineas, extra=""):
    M, E = sim.M, sim.E
    otros = ", ".join(f"{M.nombre(o)} (id {o})" for o in asistentes if o != pid)
    fases = {
        "conclusion": "Remei pide que cada uno diga qué se lleva de esta semana y qué cree ahora, con lo que sabe y lo que no. "
                      "Habla de lo tuyo: lo que viste, lo que leíste, lo que cambió en ti o no cambió. Sin discursos.",
        "replica": "Ahora se contesta: a alguien que ha dicho algo que te toca, para bien o para mal.",
        "decidir": "Acaba de pasar lo de la llave y la puerta (está más abajo). Di qué haces: si bajas o no, y por qué, con tus palabras.",
        "abajo": "Has bajado. Abajo hay un muro de piedra más viejo que el edificio. Pones la mano en él, como hicieron en 1911. "
                 "Di lo que oyes o sientes, si oyes algo; puede no ser nada. Es tuyo, no tiene por qué parecerse a lo de los demás.",
        "arriba": "No has bajado. Te quedas arriba con los que tampoco bajan, mirando la puerta abierta. Di lo que piensas o haces mientras.",
        "cierre": "Ya han subido todos y Remei va a cerrar la puerta. Antes, una última cosa: qué haces con la llave, con la hoja, con la semana. "
                  "Una o dos frases; es lo último que dirás en esta historia.",
    }
    partes = [f"Lunes 7 de diciembre, por la mañana. Sala de lectura del Ateneo de Suer: sesión de clausura de la semana, convocada por Remei Gual. "
              f"Sirve Fermín, el conserje. Tiempo: {sim.ctx['tiempo_texto']}.",
              "Lo que dice hoy Suer Digital: " + " ".join(f"«{n['titulo']}»: {n['texto']}" for n in NOTICIAS),
              f"En la sala contigo: {otros}."]
    if pid in E["agentes"]:
        partes += [prompts.persona_ahora(M, E, pid, asistentes), _semana_de(sim, pid)]
    if extra:
        partes.append(extra)
    partes += [f"Lo que se ha dicho esta mañana:\n{prompts.fmt_transcripcion(M, pid, lineas)}", fases[fase],
               prompts.FORMA_TURNO.replace("(de 1 a 60 palabras)", "(de 1 a 80 palabras)")]
    sis = prompts.sistema_persona(M, pid) if pid in E["agentes"] else prompts.sistema_secundario(M, pid)
    return sim._hablar(sis, "\n\n".join(partes), "final", pid, {"pid": pid, "fase": fase, "muestras": M.personajes.get(pid, {}).get("muestras"),
                                                                 "otros": [x for x in asistentes if x != pid]})


def _narrar(sim, encargo, max_tokens=900):
    sis = _sistema_narrador(sim.M)
    usu = (encargo + "\n\nEscribe como un buen narrador de la ciudad: claro, concreto, sensorial, sin solemnidad ni explicaciones. "
           "No expliques qué es nada ni resuelvas el misterio.\nJSON: {\"texto\": \"...\"}")
    r = llamar("literario", sis, usu, "final", max_tokens, pista={"narrar": True})
    return str(r.get("texto") or "").strip()


def _hablar_y_apuntar(sim, pid, asistentes, fase, lineas, extra=""):
    try:
        r, texto, gesto = _turno(sim, pid, asistentes, fase, lineas, extra)
    except SinPresupuesto:
        raise
    except Exception as e:
        sim.log(DIA, BLOQUE, "aviso", quien=pid, texto=f"Una intervención no salió ({type(e).__name__}: {str(e)[:100]})")
        return {}, None
    linea = sim._linea(DIA, BLOQUE, pid, texto, gesto)
    if linea:
        lineas.append(linea)
    return r, linea


def ejecutar_final(sim):
    M, E = sim.M, sim.E
    log = sim.log
    if "D8-manana" in E["hechos"]:
        print("El final ya está escrito.")
        return
    ctx = sim.contexto(DIA, BLOQUE)
    ctx["noticias"] = NOTICIAS
    sim.ctx = ctx
    ocho = list(E["agentes"].keys())
    for pid in ocho:
        E["agentes"][pid]["lugar"] = "ateneo"
        E["agentes"][pid]["accion"] = "tertulia"
        E["agentes"][pid]["hoy"] = []
    asistentes = ocho + ["remei", "isaac"]
    log(DIA, BLOQUE, "bloque", texto="Lunes por la mañana: sesión de clausura en el Ateneo.")
    E["noticias"][str(DIA)] = NOTICIAS
    log(DIA, BLOQUE, "noticias", noticias=NOTICIAS)
    log(DIA, BLOQUE, "evento", titulo="Sesión de clausura en el Ateneo", lugar="ateneo",
        texto="Remei Gual convoca a todos en la sala de lectura para devolver las cajas y cerrar el Libro de la semana.")
    log(DIA, BLOQUE, "posiciones", agentes={p: {"lugar": "ateneo", "accion": "tertulia", "estado": E["agentes"][p]["estado"]} for p in ocho},
        secundarios={"remei": "ateneo", "isaac": "ateneo", "pep": "cafe"})

    # 1. conclusiones
    l1 = []
    _hablar_y_apuntar(sim, "remei", asistentes, "conclusion", l1,
                      "Tú abres la sesión: das la bienvenida, devuelves las cajas a su sitio en voz alta y pides a cada uno sus conclusiones.")
    orden = ocho[:]
    sim.rng.shuffle(orden)
    for pid in orden:
        _hablar_y_apuntar(sim, pid, asistentes, "conclusion", l1)
    actual, ultimo = sim._siguiente(ocho, orden[-1], None, {}), {}
    for k in range(5):
        r, _ = _hablar_y_apuntar(sim, actual, asistentes, "replica", l1)
        ultimo[actual] = k
        actual = sim._siguiente(ocho, actual, (r or {}).get("a"), ultimo)
    log(DIA, BLOQUE, "tertulia", asistentes=ocho, cuestion="¿Qué nos llevamos de esta semana?", objetor="", escribano="",
        lineas=l1, nota="", valoraciones={}, desacuerdos=[], adhesiones=[], cuestion_manana="", clausura=True)

    # 2. el suceso
    try:
        escena = _narrar(sim, f"Escena: la sala de lectura del Ateneo de Suer, lunes 7 de diciembre hacia las once, durante la sesión de clausura. "
                              f"Están {', '.join(M.nombre(x) for x in asistentes)}.\n{HECHOS_SUCESO}\n"
                              "Cuenta solo esto, en 150 a 230 palabras, en presente.")
    except SinPresupuesto:
        escena = ""
    if not escena:
        escena = HECHOS_SUCESO.replace("Lo que pasa, y que no se puede cambiar: ", "")
    log(DIA, BLOQUE, "anomalia", lugar="ateneo", presentes=ocho, descripcion=escena, final=True)
    for pid in ocho:
        sim.hoy(pid, f"En la sesión de clausura ha pasado esto: {escena}", ctx)

    l2 = []
    bajan, quedan = [], []
    for pid in orden:
        r, _ = _hablar_y_apuntar(sim, pid, asistentes, "decidir", l2, f"Lo que acaba de pasar:\n{escena}\n"
                                 "Añade al JSON el campo \"baja\": true si bajas la escalera, false si no.")
        (bajan if (r or {}).get("baja") else quedan).append(pid)
    if not bajan:
        bajan = [orden[0]]
        quedan = [p for p in orden if p not in bajan]
    log(DIA, BLOQUE, "conversacion", lugar="ateneo", quienes=ocho, secundario="isaac", lineas=l2, resumen="", recuerdos={})

    # 3. abajo y arriba
    try:
        bajada = _narrar(sim, f"Escena: {', '.join(M.nombre(x) for x in bajan)} bajan por la escalera de las calderas del Ateneo con una linterna del conserje. "
                              "Abajo, una sala pequeña de bóveda baja; restos de sillas de 1911 apiladas; un muro de piedra mucho más viejo que el edificio, "
                              "con la marca de muchas manos a la altura del pecho. Huele a agua. Cuenta la bajada y el sitio, sin lo que oye cada uno "
                              "(eso lo dirán ellos). 100 a 160 palabras, en presente.", 700)
    except SinPresupuesto:
        bajada = ""
    if bajada:
        log(DIA, BLOQUE, "evento", titulo="Las dependencias bajas", lugar="ateneo", texto=bajada)
    l3 = []
    for pid in bajan:
        _hablar_y_apuntar(sim, pid, bajan, "abajo", l3, f"Cómo es el sitio:\n{bajada}")
    log(DIA, BLOQUE, "conversacion", lugar="ateneo", quienes=bajan, secundario=None, lineas=l3, resumen="", recuerdos={})
    if quedan:
        l4 = []
        for pid in quedan[:4]:
            _hablar_y_apuntar(sim, pid, quedan + ["remei", "isaac"], "arriba", l4)
        log(DIA, BLOQUE, "conversacion", lugar="ateneo", quienes=quedan, secundario="remei", lineas=l4, resumen="", recuerdos={})

    # 4. cierre y acta
    l5 = []
    for pid in orden:
        _hablar_y_apuntar(sim, pid, asistentes, "cierre", l5,
                          f"Lo que ha pasado esta mañana:\n{escena}\nBajaron: {', '.join(M.nombre(x) for x in bajan)}. "
                          f"Lo que contaron abajo:\n{prompts.fmt_transcripcion(M, pid, l3)}")
    _hablar_y_apuntar(sim, "remei", asistentes, "cierre", l5, "Tú cierras la puerta con la llave y la sesión.")
    log(DIA, BLOQUE, "conversacion", lugar="ateneo", quienes=ocho, secundario="remei", lineas=l5, resumen="", recuerdos={})

    todas = l1 + l2 + l3 + l5
    try:
        acta = _narrar(sim, "Escribe la última entrada del Libro de la tertulia, de puño y letra de Remei Gual, archivera del Ateneo: "
                            "un acta sencilla de la sesión de clausura, con lo que dijo cada uno, lo que pasó con la llave, la hoja y la puerta, "
                            "y quién bajó. Seca, exacta, con algún detalle humano. Firma y fecha. 150 a 260 palabras.\n\n"
                            f"Lo que se dijo:\n{prompts.fmt_transcripcion(M, 'remei', todas)}\n\nLo que pasó:\n{escena}\n{bajada}", 1200)
    except SinPresupuesto:
        acta = ""
    E["libro"].append({"dia": DIA, "cuestion": "Sesión de clausura", "objetor": "", "escribano": "remei", "asistentes": ocho,
                       "nota": acta, "valoraciones": {}, "desacuerdos": []})
    log(DIA, BLOQUE, "tertulia", asistentes=ocho, cuestion="Sesión de clausura", objetor="", escribano="remei", lineas=[],
        nota=acta, valoraciones={}, desacuerdos=[], adhesiones=[], cuestion_manana="", clausura=True)

    # 5. epílogo: lo que fue de cada uno
    resumen_manana = f"{escena}\n{bajada}\n" + prompts.fmt_transcripcion(M, "remei", todas)[:9000]
    epilogos = {}

    def epilogo(pid):
        mat = sim._material(pid)
        mat = "\n\n".join(f"{k.upper()}:\n{v}" for k, v in mat.items() if v) if isinstance(mat, dict) else str(mat)
        usu = (f"Esto es lo que vivió {M.nombre(pid)} esta semana en Suer:\n{mat[:9000]}\n\n"
               f"Y esta última mañana en el Ateneo:\n{resumen_manana[:5000]}\n\n"
               f"Escribe «Lo que fue de {M.nombre(pid).split()[0]}»: qué hace en las semanas siguientes con lo que vivió, en tercera persona, "
               "como el último párrafo de una novela. Concreto (su oficio, su casa, su gente), sin resolver ningún misterio, con una imagen final "
               "que se quede. 90 a 150 palabras.\nJSON: {\"texto\": \"...\"}")
        r = llamar("literario", prompts.sistema(M, M.ficha(pid)), usu, "final", 900, pista={"pid": pid, "epilogo": True})
        return str(r.get("texto") or "").strip()

    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        fut = {ex.submit(epilogo, pid): pid for pid in ocho}
        for f in cf.as_completed(fut):
            try:
                epilogos[fut[f]] = f.result()
            except Exception as e:
                log(DIA, BLOQUE, "aviso", quien=fut[f], texto=f"Epílogo no escrito ({type(e).__name__})")
    for pid in ocho:
        if epilogos.get(pid):
            log(DIA, BLOQUE, "epilogo", quien=pid, texto=epilogos[pid])

    # 6. la semana en Suer
    try:
        eventos = [json.loads(l) for l in F_EVENTOS.read_text(encoding="utf-8").splitlines() if l.strip()]
        cronicas = "\n\n".join(f"Día {e['dia']}: {e['titulo']}\n{e['texto']}" for e in eventos if e.get("tipo") == "cronica")
        usu = (f"Estas son las crónicas de cada día de la semana en Suer:\n{cronicas[:20000]}\n\nY la mañana final:\n{resumen_manana[:5000]}\n\n"
               "Escribe «La semana en Suer», la crónica final para quien la ha seguido desde fuera: qué fue esta semana, qué se movió entre "
               "estas ocho personas y en la ciudad, qué quedó abierto. Como un buen cronista local que cierra la temporada: claro, con algo de "
               "gracia y algo de melancolía, sin solemnidad. Nombres de pila. 500 a 800 palabras, en párrafos.\n"
               "JSON: {\"titulo\": \"...\", \"texto\": \"párrafos separados por una línea en blanco\"}")
        r = llamar("literario", prompts.sistema(M), usu, "final", 3000, pista={"cronica_final": True})
        final_t, final_x = str(r.get("titulo") or "La semana en Suer"), str(r.get("texto") or "")
    except SinPresupuesto:
        final_t, final_x = "La semana en Suer", ""
    if final_x:
        log(DIA, BLOQUE, "cronica", titulo=final_t, texto=final_x, destacados=[], final=True)

    # 7. el libro del final, en Word
    carpeta = REGISTRO / "ensayos"
    carpeta.mkdir(parents=True, exist_ok=True)
    bl = [("Title", "El final de Suer", False), ("Subtitle", "Sesión de clausura en el Ateneo y epílogo", False), ("Autor", "Suer", False)]
    bl += [("Heading1", "Lo que pasó el lunes", True)] + [("Cuerpo", p, False) for p in (escena + "\n\n" + bajada).split("\n\n") if p.strip()]
    if acta:
        bl += [("Heading1", "La última entrada del Libro", True)] + [("Cuerpo", p, False) for p in acta.split("\n") if p.strip()]
    bl += [("Heading1", "Lo que fue de cada uno", True)]
    for pid in ocho:
        if epilogos.get(pid):
            bl += [("Subtitle", M.nombre(pid), False), ("Cuerpo", epilogos[pid], False)]
    if final_x:
        bl += [("Heading1", final_t, True)] + [("Cuerpo", p, False) for p in final_x.split("\n\n") if p.strip()]
    bl.append(("Nota", "Texto generado con inteligencia artificial en la simulación Suer.", False))
    docx_simple.escribir(carpeta / "Suer_final.docx", bl, titulo="El final de Suer", autor="Suer")

    for pid in ocho:
        E["agentes"][pid]["lugar"] = f"casa_{pid}" if f"casa_{pid}" in M.lugares else E["agentes"][pid].get("casa", "ateneo")
        E["agentes"][pid]["accion"] = "caminar"
        E["agentes"][pid]["estado"]["animo"] = _clamp(E["agentes"][pid]["estado"]["animo"] + 1)
    E["terminada"] = True
    log(DIA, BLOQUE, "fin", texto="Aquí termina Suer.", final=True, word="registro/ensayos/Suer_final.docx")
