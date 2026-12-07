"""Punto de entrada.

Usos:
  python -m motor.main iniciar --fecha 2026-12-07   # prepara la semana (borra el registro)
  python -m motor.main auto                          # ejecuta los bloques que tocan según la hora de Madrid
  python -m motor.main ensayo                        # borra todo y simula un día completo seguido
  python -m motor.main bloque 1 manana               # ejecuta un bloque concreto (pruebas)
"""
import argparse
import datetime as dt
import sys

from . import config, estado
from .llm import CONTADOR, Contador
from .mundo import Mundo
from .sim import Sim


def preparar(M, inicio):
    estado.reiniciar_registro()
    E = estado.estado_inicial(M, inicio)
    estado.guardar(E)
    log = estado.Bitacora(E)
    log(1, "alba", "inicio", inicio=inicio, texto="Comienza la semana en Suer.",
        semana=[(dt.date.fromisoformat(inicio) + dt.timedelta(days=i)).isoformat() for i in range(config.DIAS)])
    estado.guardar(E)
    return E


def cargar_contador(E):
    c = Contador(E.get("coste"))
    CONTADOR.usd, CONTADOR.llamadas, CONTADOR.por_tipo, CONTADOR.tokens = c.usd, c.llamadas, c.por_tipo, c.tokens


def ejecutar(M, E, dia, bloque):
    clave = f"D{dia}-{bloque}"
    if clave in E["hechos"]:
        return False
    print(f"→ {clave}", flush=True)
    Sim(M, E, estado.Bitacora(E)).ejecutar_bloque(dia, bloque)
    E["hechos"].append(clave)
    E["coste"] = CONTADOR.a_dict()
    estado.guardar(E)
    print(f"  gasto acumulado: {E['coste']['usd']:.3f} $ en {E['coste']['llamadas']} llamadas", flush=True)
    return True


def pendientes(E, ahora):
    res = []
    for dia in range(1, config.DIAS + 1):
        for bid, _, _ in config.BLOQUES:
            clave = f"D{dia}-{bid}"
            if clave in E["hechos"] or clave in E.get("saltados", []):
                continue
            if estado.momento(E["inicio"], dia, bid) <= ahora:
                res.append((dia, bid))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("orden", choices=["iniciar", "auto", "ensayo", "bloque", "ensayos", "final"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--fecha", help="Fecha del primer día (AAAA-MM-DD)")
    ap.add_argument("--max", type=int, default=3, help="Máximo de bloques por ejecución en modo auto")
    a = ap.parse_args(argv)
    M = Mundo()

    if a.orden == "iniciar":
        fecha = a.fecha or estado.ahora().date().isoformat()
        preparar(M, fecha)
        print(f"Semana preparada: empieza el {fecha} a las 07:00 (hora de Madrid).")
        return 0

    if a.orden == "ensayo":
        hoy = estado.ahora().date().isoformat()
        E = preparar(M, hoy)
        E["ensayo"] = True
        cargar_contador(E)
        for bid, _, _ in config.BLOQUES:
            ejecutar(M, E, 1, bid)
        print("Escribiendo los ensayos finales de prueba…", flush=True)
        Sim(M, E, estado.Bitacora(E)).ensayos_finales(1)
        E["coste"] = CONTADOR.a_dict()
        estado.guardar(E)
        print(f"Ensayo terminado. Gasto: {E['coste']['usd']:.3f} $")
        return 0

    E = estado.cargar()
    if E is None:
        print("No hay estado: ejecuta primero 'iniciar'.")
        return 0 if a.orden == "auto" else 1
    cargar_contador(E)

    if a.orden == "final":
        from .final import ejecutar_final
        ejecutar_final(Sim(M, E, estado.Bitacora(E)))
        if "D8-manana" not in E["hechos"]:
            E["hechos"].append("D8-manana")
        E["coste"] = CONTADOR.a_dict()
        estado.guardar(E)
        print(f"Final escrito. Gasto total: {E['coste']['usd']:.3f} $")
        return 0

    if a.orden == "ensayos":
        ultimo = max([int(h.split("-")[0][1:]) for h in E["hechos"]] or [1])
        Sim(M, E, estado.Bitacora(E)).ensayos_finales(ultimo)
        E["coste"] = CONTADOR.a_dict()
        estado.guardar(E)
        print(f"Ensayos escritos. Gasto: {E['coste']['usd']:.3f} $")
        return 0

    if a.orden == "bloque":
        dia, bloque = int(a.args[0]), a.args[1]
        E["hechos"] = [h for h in E["hechos"] if h != f"D{dia}-{bloque}"]
        ejecutar(M, E, dia, bloque)
        return 0

    # auto
    if E.get("ensayo"):
        print("El estado actual es de un ensayo. Ejecuta 'iniciar' con la fecha de la semana real.")
        return 0
    if E.get("terminado"):
        print("La semana ha terminado.")
        return 0
    ahora = estado.ahora()
    pend = pendientes(E, ahora)
    # Los bloques que se quedaron atrás más de 20 horas se marcan como saltados
    vigentes = []
    for dia, bid in pend:
        if (ahora - estado.momento(E["inicio"], dia, bid)).total_seconds() > 20 * 3600:
            E.setdefault("saltados", []).append(f"D{dia}-{bid}")
        else:
            vigentes.append((dia, bid))
    estado.guardar(E)
    if not vigentes:
        print("Nada que hacer ahora.")
        return 0
    for dia, bid in vigentes[: a.max]:
        ejecutar(M, E, dia, bid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
