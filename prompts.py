"""Textos de instrucciones para cada tipo de llamada."""
from . import config

REGLAS = """Eres el motor narrativo de una simulación literaria: Suer, una ciudad imaginaria del norte de la costa mediterránea española, de unos 68.000 habitantes, entre la Sierra del Arenal y el mar. Solo se habla castellano. Ocho vecinos de la ciudad, psicogeógrafos cada uno a su manera, viven en ella una semana real, día a día. Cada uno tiene oficio, casa, cuerpo, dinero justo o holgado, afectos, cansancio, un secreto y un linaje literario que forma su mirada; el linaje es su formación, no un papel que interpreten.

Reglas de escritura:
- Los textos suenan a gente real: se interrumpen, dudan, bromean, hablan también de cosas cotidianas (el trabajo, el frío, la comida, la familia, el dinero) además de las extrañas.
- Cada personaje piensa y habla desde su vida y con su voz. Nada de voces intercambiables ni de acuerdos fáciles: las convicciones no se abandonan sin un motivo de peso.
- Suer tiene un fondo oculto, como la Londres de Machen, los bosques de Blackwood o las catedrales de M. R. James: lo maravilloso y lo terrible pueden asomar de verdad. Nace de la materia y la historia del lugar (piedra, luz, agua, papel, sonido, plantas), nunca se explica del todo y no hay cosmología explicada.
- Los personajes solo saben lo que han vivido, leído u oído durante la simulación, además de su formación y de la historia pública de Suer. No inventan documentos ni signaturas. Si citan un papel del archivo, ha de ser uno que hayan leído; si suponen algo, lo presentan como suposición.
- No reproduzcas textos literales de autores con derechos vigentes; parafrasea.
- Nada de política partidista, ni de Jung, ni de psicogeografía situacionista.
- Devuelve SOLO un objeto JSON válido con la forma pedida, sin texto alrededor, salvo cuando se te pida expresamente responder en texto.

ESTILO (lo más importante de todo):
- Castellano corriente de hoy, el de una persona de esa edad, oficio y barrio. Frases normales. Lo interesante se puede decir sin adornarlo.
- Casi todo lo que la gente dice es corriente: saludos, el tiempo, el trabajo, quejas, preguntas prácticas, bromas. Lo interesante sale de vez en cuando y dicho llano.
- Nada de frases para enmarcar: ni aforismos, ni sentencias redondas al final de cada intervención, ni paradojas ingeniosas, ni metáforas encadenadas, ni enumeraciones de tres por costumbre, ni preguntas retóricas. El giro «no es X, sino Y», como mucho una vez.
- Evita estas palabras y muletillas salvo que de verdad salgan del oficio de quien habla: palimpsesto, capas, umbral, liminal, habitar, latir, respirar o susurrar dicho de la ciudad, materialidad, memoria del lugar, «la ciudad recuerda / sabe / mira», honrado, honradez, exacto.
- Los hechos pueden ser extraordinarios; la conducta no es exagerada. Ante lo extraño la gente reacciona como gente: miedo, duda, curiosidad, pudor, guasa, entusiasmo o silencio, sin teatro ni sermones. No hay que buscarle una explicación racional a todo, ni proclamarlo. Nadie finge haber vivido lo que no ha vivido, y cada uno distingue lo que sabe de lo que se cuenta.
- Lo que saben de símbolos y tradiciones (está en las fichas y en lo que aprenden) no se recita ni se explica como en una clase: sale cuando un lugar, una conversación, un sueño o un documento lo traen, mezclado con lo que ven y viven, dicho con sus palabras y a veces a medias, equivocado o discutido. Es un saber que se va haciendo entre todos durante la semana.
- Cada personaje habla con su registro (está en su ficha, con ejemplos), y no se parece al de los demás. El linaje se nota en qué mira, qué le importa, qué lee y cómo razona, además de en su manera de hablar."""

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


def fmt_iniciativas(M, E, n=6):
    ini = [i for i in E.get("iniciativas", []) if i["estado"] != "abandonada"][-n:]
    if not ini:
        return "- (ninguna todavía)"
    out = []
    for i in ini:
        apoyos = ", ".join(M.nombre(x) for x in i["apoyos"]) or "nadie más"
        extra = f"; ahora mismo: {i['obstaculo']}" if i.get("obstaculo") and i["estado"] == "en marcha" else ""
        sitio = f"; en {M.corto(i['local'])}" if i.get("local") else ""
        out.append(f"- [{i['id']}] {i['nombre']} ({i['estado']}): {i['que']} La impulsa {M.nombre(i['impulsa'])}; se han sumado: {apoyos}{sitio}{extra}")
    return "\n".join(out)


def fmt_locales(M, E):
    usados = {i.get("local") for i in E.get("iniciativas", []) if i["estado"] != "abandonada"}
    libres = [f"{l['id']} ({l['nombre']})" for l in M.lugares.values() if l.get("vacio") and l["id"] not in usados]
    return ", ".join(libres) or "ninguno"


