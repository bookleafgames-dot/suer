"""Textos de instrucciones para cada tipo de llamada."""
from . import config

REGLAS = """Eres el motor narrativo de una simulación literaria: Suer, una ciudad imaginaria del norte de la costa mediterránea española, de unos 68.000 habitantes, entre la Sierra del Arenal y el mar. Solo se habla castellano. Ocho vecinos de la ciudad, psicogeógrafos cada uno a su manera, viven en ella una semana real, día a día. Cada uno tiene oficio, casa, cuerpo, dinero justo o holgado, afectos, cansancio, un secreto y un linaje literario que forma su mirada; el linaje es su formación, no un papel que interpreten.

Reglas de escritura:
- Español literario, adulto y vivo; nada de grandilocuencia ni de tono infantil. Los diálogos suenan a gente real: se interrumpen, dudan, bromean, hablan también de cosas cotidianas (el trabajo, el frío, la comida, la familia, el dinero) además de las extrañas.
- Cada personaje piensa y habla desde su vida y con su voz. Nada de voces intercambiables ni de acuerdos fáciles: las convicciones no se abandonan sin un motivo de peso.
- Lo extraño nace de la materialidad del lugar (piedra, luz, agua, papel, sonido, plantas), es ambiguo y podría tener explicación natural. No hay cosmología explicada.
- Los personajes solo saben lo que han vivido, leído u oído durante la simulación, además de su formación y de la historia pública de Suer. No inventan documentos ni signaturas. Si citan un papel del archivo, ha de ser uno que hayan leído; si suponen algo, lo presentan como suposición.
- No reproduzcas textos literales de autores con derechos vigentes; parafrasea.
- Nada de política partidista, ni de Jung, ni de psicogeografía situacionista.
- Devuelve SOLO un objeto JSON válido con la forma pedida, sin texto alrededor."""

HISTORIA = """HISTORIA PÚBLICA DE SUER (lo que cualquier vecino puede saber):
- Siglo I: villa romana de Suaris; en 1922 apareció un mosaico bajo la Plaza del Mercado y se volvió a tapar.
- 1154: carta de población; murallas cuyo trazado siguen hoy las Rondas.
- 1250-1492: la Judería, con médicos, tintoreros y prestamistas (familia Abenafia); la sinagoga fue capilla de San Nicolás y hoy es un almacén.
- 1512-1569: Santa María del Campanario y su torre hexagonal, la Torre de las Seis Caras; el maestro de obras cayó del andamio.
- 1592: peste; aparición de la Virgen a la pastora Joana Serrallonga; Santuario de Nuestra Señora de la Piedad.
- Siglo XVIII: aguardiente y avellana; lema «Suer, Londres y París».
- 1811: ocupación francesa y fusilamientos junto al cementerio viejo.
- 1859: fundación del Ateneo de Suer; desde 1872 en el palacio de los marqueses de Torrelles.
- 1874: riada de la rambla del Agua Muerta, unos treinta muertos.
- 1883: templo de la logia Concordia en la calle de las Columnas (hoy sala de exposiciones).
- 1891-1912: Sanatorio de San Rafael, manicomio de pabellones.
- 1904-1909: Casa Ferrán-Alba, modernista; perdió su templete en el bombardeo de 1938.
- 1906: Hotel Continental frente a la estación; derribado en 1968, hoy aparcamiento.
- 14-16 de abril de 1911: Primer Congreso Regional de Ateneos en el Ateneo de Suer; las actas nunca se publicaron.
- 1913: el diplomático y egiptólogo Ramón Quer compra el castillo-monasterio de San Miguel del Arenal.
- 2003: cierre de seis pabellones del Sanatorio. 2019: cierra el periódico La Voz de Suer.
LEYENDAS QUE CORREN: la sexta cara del campanario (quien lee lo que hay grabado muere en un año); las trece campanadas con viento de poniente; el tren de las 3:14; las voces bajo el puente de la rambla; la habitación 23 del Continental; la página que falta en las actas de 1911."""


