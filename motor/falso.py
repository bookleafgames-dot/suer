"""Respuestas inventadas para probar la mecánica sin gastar (SUER_FALSO=1)."""
import random

R = random.Random(7)
FRASES = [
    "Hace un frío de piedra esta mañana.", "¿Has visto la luz sobre la torre?", "No sé si es la ciudad o soy yo.",
    "Me han dicho en el café que vuelve a hablarse del pabellón 6.", "Eso no consta en ningún sitio.",
    "Hay calles que se acuerdan de todo.", "Tengo que volver al archivo antes de que cierren.",
    "Mercè dice que estoy loco, y probablemente tiene razón.", "Lo apunto, por si acaso.",
]


def responder(tipo, p):
    if tipo == "decision":
        ab = p.get("abiertos") or ["mercado"]
        if p.get("obligacion"):
            return {"accion": "trabajar", "lugar": p["obligacion"]["lugar"], "pensamiento": "Toca trabajar, qué remedio."}
        if p.get("bloque") == "crepusculo" and R.random() < 0.7:
            return {"accion": "tertulia", "lugar": "ateneo", "pensamiento": "A ver qué dicen hoy en el café."}
        acc = R.choice(["caminar", "contemplar", "buscar", "archivo", "obra", "contemplar", "iniciativa"])
        d = {"accion": acc, "lugar": R.choice(ab), "pensamiento": R.choice(FRASES)}
        if acc == "iniciativa":
            d["iniciativa"] = R.choice([{"id": "I1", "paso": "Habla con el dueño del local y limpia el escaparate."},
                                        {"id": None, "nombre": "Gabinete de las cosas de Suer", "que": "Un pequeño museo con lo que la ciudad ha ido tirando.", "local": "local_pozo", "paso": "Pregunta por el alquiler."},
                                        {"id": None, "nombre": "Ruta de las seis caras", "que": "Una ruta señalizada con azulejos por los sitios de la leyenda.", "local": None, "paso": "Dibuja el recorrido."}])
        if acc == "buscar":
            d["persona"] = R.choice([x for x in p["personajes"] if x != p["pid"]] + ["remei", "pep"])
        if acc == "archivo":
            d["consulta"] = R.choice(["1911 congreso", "juderia abenafia", "sanatorio pabellon 6", "riada 1874", "torre sexta cara", "AS-2-08"])
            d["lugar"] = "ateneo"
        if p.get("bloque") == "alba":
            d["contar_sueno"] = R.choice(["nadie", "tertulia"])
            d["susurro"] = "seguir"
        return d
    if tipo == "conversacion":
        if p.get("tras"):
            out = {"recuerdo": "Me voy pensando en lo que ha dicho del pabellón 6.", "opiniones": {o: "Me ha sorprendido, para bien." for o in p.get("otros", [])},
                   "animo": 1, "plan": "Volver al archivo.", "propuesta": None,
                   "aprendido": R.choice([None, "Que las familias judías se llevaron las llaves de sus casas en 1492 (me lo contó Jordi)."]),
                   "apoya": R.choice([None, None, "I1", "I2"])}
            if R.random() < 0.15:
                out["propuesta"] = {"afirma": "La torre de Santa María y el pabellón 6 se miran a propósito.", "lugares": ["campanario", "sanatorio"],
                                    "apoyo": "Lo que se ve desde la ventana de poniente.", "deja_fuera": "Por qué."}
            return out
        m = p.get("muestras") or FRASES
        texto = "" if R.random() < 0.08 else R.choice(m) + " " + R.choice(FRASES)
        return {"texto": texto, "gesto": R.choice([None, None, "se frota las manos", "mira la torre"]), "a": None,
                "terminar": p.get("n", 0) >= 5 and R.random() < 0.35, "confidencia": None}
    if tipo == "contemplacion":
        return {"nota": "Me quedo un rato quieta. " + (p.get("detalle") or "Nada especial, salvo la luz.") + " Lo apunto sin saber por qué.",
                "recuerdo": "Una luz que no era del todo de hoy.", "inquietud": 1}
    if tipo == "obra":
        return {"titulo": "Apunte del día", "texto": "Tres líneas sobre la piedra mojada y una ventana encendida."}
    if tipo == "archivo":
        return {"notas": [{"sig": s, "nota": "Letra cuidada, una fecha corregida. No cuadra con lo que se cuenta."} for s in p.get("sigs", [])],
                "impresion": "Hay un hueco en 1911.", "pregunta": "¿Quién arrancó el pliego?", "pedira": "AS-2-08"}
    if tipo == "tertulia":
        if p.get("escribano"):
            return {"_texto": "NOTA:\nSe discutió sin acuerdo; queda abierta la pregunta de quién decide qué se conserva.\nDESACUERDOS:\n- Si lo que se oye en la rambla es memoria o agua.\nCUESTIÓN PARA MAÑANA:\n¿Quién tiene derecho a cerrar una puerta de la ciudad?"}
            return {"nota": "Se discutió sin acuerdo; queda abierta la pregunta de quién decide qué se conserva.",
                    "desacuerdos": ["Si lo que se oye en la rambla es memoria o agua."],
                    "cuestion_manana": "¿Quién tiene derecho a cerrar una puerta de la ciudad?"}
        if p.get("valoracion"):
            return {"valoracion": R.choice(["acepta: es justo", "matiza: no del todo", "rechaza: no fue así"]),
                    "adhesiones": [{"correspondencia": c, "postura": "simpatiza"} for c in p.get("correspondencias", [])[:1]],
                    "opiniones": {o: "Hoy ha estado fino." for o in p.get("otros", [])[:1]}, "recuerdo": "Una tarde larga y con humo.", "propuesta": None}
        m = p.get("muestras") or FRASES
        texto = "" if (p.get("fase") == "ronda" and R.random() < 0.3) else R.choice(m) + " " + R.choice(FRASES)
        return {"texto": texto, "gesto": R.choice([None, "pide un cortado a Pep"]), "a": R.choice((p.get("otros") or [None]) + [None]),
                "terminar": False, "confidencia": None}
    if tipo == "noche":
        return {"diario": "Hoy ha sido un día extraño y corriente a la vez. " * 4, "estado": {"energia": 6, "animo": 6, "inquietud": 5, "apertura": 7, "soledad": 5},
                "convicciones": [], "relaciones": {}, "sueno": "Soñé con una escalera que bajaba a una plaza llena de gente sin cara.", "plan": "Volver al archivo."}
    if tipo == "noticias":
        ev = p.get("eventos") or []
        n = [{"seccion": "Ciudad", "titulo": e.split(":")[0], "texto": e} for e in ev]
        n.append({"seccion": "Rumores", "titulo": "Alguien oyó un tren a las 3:14", "texto": "Un vecino de la estación asegura que anoche oyó un tren."})
        return {"noticias": n[:4]}
    if tipo == "anomalia":
        return {"descripcion": "Por un momento, la luz cambia y parece oírse algo bajo el suelo.", "percepciones": {i: "Lo percibe a su manera." for i in p["ids"]}}
    if tipo == "ensayo":
        par = ["La ciudad no se deja leer de una vez. " * 12, "Esta semana caminé por la Judería y por la rambla. " * 10, "Al final, lo que queda es una pregunta. " * 10]
        return {"_texto": f"TÍTULO: La puerta que da abajo\nSUBTÍTULO: Ensayo de {p.get('nombre', '')}\nLUGARES: juderia, puente\n---\n" + "\n\n".join(par)}
    if tipo == "final":
        if p.get("narrar"):
            return {"texto": "La llave gira con un ruido seco. Sube un aire frío que huele a río. Nadie dice nada durante un rato. " * 3}
        if p.get("epilogo"):
            return {"texto": "En las semanas siguientes volvió a lo suyo, aunque no del todo. A veces, al pasar por la calle del Pozo, se paraba un momento. " * 2}
        if p.get("cronica_final"):
            return {"titulo": "Una semana de papeles y de agua", "texto": "Fue una semana de cajas abiertas y puertas cerradas. " * 8 + "\n\n" + "Al final bajaron. " * 10}
        m = p.get("muestras") or FRASES
        return {"texto": R.choice(m) + " " + R.choice(FRASES), "gesto": None, "a": R.choice((p.get("otros") or [None]) + [None]),
                "terminar": False, "confidencia": None, "baja": R.random() < 0.6}
    if tipo == "inauguracion":
        return {"texto": "Vino poca gente pero vino. Pep trajo un termo de café y alguien se dejó un paraguas. " * 3, "nombre_corto": "Gabinete",
                "interior": "museo", "piezas": ["La llave de una casa de la Judería", "Una foto de 1911 rota", "Un azulejo con una rosa de seis pétalos"]}
    if tipo == "cronica":
        return {"titulo": f"Un día de rumores en Suer", "texto": "Fue un día de paseos cortos y conversaciones largas. " * 6 + "\n\n" + "Por la tarde, la tertulia no llegó a nada, como casi siempre. " * 5,
                "destacados": ["Adrià oye voces en el café", "Marta sigue la pista de una furgoneta", "Nadie se pone de acuerdo en la tertulia"]}
    if tipo == "vision":
        return {"titulo": "La campana bajo el agua", "texto": "Durante un instante la piedra se vuelve húmeda y oye, muy abajo, una campana que no toca nadie. " * 4,
                "huella": "Una campana que suena bajo el agua.", "efecto": {"inquietud": 2, "apertura": 2, "energia": -1}}
    if tipo == "llegada":
        if R.random() < 0.6:
            return {"llega": False}
        return {"llega": True, "persona": {"nombre": "Lucía Ferrándiz Soler", "edad": 34, "papel": "Arqueóloga de la Diputación, 34 años",
                "motivo": "Viene a revisar el solar del pabellón 6 antes del derribo.", "sabe": "Sabe de mosaicos romanos y de expedientes de obra; busca un plano de 1891.",
                "voz": "Rápida, técnica, con humor seco.", "donde": {"cafe": ["alba", "comida"], "sanatorio": ["manana", "tarde"], "ateneo": ["mediodia"]},
                "aspecto": {"capa": "#1f9e7a", "pelo": "#3a2a20", "piel": "#e8b892"}}}
    return {}