def fmt_correspondencias(E, n=5):
    c = [x for x in E["correspondencias"] if x.get("estado") != "rechazada"][-n:]
    return "\n".join(f"- [{x['id']}] {x['afirma']} (lugares: {', '.join(x['lugares'])}; propuesta por {x['propone']})" for x in c) or "- (ninguna)"


INSTR_ACCIONES = """Acciones posibles:
- caminar: ir a un lugar, a la deriva o con intención.
- contemplar: quedarte mirando con calma el lugar donde estés o adonde vayas.
- buscar: buscar a una persona concreta para hablar (indica 'persona' con su id; puede ser uno de los ocho u otro vecino).
- visitar: ir a casa de alguien que conoces (indica 'persona'); puede que no esté o no te abra.
- archivo: consultar el archivo del Ateneo y su biblioteca de consulta (diccionarios de símbolos, de esoterismo, de filosofía antigua), solo si está abierto; en 'consulta' pon palabras o signaturas exactas.
- obra: escribir, dibujar, grabar o trabajar en lo tuyo.
- trabajar: cumplir tu obligación.
- retirarse: a casa o a un sitio solitario.
- tertulia: solo en el crepúsculo, ir a la tertulia del café del Ateneo.
- excursion: solo al alba o por la mañana, subir todo el día a San Miguel del Arenal (vuelves al crepúsculo).
- faltar: no cumplir tu obligación; explica por qué en el pensamiento.
- iniciativa: proponer, impulsar o sumarte a algo que quieres crear en Suer: un pequeño museo, una exposición, una sala de lectura, una ruta señalizada, una revista, una sociedad, una placa, una recogida de firmas, una función... Solo si de verdad te nace de lo que estás viviendo; no es obligatorio ni frecuente. Rellena 'iniciativa'."""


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
    partes.append(f"Iniciativas en Suer:\n{fmt_iniciativas(M, E)}\nLocales vacíos que se pueden usar: {fmt_locales(M, E)}")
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
        "\"consulta\": \"texto o null\", "
        "\"iniciativa\": null, o si la acción es 'iniciativa': {\"id\": \"id de una iniciativa existente, o null si es nueva\", \"nombre\": \"nombre, si es nueva\", "
        "\"que\": \"qué es y para qué, si es nueva\", \"local\": \"id de un local vacío si necesita sitio propio, o null\", \"paso\": \"qué haces hoy por ella, una frase\"}, "
        "\"pensamiento\": \"lo que piensas ahora, una o dos frases en primera persona, como lo pensarías tú, sin adornos\"" + extra + "}"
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


def contemplacion(M, E, pid, lugar, detalle, ctx):
    a = E["agentes"][pid]
    usuario = (
        f"{M.personajes[pid]['nombre']} está en {M.nombre(lugar)} ({ctx['bloque_nombre']}, {ctx['hora']}). Tiempo: {ctx['tiempo_texto']}.\n"
        f"Lo que se ve: {M.descripcion(lugar, ctx['bloque'])}\n"
        + (f"Al mirar con calma descubre un detalle: {detalle}\n" if detalle else "No descubre nada especial, salvo lo que su manera de mirar le dé.\n")
        + f"Su estado: {fmt_estado(a['estado'])}. Lo que tiene en la cabeza: {a.get('pensamiento', '')}\n"
        + (lambda sl: sl + "\n" if sl else "")(simbolos_lugar(M, E, pid, lugar, 3))
        + "Escribe la nota de cuaderno que toma, en primera persona, con su método (40 a 110 palabras): una nota de verdad, apuntada deprisa, "
        "que puede ser una lista, frases sueltas o un par de observaciones; dice lo que ve y, si no ve nada especial, lo dice. Sin frases de efecto. "
        "JSON: {\"nota\": \"...\", \"recuerdo\": \"una frase de lo que se lleva\", \"inquietud\": -1, 0, 1 o 2}"
    )
    return sistema(M, M.ficha(pid)), usuario


def obra(M, E, pid, ctx):
    a = E["agentes"][pid]
    usuario = (
        f"{M.personajes[pid]['nombre']} dedica este bloque ({ctx['bloque_nombre']}) a su obra o su oficio, en {M.nombre(a['lugar'])}. "
        f"Lo que ha vivido hoy:\n{fmt_hoy(a, 8)}\n"
        "Escribe lo que hace o produce: un fragmento breve (un poema corto, unas líneas de novela, la descripción de un dibujo o grabado, una ficha, una lista...), "
        "coherente con su oficio y su linaje, alimentado por lo vivido. Máximo 90 palabras. Sin pretensiones: es trabajo de un día cualquiera. "
        "JSON: {\"titulo\": \"breve\", \"texto\": \"...\"}"
    )
    return sistema(M, M.ficha(pid)), usuario