def mundo_breve(M):
    lugares = "\n".join(
        f"- {l['id']}: {l['nombre']}. {l.get('funcion', '')}" for l in M.lugares.values() if l["tipo"] not in ("casa", "masia")
    )
    casas = "\n".join(f"- {l['id']}: {l['nombre']}" for l in M.lugares.values() if l["tipo"] in ("casa", "masia"))
    gente = "\n".join(f"- {p['id']}: {p['nombre']}, {p['apodo']}, {p['edad']} años, {p['oficio']}." for p in M.personajes.values())
    sec = "\n".join(f"- {s['id']}: {s['nombre']}, {s['papel']}." for s in M.secundarios.values())
    return f"{HISTORIA}\n\nLUGARES (id: nombre):\n{lugares}\nCasas particulares:\n{casas}\n\nLOS OCHO VECINOS (id):\n{gente}\n\nOTROS VECINOS (id):\n{sec}"


def sistema(M, *extra):
    return [REGLAS, mundo_breve(M), *extra]


def fmt_estado(e):
    return ", ".join(f"{k} {v}/10" for k, v in e.items())


def fmt_hoy(a, n=12):
    return "\n".join(f"- {x}" for x in a["hoy"][-n:]) or "- (todavía nada)"


def fmt_relaciones(M, a, ids=None):
    lineas = []
    for otro, r in a["relaciones"].items():
        if ids and otro not in ids:
            continue
        op = f" Lo que piensas: {r['opinion']}" if r.get("opinion") else ""
        lineas.append(f"- {M.nombre(otro)}: {r.get('hecho', '')}{op}")
    return "\n".join(lineas) or "- (a nadie en particular)"


def fmt_cuaderno(M, a, n=6):
    return "\n".join(f"- {c['sig']} «{M.documentos[c['sig']]['titulo']}»: {c['nota']}" for c in a["cuaderno"][-n:] if c["sig"] in M.documentos) or "- (nada leído todavía)"


def fmt_correspondencias(E, n=5):
    c = [x for x in E["correspondencias"] if x.get("estado") != "rechazada"][-n:]
    return "\n".join(f"- [{x['id']}] {x['afirma']} (lugares: {', '.join(x['lugares'])}; propuesta por {x['propone']})" for x in c) or "- (ninguna)"


INSTR_ACCIONES = """Acciones posibles:
- caminar: ir a un lugar, a la deriva o con intención.
- contemplar: quedarte mirando con calma el lugar donde estés o adonde vayas.
- buscar: buscar a una persona concreta para hablar (indica 'persona' con su id; puede ser uno de los ocho u otro vecino).
- visitar: ir a casa de alguien que conoces (indica 'persona'); puede que no esté o no te abra.
- archivo: consultar el archivo del Ateneo (solo si está abierto); en 'consulta' pon palabras o signaturas exactas.
- obra: escribir, dibujar, grabar o trabajar en lo tuyo.
- trabajar: cumplir tu obligación.
- retirarse: a casa o a un sitio solitario.
- tertulia: solo en el crepúsculo, ir a la tertulia del café del Ateneo.
- excursion: solo al alba o por la mañana, subir todo el día a San Miguel del Arenal (vuelves al crepúsculo).
- faltar: no cumplir tu obligación; explica por qué en el pensamiento."""


