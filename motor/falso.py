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
        acc = R.choice(["caminar", "contemplar", "buscar", "archivo", "obra", "contemplar"])
        d = {"accion": acc, "lugar": R.choice(ab), "pensamiento": R.choice(FRASES)}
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
        ids = p["ids"] + ([p["sec"]] if p.get("sec") else [])
        lineas = []
        for i in range(R.randint(6, 9)):
            q = ids[i % len(ids)]
            m = p.get("muestras", {}).get(q) or FRASES
            lineas.append({"quien": q, "texto": R.choice(m) + " " + R.choice(FRASES)})
        rel = {a: {b: "Me ha sorprendido, para bien." for b in p["ids"] if b != a} for a in p["ids"]}
        out = {"lineas": lineas, "resumen": "Hablan del frío, del pabellón 6 y de lo que cada uno ha visto hoy.", "relaciones": rel,
               "animo": {i: 1 for i in p["ids"]}, "propuesta": None, "confidencias": [], "planes": {}}
        if R.random() < 0.3:
            out["propuesta"] = {"afirma": "La torre de Santa María y el pabellón 6 se miran a propósito.", "lugares": ["campanario", "sanatorio"],
                                "apoyo": "Lo que se ve desde la ventana de poniente.", "deja_fuera": "Por qué.", "propone": p["ids"][0]}
        return out
    if tipo == "contemplacion":
        return {"nota": "Me quedo un rato quieta. " + (p.get("detalle") or "Nada especial, salvo la luz.") + " Lo apunto sin saber por qué.",
                "recuerdo": "Una luz que no era del todo de hoy.", "inquietud": 1}
    if tipo == "obra":
        return {"titulo": "Apunte del día", "texto": "Tres líneas sobre la piedra mojada y una ventana encendida."}
    if tipo == "archivo":
        return {"notas": [{"sig": s, "nota": "Letra cuidada, una fecha corregida. No cuadra con lo que se cuenta."} for s in p.get("sigs", [])],
                "impresion": "Hay un hueco en 1911.", "pregunta": "¿Quién arrancó el pliego?", "pedira": "AS-2-08"}
    if tipo == "tertulia":
        ids = p["ids"]
        lineas = [{"quien": ids[i % len(ids)], "texto": R.choice(p["muestras"][ids[i % len(ids)]]) + " " + R.choice(FRASES)} for i in range(10)]
        return {"lineas": lineas, "nota": "Se discutió sin acuerdo; queda abierta la pregunta.", "valoraciones": {i: "matiza: no del todo" for i in ids},
                "desacuerdos": ["Si lo que se oye en la rambla es memoria o agua."], "propuestas": [],
                "adhesiones": [{"correspondencia": c, "quien": ids[0], "postura": "simpatiza"} for c in p.get("correspondencias", [])[:1]],
                "relaciones": {}, "cuestion_manana": "¿Quién tiene derecho a cerrar una puerta de la ciudad?"}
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
        return {"titulo": f"La puerta que da abajo", "subtitulo": f"Ensayo de {p.get('nombre', '')}", "ensayo": "\n\n".join(par), "lugares": ["juderia", "puente"]}
    return {}