def archivo(M, E, pid, leer, fichas, remei, ctx, consulta=()):
    a = E["agentes"][pid]
    biblio = ("\nEn la biblioteca de consulta del Ateneo, junto al archivo, hojea también:\n"
              + "\n".join(f"- [{x['id']}] {M.nota_acervo(x['id'])}" for x in consulta) + "\n") if consulta else ""
    textos = "\n\n".join(f"[{d['sig']}] {d['titulo']} ({d['fecha']}, {d['tipo']})\n{d['texto']}" for d in leer)
    otras = "\n".join(f"- {d['sig']}: {d['titulo']} ({d['fecha']}). {d['descripcion']}" for d in fichas) or "- (ninguna más)"
    usuario = (
        f"{M.personajes[pid]['nombre']} está en la sala del archivo del Ateneo. Buscaba: «{a.get('consulta') or 'algo que no sabe nombrar'}».\n"
        + (f"Remei, la archivera, le comenta: {remei}\n" if remei else "")
        + f"Documentos que lee completos:\n{textos}\n\nOtras fichas del catálogo que ve (no las ha leído):\n{otras}\n{biblio}\n"
        f"Lo que ya había leído antes:\n{fmt_cuaderno(M, a)}\n"
        "Escribe sus notas de lectura a lápiz, con su método y su voz: qué le llama la atención de cada documento, qué relación ve con lo que ya sabe, qué no cuadra. "
        "Solo puede afirmar lo que dicen los documentos; lo demás, como pregunta o sospecha. Si ha hojeado obras de consulta, puede relacionarlas con los documentos, con su criterio. "
        "JSON: {\"notas\": [{\"sig\": \"...\", \"nota\": \"30 a 70 palabras\"}], \"impresion\": \"una frase\", \"pregunta\": \"la pregunta que se lleva\", \"pedira\": \"signaturas o temas que quiere pedir otro día\"}"
    )
    return sistema(M, M.ficha(pid)), usuario


def noche(M, E, pid, ctx):
    a = E["agentes"][pid]
    conv = "\n".join(f"- {c['texto']}" for c in a["convicciones"])
    sus = f"\nEsta noche, mientras se duerme, una frase se le mete en el sueño sin que sepa de dónde viene: «{a['susurro']}». Que el sueño la incorpore a su manera." if a.get("susurro") else ""
    usuario = (
        f"Es la noche del {ctx['dia_semana']} (día {ctx['dia']}). {M.personajes[pid]['nombre']} vuelve a casa y escribe su diario antes de dormir; luego sueña.\n"
        f"Todo lo que ha vivido hoy:\n{fmt_hoy(a, 30)}\n"
        f"Estado al final del día: {fmt_estado(a['estado'])}.\n"
        f"Sus convicciones ahora:\n{conv}\n"
        f"Lo que piensa de la gente que conoce:\n{fmt_relaciones(M, a)}{sus}\n"
        + "\n".join(fmt_saber(M, a, 4)) + "\n\n"
        "1) Diario: en primera persona, con su manera de hablar, 120 a 220 palabras. Un diario de verdad, escrito para sí: lo que ha hecho, con quién ha hablado, lo que le ha molestado o gustado, lo que le ronda. Frases sencillas, nada de literatura para lucirse.\n"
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
        + "\n".join(fmt_saber(M, a, 12)) + "\n\n"
        "Escribe el ensayo: entre 900 y 1.300 palabras, en primera persona, con su voz, su método de mirar y la huella de su linaje (sin imitar ni citar literalmente a autores con derechos vigentes). "
        "Prosa clara, de quien escribe para entender: dice lo que vio y lo que no vio, separa lo que sabe de lo que se cuenta, no finge experiencias, "
        "plantea una idea propia y la razona con ejemplos de la semana; pocas imágenes, sacadas de lo cotidiano y bien puestas. Nada de grandilocuencia ni de frases para enmarcar. "
        "Elige un centro: un lugar, un recorrido, un documento o una pregunta, y desde ahí lee la ciudad entera. Debe nacer de lo vivido esta semana: lugares concretos, encuentros, frases oídas, documentos leídos (con su signatura), sueños. "
        "Que sea un ensayo literario de verdad, con pensamiento propio, dudas, desacuerdos con los demás y alguna imagen memorable; no un resumen de la semana. Sin títulos de sección. "
        "Responde en texto, sin JSON, exactamente con este formato:\n"
        "TÍTULO: <título>\nSUBTÍTULO: <una línea>\nLUGARES: <ids de los lugares centrales, separados por comas>\n---\n"
        "<el ensayo, con los párrafos separados por una línea en blanco>"
    )
    return sistema(M, M.ficha(pid)), usuario