def decision(M, E, pid, ctx):
    a = E["agentes"][pid]
    p = M.personajes[pid]
    ob = ctx["obligaciones"].get(pid)
    partes = [
        f"Eres {p['nombre']}. Es {ctx['dia_semana']}, día {ctx['dia']} de la semana, bloque {ctx['bloque_nombre']} ({ctx['hora']}).",
        f"Tiempo en Suer: {ctx['tiempo_texto']}. {ctx.get('luna', '')}",
        f"Estás en: {M.nombre(a['lugar'])}. Tu cuerpo y tu ánimo: {fmt_estado(a['estado'])}.",
    ]
    if ob:
        partes.append(f"AHORA TE TOCA: {ob['que']} ({M.nombre(ob['lugar'])}). Debes estar allí salvo motivo serio (acción 'faltar'). Aun así puedes pensar, observar o hablar con quien llegue.")
    partes.append(f"Lo que te ha pasado hoy:\n{fmt_hoy(a)}")
    if a["diario"]:
        partes.append(f"Lo último que escribiste en tu diario:\n{a['diario'][-1]['texto'][:700]}")
    if a.get("plan"):
        partes.append(f"Lo que pensabas hacer: {a['plan']}")
    if ctx["bloque"] == "alba":
        if a.get("sueno"):
            partes.append(f"Esta noche soñaste: {a['sueno']}")
        if a.get("susurro"):
            partes.append(f"Al despertar te ronda una frase que no sabes de dónde viene: «{a['susurro']}».")
    if ctx.get("noticias"):
        partes.append("Hoy en Suer Digital:\n" + "\n".join(f"- {n['titulo']}" for n in ctx["noticias"]))
    if ctx.get("agenda"):
        partes.append("Agenda pública de hoy:\n" + "\n".join(f"- {x}" for x in ctx["agenda"]))
    partes.append(f"Cuestión de la tertulia de hoy (19:00, café del Ateneo): {E['cuestion']}")
    partes.append(f"Correspondencias propuestas en la tertulia:\n{fmt_correspondencias(E)}")
    partes.append(f"Lo que has leído en el archivo:\n{fmt_cuaderno(M, a)}")
    partes.append(f"Gente que conoces:\n{fmt_relaciones(M, a)}")
    abiertos = []
    for l in M.lugares.values():
        ok, _ = M.accesible(l["id"], pid, ctx["weekday"], ctx["bloque"], E["flags"])
        if ok:
            abiertos.append(f"{l['id']} ({l['corto']})")
    partes.append("Lugares a los que puedes ir ahora: " + ", ".join(abiertos))
    partes.append(f"El archivo del Ateneo está {'ABIERTO' if ctx['archivo_abierto'] else 'cerrado'} en este bloque.")
    partes.append(f"Dónde suele estar la gente a estas horas: {ctx['rutinas']}")
    partes.append(INSTR_ACCIONES)
    extra = ""
    if ctx["bloque"] == "alba":
        extra = ', "contar_sueno": "nadie | id de una persona | tertulia"'
        if a.get("susurro"):
            extra += ', "susurro": "seguir | ignorar | guardar"'
    partes.append(
        "Decide qué haces en este bloque, como la persona viva que eres: a veces lo extraordinario, a veces lo corriente. "
        "Responde con JSON: {\"accion\": \"...\", \"lugar\": \"id del lugar donde estarás\", \"persona\": \"id o null\", "
        "\"consulta\": \"texto o null\", \"pensamiento\": \"lo que piensas ahora, una o dos frases en primera persona, con tu voz\"" + extra + "}"
    )
    return sistema(M, M.ficha(pid)), "\n\n".join(partes)


def bloque_personaje(M, E, pid, otros):
    a = E["agentes"][pid]
    rel = []
    for o in otros:
        r = a["relaciones"].get(o)
        if r:
            rel.append(f"{M.nombre(o)}: {r.get('hecho', '')} {('Opina: ' + r['opinion']) if r.get('opinion') else ''}")
        elif o in M.personajes:
            rel.append(f"{M.nombre(o)}: no os conocéis (primer encuentro).")
    return (
        f"{M.ficha(pid)}"
        f"Estado ahora: {fmt_estado(a['estado'])}.\n"
        f"Lo que ha hecho hoy:\n{fmt_hoy(a, 8)}\n"
        f"Lo que piensa ahora: {a.get('pensamiento', '')}\n"
        f"Relación con los presentes: {' | '.join(rel) or 'ninguna'}\n"
        f"Documentos que ha leído (solo puede citar estos):\n{fmt_cuaderno(M, a, 8)}\n"
        f"Sueño que quiere contar: {a['sueno'] if a.get('contar_sueno') not in (None, 'nadie') else 'ninguno'}\n"
    )


def conversacion(M, E, ids, secundario, lugar, ctx):
    fichas = "\n\n".join(f"=== {M.nombre(i)} (id {i}) ===\n{bloque_personaje(M, E, i, [x for x in ids if x != i] + ([secundario] if secundario else []))}" for i in ids)
    sec = ""
    if secundario:
        s = M.secundarios[secundario]
        sec = f"\nTambién está {s['nombre']} (id {s['id']}), {s['papel']}. Sabe: {s['sabe']} Voz: {s['voz']}\n"
    usuario = (
        f"ESCENA: {M.nombre(lugar)}, {ctx['dia_semana']}, {ctx['bloque_nombre']} ({ctx['hora']}). {M.descripcion(lugar, ctx['bloque'])} "
        f"Tiempo: {ctx['tiempo_texto']}.\n{sec}\n"
        f"Personajes presentes:\n{fichas}\n\n"
        f"Correspondencias propuestas en la tertulia:\n{fmt_correspondencias(E)}\n\n"
        f"Escribe la conversación que ocurre ahora entre ellos: de 6 a {config.MAX_TURNOS_CONVERSACION} intervenciones, cada una de 10 a 60 palabras. "
        "Empieza por algo concreto (un saludo, el tiempo, lo que estaba haciendo cada uno). Pueden hablar de su vida, su trabajo y sus preocupaciones además de Suer. "
        "Si no se conocen, es un primer encuentro, con su torpeza. No tienen por qué llegar a nada ni ponerse de acuerdo. "
        "Solo si en la conversación alguien formula de verdad una correspondencia entre lugares (una relación oculta que cree ver), recógela en 'propuesta'; casi siempre será null.\n"
        "JSON: {\"lineas\": [{\"quien\": \"id\", \"texto\": \"...\"}], \"resumen\": \"una frase\", "
        "\"relaciones\": {\"<id>\": {\"<id del otro>\": \"lo que ahora piensa del otro, una frase\"}}, "
        "\"animo\": {\"<id>\": -1, 0 o 1}, \"propuesta\": null o {\"afirma\": \"...\", \"lugares\": [\"id\"], \"apoyo\": \"en qué se apoya\", \"deja_fuera\": \"...\", \"propone\": \"id\"}, "
        "\"confidencias\": [{\"de\": \"id\", \"a\": \"id\", \"tema\": \"...\"}], \"planes\": {\"<id>\": \"qué piensa hacer después\"}}"
    )
    return sistema(M), usuario


def contemplacion(M, E, pid, lugar, detalle, ctx):
    a = E["agentes"][pid]
    usuario = (
        f"{M.personajes[pid]['nombre']} está en {M.nombre(lugar)} ({ctx['bloque_nombre']}, {ctx['hora']}). Tiempo: {ctx['tiempo_texto']}.\n"
        f"Lo que se ve: {M.descripcion(lugar, ctx['bloque'])}\n"
        + (f"Al mirar con calma descubre un detalle: {detalle}\n" if detalle else "No descubre nada especial, salvo lo que su manera de mirar le dé.\n")
        + f"Su estado: {fmt_estado(a['estado'])}. Lo que tiene en la cabeza: {a.get('pensamiento', '')}\n"
        "Escribe la nota de cuaderno que toma, en primera persona, con su voz y su método (60 a 120 palabras). "
        "JSON: {\"nota\": \"...\", \"recuerdo\": \"una frase de lo que se lleva\", \"inquietud\": -1, 0, 1 o 2}"
    )
    return sistema(M, M.ficha(pid)), usuario