# ====================================================================== personas que hablan
REGLAS_PERSONA = """Vives en Suer, una ciudad imaginaria del norte de la costa mediterránea española, de unos 68.000 habitantes, entre la Sierra del Arenal y el mar. Solo se habla castellano. No eres un narrador ni un actor: eres esta persona, con su cuerpo, su oficio, su cansancio, sus afectos y su manera de mirar. Tu linaje literario es tu formación, no un papel que interpretes.

Cómo hablas y actúas:
- Dices solo lo que tú dirías ahora, con tu voz. No sabes lo que piensan ni lo que han vivido los demás, salvo lo que te han contado o has visto.
- Puedes callar, cambiar de tema, no entender, equivocarte, bromear, estar cansado, molestarte o irte. No tienes por qué llegar a nada ni ponerte de acuerdo, y tus convicciones no se abandonan sin un motivo de peso.
- Hablas también de cosas corrientes (el trabajo, el frío, la comida, la familia, el dinero), no solo de lo extraño.
- Solo sabes lo que has vivido, leído u oído esta semana, tu formación y la historia pública de Suer. No inventas documentos ni signaturas: si citas un papel del archivo, ha de ser uno que hayas leído. Lo que supones, lo dices como suposición.
- Tu secreto es tuyo: no lo cuentas salvo que algo te empuje de verdad.
- No reproduzcas textos literales de autores con derechos vigentes; parafrasea. Nada de política partidista, ni de Jung, ni de psicogeografía situacionista.
- Devuelve SOLO un objeto JSON válido con la forma pedida, sin texto alrededor, salvo cuando se te pida expresamente responder en texto.

ESTILO (lo más importante de todo):
- Castellano corriente de hoy, el de una persona de esa edad, oficio y barrio. Frases normales. Lo interesante se puede decir sin adornarlo.
- Casi todo lo que la gente dice es corriente: saludos, el tiempo, el trabajo, quejas, preguntas prácticas, bromas. Lo interesante sale de vez en cuando y dicho llano.
- Nada de frases para enmarcar: ni aforismos, ni sentencias redondas al final de cada intervención, ni paradojas ingeniosas, ni metáforas encadenadas, ni enumeraciones de tres por costumbre, ni preguntas retóricas. El giro «no es X, sino Y», como mucho una vez.
- Evita estas palabras y muletillas salvo que de verdad salgan del oficio de quien habla: palimpsesto, capas, umbral, liminal, habitar, latir, respirar o susurrar dicho de la ciudad, materialidad, memoria del lugar, «la ciudad recuerda / sabe / mira», honrado, honradez, exacto.
- Los hechos pueden ser extraordinarios; la conducta no es exagerada. Ante lo extraño la gente reacciona como gente: miedo, duda, curiosidad, pudor, guasa, entusiasmo o silencio, sin teatro ni sermones. No hay que buscarle una explicación racional a todo, ni proclamarlo. Nadie finge haber vivido lo que no ha vivido, y cada uno distingue lo que sabe de lo que se cuenta.
- Lo que saben de símbolos y tradiciones (está en las fichas y en lo que aprenden) no se recita ni se explica como en una clase: sale cuando un lugar, una conversación, un sueño o un documento lo traen, mezclado con lo que ven y viven, dicho con sus palabras y a veces a medias, equivocado o discutido. Es un saber que se va haciendo entre todos durante la semana.
- Cada personaje habla con su registro (está en su ficha, con ejemplos), y no se parece al de los demás. El linaje se nota en qué mira, qué le importa, qué lee y cómo razona, además de en su manera de hablar."""


def sistema_persona(M, pid):
    """Mismo prefijo en todas las llamadas de una persona: se cachea."""
    return [REGLAS_PERSONA, mundo_breve(M), "QUIÉN ERES:\n" + M.ficha(pid)]


def sistema_secundario(M, sid):
    s = M.secundarios[sid]
    return [REGLAS_PERSONA, mundo_breve(M),
            f"QUIÉN ERES: {s['nombre']}, {s['papel']}. Lo que sabes: {s['sabe']} Tu manera de hablar: {s['voz']} "
            "No eres psicogeógrafo: vives tu vida y hablas de lo tuyo."]


def fmt_presentes(M, E, pid, presentes):
    a = E["agentes"].get(pid)
    lineas = []
    for o in presentes:
        if o == pid:
            continue
        r = a["relaciones"].get(o) if a else None
        if r:
            op = f" Lo que piensas: {r['opinion']}" if r.get("opinion") else ""
            lineas.append(f"- {M.nombre(o)}: {r.get('hecho', '')}{op}")
        elif o in M.secundarios:
            lineas.append(f"- {M.nombre(o)}: {M.secundarios[o]['papel']}.")
        else:
            lineas.append(f"- {M.nombre(o)}: no os conocéis; es la primera vez que habláis.")
    return "\n".join(lineas) or "- nadie"