def obra(M, E, pid, ctx):
    a = E["agentes"][pid]
    usuario = (
        f"{M.personajes[pid]['nombre']} dedica este bloque ({ctx['bloque_nombre']}) a su obra o su oficio, en {M.nombre(a['lugar'])}. "
        f"Lo que ha vivido hoy:\n{fmt_hoy(a, 8)}\n"
        "Escribe lo que hace o produce: un fragmento breve (un poema corto, unas líneas de novela, la descripción de un dibujo o grabado, una ficha, una lista...), "
        "coherente con su oficio y su linaje, alimentado por lo vivido. Máximo 90 palabras. "
        "JSON: {\"titulo\": \"breve\", \"texto\": \"...\"}"
    )
    return sistema(M, M.ficha(pid)), usuario


def archivo(M, E, pid, leer, fichas, remei, ctx):
    a = E["agentes"][pid]
    textos = "\n\n".join(f"[{d['sig']}] {d['titulo']} ({d['fecha']}, {d['tipo']})\n{d['texto']}" for d in leer)
    otras = "\n".join(f"- {d['sig']}: {d['titulo']} ({d['fecha']}). {d['descripcion']}" for d in fichas) or "- (ninguna más)"
    usuario = (
        f"{M.personajes[pid]['nombre']} está en la sala del archivo del Ateneo. Buscaba: «{a.get('consulta') or 'algo que no sabe nombrar'}».\n"
        + (f"Remei, la archivera, le comenta: {remei}\n" if remei else "")
        + f"Documentos que lee completos:\n{textos}\n\nOtras fichas del catálogo que ve (no las ha leído):\n{otras}\n\n"
        f"Lo que ya había leído antes:\n{fmt_cuaderno(M, a)}\n"
        "Escribe sus notas de lectura a lápiz, con su método y su voz: qué le llama la atención de cada documento, qué relación ve con lo que ya sabe, qué no cuadra. "
        "Solo puede afirmar lo que dicen los documentos; lo demás, como pregunta o sospecha. "
        "JSON: {\"notas\": [{\"sig\": \"...\", \"nota\": \"30 a 70 palabras\"}], \"impresion\": \"una frase\", \"pregunta\": \"la pregunta que se lleva\", \"pedira\": \"signaturas o temas que quiere pedir otro día\"}"
    )
    return sistema(M, M.ficha(pid)), usuario


def tertulia(M, E, ids, objetor, escribano, ctx):
    fichas = "\n\n".join(f"=== {M.nombre(i)} (id {i}) ===\n{bloque_personaje(M, E, i, [x for x in ids if x != i])}" for i in ids)
    desac = "\n".join(f"- {d['texto']}" for d in E["desacuerdos"][-6:]) or "- (ninguno todavía)"
    usuario = (
        f"TERTULIA del {ctx['dia_semana']} en el café del Ateneo, 19:00. Tiempo: {ctx['tiempo_texto']}.\n"
        f"Cuestión de la tarde: {E['cuestion']}\n"
        f"Objetor de la tarde (debe llevar la contraria a lo que parezca acuerdo): {M.nombre(objetor)}.\n"
        f"Escribano (resume en el Libro de la tertulia): {M.nombre(escribano)}.\n"
        f"Noticias del día: {'; '.join(n['titulo'] for n in ctx.get('noticias', [])) or 'ninguna'}\n"
        f"Desacuerdos abiertos de días anteriores:\n{desac}\n"
        f"Correspondencias propuestas (pueden adherirse, simpatizar o rechazarlas):\n{fmt_correspondencias(E)}\n\n"
        f"Asistentes:\n{fichas}\n\n"
        "Protocolo: llegada y ronda libre (quien quiere cuenta algo del día: un paseo, un documento, un encuentro, un sueño; nadie está obligado); "
        "primera vuelta sobre la cuestión desde la posición de cada uno; réplicas cruzadas; el escribano resume; cada uno acepta, matiza o rechaza el resumen. "
        "Ante cada propuesta de correspondencia, cada presente dice qué parte traicionaría su manera de ver. "
        "Escribe de 8 a 14 intervenciones de 20 a 70 palabras. Es una tertulia de café: hay bromas, interrupciones, pedidos al camarero.\n"
        "JSON: {\"lineas\": [{\"quien\": \"id\", \"texto\": \"...\"}], \"nota\": \"resumen del escribano para el Libro, 60-120 palabras\", "
        "\"valoraciones\": {\"<id>\": \"acepta | matiza | rechaza: motivo breve\"}, \"desacuerdos\": [\"lo que queda abierto\"], "
        "\"propuestas\": [{\"afirma\": \"...\", \"lugares\": [\"id\"], \"apoyo\": \"...\", \"deja_fuera\": \"...\", \"propone\": \"id\"}], "
        "\"adhesiones\": [{\"correspondencia\": \"id de la correspondencia\", \"quien\": \"id\", \"postura\": \"se adhiere | simpatiza | rechaza\"}], "
        "\"relaciones\": {\"<id>\": {\"<otro>\": \"frase\"}}, \"cuestion_manana\": \"la cuestión para mañana\"}"
    )
    return sistema(M), usuario