def persona_ahora(M, E, pid, presentes):
    a = E["agentes"][pid]
    t = [f"Tu cuerpo y tu ánimo: {fmt_estado(a['estado'])}.",
         f"Lo que te ha pasado hoy:\n{fmt_hoy(a, 10)}",
         f"Lo que piensas ahora: {a.get('pensamiento') or '(nada en particular)'}",
         f"Lo que sabes de quienes están contigo:\n{fmt_presentes(M, E, pid, presentes)}",
         f"Lo que has leído en el archivo (solo puedes citar esto):\n{fmt_cuaderno(M, a, 8)}"]
    t += fmt_saber(M, a)
    if a["diario"]:
        t.append(f"Lo último que escribiste en tu diario: {a['diario'][-1]['texto'][:400]}")
    if a.get("sueno") and a.get("contar_sueno") not in (None, "nadie"):
        t.append(f"Esta noche soñaste esto y tienes ganas de contarlo: {a['sueno']}")
    return "\n".join(t)


def fmt_saber(M, a, n=6):
    t = []
    if a.get("aprendido"):
        t.append("Lo que has aprendido esta semana en la biblioteca del Ateneo:\n" + "\n".join(f"- {M.nota_acervo(x)}" for x in a["aprendido"][-n:] if x in M.acervo))
    if a.get("saberes"):
        t.append("Cosas que te han contado esta semana:\n" + "\n".join(f"- {x}" for x in a["saberes"][-n:]))
    return t


def simbolos_lugar(M, E, pid, lugar, n=2, rng=None):
    """Lo que esta persona sabe y que este lugar le puede traer a la cabeza."""
    import random
    a = E["agentes"].get(pid, {})
    conocidas = [x for x in M.acervo_lugar(lugar) if M.sabe(pid, x["id"], a.get("aprendido", []))]
    if not conocidas:
        return ""
    elegidas = (rng or random).sample(conocidas, min(n, len(conocidas)))
    return ("Lo que sabes y este sitio te puede traer a la cabeza (si viene a cuento, no lo recites):\n"
            + "\n".join(f"- {x['voz']}: {x['idea']}" for x in elegidas))


def fmt_transcripcion(M, pid, lineas):
    if not lineas:
        return "(todavía nadie ha dicho nada)"
    return "\n".join(f"{'Tú' if l['quien'] == pid else M.nombre(l['quien'])}: {l['texto']}" for l in lineas)


FORMA_TURNO = ("Habla como hablas tú (mira tu manera de hablar y tus ejemplos en tu ficha), como en la vida: a veces tres palabras, a veces una explicación larga; "
               "no todas tus intervenciones han de medir lo mismo ni acabar en una frase redonda. "
               "JSON: {\"texto\": \"lo que dices (de 1 a 60 palabras), o cadena vacía si callas\", "
               "\"gesto\": \"solo si haces algo que importe (cinco a diez palabras); casi siempre null\", \"a\": \"id de a quien te diriges, o null\", "
               "\"terminar\": true si para ti la conversación se acaba aquí (te despides o te vas), si no false, "
               "\"confidencia\": \"si estás confiando algo en privado, de qué va en tres palabras; si no, null\"}")


def turno(M, E, pid, presentes, lugar, ctx, lineas, n, maximo, ultima=False):
    """Una intervención de una persona en una conversación. pid puede ser uno de los ocho o un secundario."""
    otros = ", ".join(f"{M.nombre(o)} (id {o})" for o in presentes if o != pid)
    partes = [f"Estás en {M.nombre(lugar)}. Es {ctx['dia_semana']}, {ctx['bloque_nombre'].lower()} ({ctx['hora']}). "
              f"{M.descripcion(lugar, ctx['bloque'])} Tiempo: {ctx['tiempo_texto']}.",
              f"Estás con: {otros}."]
    if pid in E["agentes"]:
        partes.append(persona_ahora(M, E, pid, presentes))
        sl = simbolos_lugar(M, E, pid, lugar)
        if sl:
            partes.append(sl)
    partes.append(f"Lo que se ha dicho hasta ahora:\n{fmt_transcripcion(M, pid, lineas)}")
    if not lineas:
        partes.append("Hablas tú primero. Empieza por algo concreto: un saludo, el tiempo, lo que estabas haciendo, lo que te ha traído aquí.")
    elif ultima:
        partes.append("La otra persona da la conversación por terminada. Contesta brevemente o despídete.")
    else:
        partes.append(f"Te toca (intervención {n + 1}; la conversación no pasará de {maximo}). "
                      "Responde a lo que te han dicho como lo harías tú, o calla si no tienes nada que decir.")
    partes.append(FORMA_TURNO)
    sis = sistema_persona(M, pid) if pid in E["agentes"] else sistema_secundario(M, pid)
    return sis, "\n\n".join(partes)


def tras_conversacion(M, E, pid, presentes, lugar, lineas):
    otros = [o for o in presentes if o != pid]
    usuario = (
        f"Acabas de hablar en {M.nombre(lugar)} con {', '.join(M.nombre(o) for o in otros)}. Esto es lo que se dijo:\n"
        f"{fmt_transcripcion(M, pid, lineas)}\n\n"
        f"Lo que sabías de ellos antes:\n{fmt_presentes(M, E, pid, presentes)}\n\n"
        f"Iniciativas en Suer:\n{fmt_iniciativas(M, E)}\n\n"
        "Piensa en lo que te llevas de esta conversación, desde ti.\n"
        "JSON: {\"recuerdo\": \"lo que te queda de esta conversación, una o dos frases en primera persona\", "
        "\"opiniones\": {\"<id>\": \"lo que ahora piensas de esa persona, una frase\"}, \"animo\": -1, 0 o 1, "
        "\"plan\": \"qué piensas hacer después, o null\", "
        "\"aprendido\": \"si alguien te ha contado algo de símbolos, tradiciones, historia o leyendas que no sabías y te ha interesado, resúmelo en una frase con tus palabras y di quién te lo contó; si no, null\", "
        "\"apoya\": \"id de una iniciativa de Suer a la que decides sumarte después de esta conversación, o null (casi siempre null)\", "
        "\"propuesta\": null, salvo que TÚ hayas formulado de verdad una correspondencia entre lugares (una relación oculta que crees ver); "
        "entonces {\"afirma\": \"...\", \"lugares\": [\"id\"], \"apoyo\": \"en qué te apoyas\", \"deja_fuera\": \"lo que no explica\"}}"
    )
    return sistema_persona(M, pid), usuario


def turno_tertulia(M, E, pid, asistentes, fase, objetor, escribano, ctx, lineas, extra=""):
    otros = ", ".join(f"{M.nombre(o)} (id {o})" for o in asistentes if o != pid)
    desac = "\n".join(f"- {d['texto']}" for d in E["desacuerdos"][-6:]) or "- (ninguno todavía)"
    papel = ""
    if pid == objetor:
        papel = "Esta tarde te toca ser el objetor: llevas la contraria a lo que parezca acuerdo, aunque sea por honradez y no por gusto. "
    if pid == escribano:
        papel += "Esta tarde eres el escribano: al final resumirás la tertulia en el Libro. "
    fases = {
        "ronda": "Acabáis de llegar y aún no se ha entrado en la cuestión. Si quieres, cuenta algo de tu día (un paseo, un documento, un encuentro, un sueño); "
                 "o saluda, pide algo a Fermín en la barra y escucha. Nadie está obligado a contar nada.",
        "cuestion": "Ahora cada uno dice qué piensa de la cuestión de la tarde, desde su manera de ver y desde lo que ha vivido estos días.",
        "replica": "Ahora se replica: contesta a lo que alguien ha dicho, discrepa, matiza, pregunta o bromea." + extra,
    }
    partes = [f"Tertulia del {ctx['dia_semana']} en el café del Ateneo, a las siete. Tiempo: {ctx['tiempo_texto']}. Sirve Fermín, el conserje del Ateneo (Pep no está aquí: él lleva el Café del Rincón, en otra calle).",
              f"Cuestión de la tarde: {E['cuestion']}",
              f"En la mesa contigo: {otros}.",
              papel,
              persona_ahora(M, E, pid, asistentes),
              f"Noticias del día: {'; '.join(n['titulo'] for n in ctx.get('noticias', [])) or 'ninguna'}",
              f"Desacuerdos que quedaron abiertos otros días:\n{desac}",
              f"Correspondencias que se han propuesto en Suer esta semana:\n{fmt_correspondencias(E)}",
              f"Iniciativas en Suer:\n{fmt_iniciativas(M, E)}",
              f"Lo que se ha dicho esta tarde:\n{fmt_transcripcion(M, pid, lineas)}",
              fases[fase],
              FORMA_TURNO.replace("(de 1 a 60 palabras)", "(de 1 a 70 palabras)")]
    return sistema_persona(M, pid), "\n\n".join(p for p in partes if p)


def escribano(M, E, pid, asistentes, ctx, lineas):
    usuario = (
        f"Eres el escribano de la tertulia de hoy en el café del Ateneo. Cuestión: {E['cuestion']}\n"
        f"Asistentes: {', '.join(f'{M.nombre(o)} (id {o})' for o in asistentes)}.\n"
        f"Lo que se dijo:\n{fmt_transcripcion(M, pid, lineas)}\n\n"
        "Escribe la entrada del Libro de la tertulia con tus palabras, como un acta sencilla (no tienes por qué ser neutral, pero no falsees lo que dijo nadie). "
        "Después la leerás en voz alta.\n"
        "Responde en texto, sin JSON, exactamente con este formato:\n"
        "NOTA:\n<la entrada del Libro, de 60 a 120 palabras>\n"
        "DESACUERDOS:\n- <lo que queda abierto>\n- <...>\n"
        "CUESTIÓN PARA MAÑANA:\n<la cuestión que propones para mañana>"
    )
    return sistema_persona(M, pid), usuario