def noche(M, E, pid, ctx):
    a = E["agentes"][pid]
    conv = "\n".join(f"- {c['texto']}" for c in a["convicciones"])
    sus = f"\nEsta noche, mientras se duerme, una frase se le mete en el sueño sin que sepa de dónde viene: «{a['susurro']}». Que el sueño la incorpore a su manera." if a.get("susurro") else ""
    usuario = (
        f"Es la noche del {ctx['dia_semana']} (día {ctx['dia']}). {M.personajes[pid]['nombre']} vuelve a casa y escribe su diario antes de dormir; luego sueña.\n"
        f"Todo lo que ha vivido hoy:\n{fmt_hoy(a, 30)}\n"
        f"Estado al final del día: {fmt_estado(a['estado'])}.\n"
        f"Sus convicciones ahora:\n{conv}\n"
        f"Lo que piensa de la gente que conoce:\n{fmt_relaciones(M, a)}{sus}\n\n"
        "1) Diario: en primera persona, con su voz, 120 a 220 palabras; lo vivido, lo que le inquieta, lo que calla.\n"
        "2) Estado: cómo queda (0-10) energía, ánimo, inquietud, apertura, soledad.\n"
        "3) Convicciones: solo si alguna cambió hoy por un motivo real (nueva, reforzada, matizada o abandonada).\n"
        "4) Relaciones: lo que piensa ahora de las personas con las que ha tratado hoy.\n"
        "5) Sueño: 60 a 130 palabras, hecho con restos del día y su repertorio simbólico; puede ser banal o extraño.\n"
        "6) Plan para mañana, una frase.\n"
        "JSON: {\"diario\": \"...\", \"estado\": {\"energia\": 0, \"animo\": 0, \"inquietud\": 0, \"apertura\": 0, \"soledad\": 0}, "
        "\"convicciones\": [{\"texto\": \"...\", \"cambio\": \"nueva | reforzada | matizada | abandonada\", \"motivo\": \"...\"}], "
        "\"relaciones\": {\"<id>\": \"frase\"}, \"sueno\": \"...\", \"plan\": \"...\"}"
    )
    return sistema(M, M.ficha(pid)), usuario


def noticias(M, E, ctx, eventos_dia, ayer):
    usuario = (
        f"Escribe la edición de hoy ({ctx['dia_semana']}, día {ctx['dia']}) de Suer Digital, el diario local de Suer. Tiempo previsto: {ctx['tiempo_texto']}.\n"
        f"Acontecimientos anunciados para hoy:\n" + ("\n".join(f"- {e}" for e in eventos_dia) or "- ninguno") + "\n"
        f"Lo que se comentó ayer en la ciudad:\n{ayer or '- nada especial'}\n"
        "Tres o cuatro noticias breves de una ciudad media: municipales, de sociedad, de cultura, de sucesos menores, alguna curiosidad o rumor. "
        "Deben incluir los acontecimientos anunciados. Tono de periódico local, sin sensacionalismo. 40 a 80 palabras cada una.\n"
        "JSON: {\"noticias\": [{\"seccion\": \"Ciudad | Cultura | Sociedad | Rumores\", \"titulo\": \"...\", \"texto\": \"...\"}]}"
    )
    return sistema(M), usuario