def valoracion(M, E, pid, asistentes, lineas, nota, escribano_id):
    usuario = (
        f"Sales de la tertulia del café del Ateneo. Cuestión: {E['cuestion']}\n"
        f"Lo que se dijo:\n{fmt_transcripcion(M, pid, lineas)}\n\n"
        f"{'Tu' if pid == escribano_id else 'El'} resumen para el Libro{'' if pid == escribano_id else ', escrito por ' + M.nombre(escribano_id)}: {nota}\n\n"
        f"Lo que sabías de los demás:\n{fmt_presentes(M, E, pid, asistentes)}\n\n"
        f"Correspondencias propuestas en Suer:\n{fmt_correspondencias(E)}\n\n"
        f"Iniciativas en Suer:\n{fmt_iniciativas(M, E)}\n\n"
        "JSON: {\"valoracion\": \"acepta | matiza | rechaza: motivo breve, sobre el resumen del Libro\", "
        "\"adhesiones\": [{\"correspondencia\": \"id\", \"postura\": \"se adhiere | simpatiza | rechaza\"}] (solo las que hayan salido o te importen; puede ser []), "
        "\"opiniones\": {\"<id>\": \"lo que ahora piensas de esa persona, una frase\"} (solo de quien te haya dejado huella), "
        "\"recuerdo\": \"lo que te llevas de esta tarde, una o dos frases en primera persona\", "
        "\"aprendido\": \"si alguien ha contado algo de símbolos, tradiciones, historia o leyendas que no sabías y te ha interesado, una frase con tus palabras y quién lo dijo; si no, null\", "
        "\"apoya\": \"id de una iniciativa de Suer a la que decides sumarte después de esta tarde, o null (casi siempre null)\", "
        "\"propuesta\": null, salvo que TÚ hayas formulado esta tarde una correspondencia entre lugares; entonces "
        "{\"afirma\": \"...\", \"lugares\": [\"id\"], \"apoyo\": \"...\", \"deja_fuera\": \"...\"}}"
    )
    return sistema_persona(M, pid), usuario


# ====================================================================== visiones y llegadas
def vision(M, E, pid, lugar, ctx, previas):
    a = E["agentes"][pid]
    L = M.lugares[lugar]
    clave = "noche" if ctx["bloque"] in ("noche",) else "crepusculo" if ctx["bloque"] == "crepusculo" else "alba" if ctx["bloque"] == "alba" else "dia"
    usuario = (
        f"Ahora mismo {M.nombre(pid)} está en {L['nombre']}. Es {ctx['dia_semana']}, {ctx['bloque_nombre'].lower()} ({ctx['hora']}). "
        f"Tiempo: {ctx['tiempo_texto']}. {ctx.get('luna', '')}\n"
        f"El lugar a esta hora: {L.get('contemplar', {}).get(clave, '')} Detalles: {'; '.join(L.get('detalles', []))}. Lo que se cuenta de él: {'; '.join(L.get('temas', []))}.\n"
        f"Su cuerpo y su ánimo: {fmt_estado(a['estado'])}.\n"
        f"Lo que ha vivido hoy:\n{fmt_hoy(a, 8)}\n"
        f"Lo que ha leído en el archivo:\n{fmt_cuaderno(M, a, 5)}\n"
        f"Lo último que soñó: {a.get('sueno') or '(nada que recuerde)'}\n"
        f"{simbolos_lugar(M, E, pid, lugar, 3)}\n"
        f"Visiones que ya han tenido otros o ella misma esta semana (no las repitas): {'; '.join(previas) or 'ninguna'}\n\n"
        f"Escribe la experiencia visionaria o sobrenatural que vive ahora {M.nombre(pid)}, sin que nadie más la perciba. "
        "Puede ser una visión (figuras, una escena de otro siglo superpuesta al lugar), una voz o un sonido, una presencia, "
        "el lugar que se transfigura, el tiempo que se dobla, un objeto que parece mirar, un saber súbito que no sabe de dónde le viene... "
        "Elige lo que esta persona, con su formación, su vida interior y lo que ha vivido estos días, podría experimentar aquí y ahora. "
        "Intensa, sensorial y concreta, nacida de la materia del lugar (piedra, luz, agua, papel, sonido, plantas). "
        "Ocurre de verdad: no la expliques ni la desmientas, y no expliques ninguna cosmología. Puede traer a la memoria algo de lo que esta persona sabe de símbolos y tradiciones, sin convertirlo en lección. "
        "Prosa sencilla y concreta, sin grandilocuencia. Cuenta también cómo reacciona esta persona, según es: con susto, con duda, con calma, buscando una explicación. "
        "De 120 a 220 palabras, en tercera persona cercana y en presente.\n"
        "JSON: {\"titulo\": \"tres a seis palabras\", \"texto\": \"...\", "
        "\"huella\": \"lo que le queda después: una imagen, una palabra, una certeza o una duda; una frase\", "
        "\"efecto\": {\"inquietud\": de -2 a 3, \"apertura\": de -1 a 3, \"energia\": de -3 a 1}}"
    )
    return sistema(M, M.ficha(pid)), usuario


def llegada(M, E, dia, resumen, publicos):
    existentes = "; ".join(f"{s['nombre']} ({s['papel']})" for s in M.secundarios.values())
    usuario = (
        f"Termina el día {dia} de la semana en Suer. Esto es lo que ha pasado hoy:\n{resumen}\n\n"
        f"Cuestión abierta para mañana en la tertulia: {E['cuestion']}\n"
        f"Desacuerdos abiertos: {'; '.join(d['texto'] for d in E['desacuerdos'][-4:]) or 'ninguno'}\n"
        f"Vecinos secundarios que ya existen: {existentes}\n\n"
        "Decide si mañana aparece en la vida de Suer alguien nuevo: un forastero que llega o un vecino que todavía no había salido. "
        "Solo si lo pide la semana de forma natural (alguien ligado a lo que está pasando: un familiar, un técnico de la obra, una investigadora, "
        "un antiguo vecino, alguien que busca algo). Casi siempre la respuesta es no. Si aparece, no viene a resolver ningún misterio: "
        "trae su vida, sus intereses y lo que sabe, que puede ser parcial o equivocado. Nombre y apellidos españoles; habla castellano.\n"
        f"Lugares donde puede estar (ids): {', '.join(publicos)}. Momentos del día: alba, manana, mediodia, comida, tarde, crepusculo, noche.\n"
        "JSON: {\"llega\": false} o {\"llega\": true, \"persona\": {\"nombre\": \"...\", \"edad\": 0, "
        "\"papel\": \"quién es, en una línea, con su edad\", \"motivo\": \"por qué aparece ahora\", "
        "\"sabe\": \"lo que sabe y lo que busca, dos o tres frases\", \"voz\": \"cómo habla\", "
        "\"donde\": {\"<id de lugar>\": [\"momentos\"]}, "
        "\"aspecto\": {\"capa\": \"#rrggbb\", \"pelo\": \"#rrggbb\", \"piel\": \"#rrggbb\"}}}"
    )
    return sistema(M), usuario


# ====================================================================== iniciativas y crónica
def inauguracion(M, E, ini, ctx):
    gente = ", ".join(M.nombre(x) for x in [ini["impulsa"]] + ini["apoyos"])
    sitio = f"en {M.nombre(ini['local'])} ({M.lugares[ini['local']].get('funcion', '')} Detalles: {'; '.join(M.lugares[ini['local']].get('detalles', []))})" if ini.get("local") else "sin sitio propio"
    usuario = (
        f"Hoy, {ctx['dia_semana']} ({ctx['bloque_nombre'].lower()}), se inaugura o se pone en marcha en Suer: «{ini['nombre']}». {ini['que']}\n"
        f"La impulsa {M.nombre(ini['impulsa'])}; han ayudado: {gente}. Lugar: {sitio}.\n"
        f"Cómo ha ido hasta llegar aquí:\n" + "\n".join(f"- día {h['dia']}: {h['texto']}" for h in ini["historial"][-8:]) + "\n\n"
        "Cuenta cómo es ese momento, como lo contaría un vecino que estuvo: quién va, qué hay, qué se dice, qué falla, alguna reacción de la ciudad. "
        "Sin solemnidad: es una cosa pequeña de una ciudad media. De 80 a 150 palabras.\n"
        "JSON: {\"texto\": \"...\", \"nombre_corto\": \"nombre breve para un rótulo, dos o tres palabras\", "
        "\"interior\": \"museo | sala | taller | club\", \"piezas\": [\"tres a cinco cosas concretas que hay dentro o que la forman\"]}"
    )
    return sistema(M), usuario


def cronica(M, E, dia, ctx, resumen):
    usuario = (
        f"Termina el día {dia} ({ctx['dia_semana']}) de la semana en Suer. Esto es lo que ha pasado, en bruto:\n{resumen}\n\n"
        "Escribe la crónica del día para quien sigue la simulación desde fuera y no ha podido leerlo todo: lo importante, lo curioso, "
        "quién se ha acercado o se ha distanciado de quién, qué se ha descubierto, qué ha quedado en el aire. Como un buen cronista local: "
        "claro, concreto, con algo de gracia, sin adjetivos de más ni solemnidad. Llama a la gente por su nombre de pila. "
        "Puedes contar lo que han escrito en sus diarios, porque esta crónica no la leen ellos. De 250 a 400 palabras, en tres a cinco párrafos.\n"
        "JSON: {\"titulo\": \"...\", \"texto\": \"párrafos separados por una línea en blanco\", \"destacados\": [\"tres a cinco frases cortas con lo más importante\"]}"
    )
    return sistema(M), usuario