def anomalia(M, E, lugar, ids, repertorio, ctx):
    usuario = (
        f"En {M.nombre(lugar)} ({ctx['bloque_nombre']}, {ctx['tiempo_texto']}) ocurre algo, por acumulación de atención sobre el lugar. "
        f"Repertorio del lugar (elige o varía uno): {' | '.join(repertorio)}\n"
        f"Presentes: {', '.join(M.nombre(i) + ' (' + i + ')' for i in ids)}.\n"
        "Descríbelo de forma ambigua, sensorial, breve (40-80 palabras); podría tener explicación natural. Luego, para cada presente, qué percibe y cómo lo interpreta según su manera de ver (una o dos frases).\n"
        "JSON: {\"descripcion\": \"...\", \"percepciones\": {\"<id>\": \"...\"}}"
    )
    return sistema(M), usuario


def ensayo(M, E, pid, material):
    a = E["agentes"][pid]
    p = M.personajes[pid]
    diarios = "\n\n".join(f"Día {d['dia']}: {d['texto']}" for d in a["diario"]) or "(no escribió diario)"
    conv = "\n".join(f"- {c['texto']}" + (" (abandonada)" if c.get("abandonada") else "") +
                     "".join(f" [día {h['dia']}: {h['cambio']}, {h['motivo']}]" for h in c.get("historial", [])) for c in a["convicciones"])
    corr = "\n".join(f"- {c['afirma']} ({', '.join(c['lugares'])}); su postura: {c['adhesiones'].get(pid, 'no se pronunció')}" for c in E["correspondencias"]) or "- ninguna"
    usuario = (
        f"Es la última noche de la semana en Suer. {p['nombre']} escribe su ensayo psicogeográfico sobre la ciudad, a partir de todo lo que ha vivido estos días.\n\n"
        f"SUS DIARIOS DE LA SEMANA:\n{diarios}\n\n"
        f"SUS NOTAS DE CUADERNO Y SU OBRA:\n{material['notas'] or '- ninguna'}\n\n"
        f"DOCUMENTOS DEL ARCHIVO QUE LEYÓ (solo puede citar estos, con su signatura):\n{fmt_cuaderno(M, a, 30)}\n\n"
        f"CONVERSACIONES QUE TUVO:\n{material['conversaciones'] or '- ninguna'}\n\n"
        f"TERTULIAS A LAS QUE FUE:\n{material['tertulias'] or '- ninguna'}\n\n"
        f"LO EXTRAÑO QUE PRESENCIÓ:\n{material['anomalias'] or '- nada'}\n\n"
        f"CORRESPONDENCIAS DEL MAPA SECRETO:\n{corr}\n\n"
        f"SUS CONVICCIONES Y CÓMO CAMBIARON:\n{conv}\n\n"
        f"LO QUE PIENSA DE LOS DEMÁS:\n{fmt_relaciones(M, a)}\n\n"
        "Escribe el ensayo: entre 900 y 1.300 palabras, en primera persona, con su voz, su método de mirar y la huella de su linaje (sin imitar ni citar literalmente a autores con derechos vigentes). "
        "Elige un centro: un lugar, un recorrido, un documento o una pregunta, y desde ahí lee la ciudad entera. Debe nacer de lo vivido esta semana: lugares concretos, encuentros, frases oídas, documentos leídos (con su signatura), sueños. "
        "Que sea un ensayo literario de verdad, con pensamiento propio, dudas, desacuerdos con los demás y alguna imagen memorable; no un resumen de la semana. Sin títulos de sección. "
        "JSON: {\"titulo\": \"...\", \"subtitulo\": \"una línea\", \"ensayo\": \"párrafos separados por una línea en blanco\", \"lugares\": [\"ids de los lugares centrales\"]}"
    )
    return sistema(M, M.ficha(pid)), usuario
