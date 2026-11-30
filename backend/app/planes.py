"""Prueba de planes (modo planificacion): correr cada plan muchas veces contra la IA enemiga y recomendar.

Un plan es el escenario de un bando en su estado actual, con las ordenes y misiones que el Estado Mayor ya dio: el
ejercicio tal como esta o uno de sus ensayos de F/A (app/ensayos.py). Para probarlo se copia TODO su estado (unidades,
ordenes en curso, misiones programadas, objetivos, zonas, campos minados, contactos...) a una base de datos aparte y se
corre varias veces, cada vez con otra semilla de azar: el bando propio solo cumple su plan (no hay nadie que le de
ordenes nuevas; sus unidades se defienden segun su doctrina) y la IA conduce al enemigo, con el nivel elegido o
alternando prudente, normal y agresiva.

De cada corrida se mide (`medir`): si se cumplieron los objetivos propios, los puntos, las perdidas de los dos bandos,
que unidad enemiga causo las perdidas propias (las amenazas), como termino cada mision aerea propia, que unidades
quedaron sin combustible o municion y si hubo fuego amigo. `resumir` junta las corridas de un plan (probabilidad de
exito, por objetivo, por mision, por amenaza) y `recomendar` compara los planes y escribe las recomendaciones en
palabras. Son cuentas puras y se prueban en tests/test_planes.py.

Cada plan corre en un proceso propio (``python -m app.planes ENTRADA SALIDA``) con su propia base SQLite temporal (ver
routers/planes.py): no toca los ejercicios reales, no frena el servidor y los planes se prueban a la vez.
  ENTRADA (JSON): {"nombre", "bando", "horas", "repeticiones", "enemigo", "instantanea", "base": ruta de la base}
  SALIDA (JSON, se reescribe con el avance): {"estado": "corriendo" | "listo" | "error", "hecho", "total",
                                              "corridas": [medicion, ...], "error"}
Los resultados son estimaciones: valen lo que valen los datos del escenario y el modelo del simulador.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

HORAS_MAX = 8.0
REPETICIONES_MAX = 10
PLANES_MAX = 3
NIVELES = ("prudente", "normal", "agresiva")
ENEMIGO = NIVELES + ("variado",)  # variado: las corridas alternan los tres niveles de la IA enemiga
PASO_S = 300.0
NO_AERONAVE = ("misil_crucero", "misil_balistico", "municion_merodeadora", "torpedo")
BAJO_PCT = 25.0  # combustible o municion por debajo de esto al terminar: hace falta reabastecer
ACTIVAS = ("programada", "en_curso")  # misiones que todavia no terminaron

# tablas que forman el estado del escenario (las de registro -eventos, combates, fotogramas...- no hacen falta)
TABLAS = ("unidades", "ordenes", "misiones", "objetivos", "zonas", "zonas_clima", "campos_minas", "contactos",
          "problemas_militares", "interferencias", "obras", "sonoboyas", "grupos_tarea", "pedidos_pmi")
NO_SE_BORRAN = ("usuarios", "sesiones", "intentos_login", "alembic_version")


# ------------------------------------------------------------------------------------------------ copia del estado
def _a_json(v):
    return v.isoformat() if isinstance(v, (datetime, date)) else v


def instantanea(db, esc) -> dict:
    """Todo el estado del escenario, fila por fila, para reproducirlo en otra base: {"escenario": {...},
    "tablas": {nombre: [fila, ...]}}. Las referencias a usuarios se borran (la otra base no los tiene)."""
    from sqlalchemy import select

    import app.models  # noqa: F401 - registra todas las tablas
    from app.db import Base

    def fila(tabla, r) -> dict:
        d = {k: _a_json(v) for k, v in dict(r).items()}
        for c in tabla.columns:
            if any(fk.column.table.name == "usuarios" for fk in c.foreign_keys):
                d[c.name] = None
        return d

    t_esc = Base.metadata.tables["escenarios"]
    escenario = fila(t_esc, db.execute(select(t_esc).where(t_esc.c.id == esc.id)).mappings().one())
    tablas = {}
    for nombre in TABLAS:
        t = Base.metadata.tables.get(nombre)
        if t is None or "escenario_id" not in t.c:
            continue
        tablas[nombre] = [fila(t, r) for r in db.execute(select(t).where(t.c.escenario_id == esc.id)).mappings()]
    return {"escenario": escenario, "tablas": tablas}


def _de_json(tabla, d: dict) -> dict:
    salida = {}
    for k, v in d.items():
        c = tabla.c.get(k)
        if c is None:
            continue  # columna que esta base no tiene
        if isinstance(v, str):
            try:
                tipo = c.type.python_type
            except NotImplementedError:
                tipo = str
            if tipo is datetime:
                v = datetime.fromisoformat(v)
            elif tipo is date:
                v = date.fromisoformat(v)
        salida[k] = v
    return salida


def reponer(db, inst: dict, nuevo_id: int, cambios: dict) -> None:
    """Vacia la base de prueba y vuelve a cargar el plan con el escenario bajo el id `nuevo_id` (un id nuevo en cada
    corrida: asi ningun estado en memoria del motor pasa de una corrida a la otra)."""
    import app.models  # noqa: F401
    from app.db import Base

    for t in reversed(Base.metadata.sorted_tables):
        if t.name not in NO_SE_BORRAN:
            db.execute(t.delete())
    t_esc = Base.metadata.tables["escenarios"]
    db.execute(t_esc.insert(), [_de_json(t_esc, {**inst["escenario"], **cambios, "id": nuevo_id})])
    for nombre, filas in inst["tablas"].items():
        t = Base.metadata.tables.get(nombre)
        if t is not None and filas:
            db.execute(t.insert(), [_de_json(t, {**f, "escenario_id": nuevo_id}) for f in filas])
    db.commit()


# ------------------------------------------------------------------------------------------------ medicion
def _enemigo(bando: str) -> str:
    return "rojo" if bando == "azul" else "azul"


def _es_aeronave(u) -> bool:
    return u.tipo == "aerea" and u.clase not in NO_AERONAVE


def foto_inicial(db, esc, bando: str) -> dict:
    """Lo que hay al empezar la corrida: fuerza de cada unidad, unidades ya destruidas, objetivos pendientes del bando y
    misiones propias que todavia no terminaron."""
    from app.models.mision import Mision
    from app.models.objetivo import Objetivo
    from app.models.orden import Orden
    from app.models.unidad import Unidad

    us = db.query(Unidad).filter(Unidad.escenario_id == esc.id).all()
    propias = {u.id for u in us if u.bando == bando}
    ordenes = sum(1 for o in db.query(Orden).filter(Orden.escenario_id == esc.id, Orden.estado.in_(("pendiente", "en_ejecucion")))
                  if o.unidad_id in propias)
    return {
        "ordenes": ordenes,
        "fuerza": {u.id: float(u.fuerza) for u in us},
        "destruidas": [u.id for u in us if u.estado == "destruida"],
        "objetivos": [o.id for o in db.query(Objetivo).filter(Objetivo.escenario_id == esc.id, Objetivo.bando == bando,
                                                              Objetivo.estado == "pendiente")],
        "misiones": [m.id for m in db.query(Mision).filter(Mision.escenario_id == esc.id, Mision.bando == bando,
                                                           Mision.estado.in_(ACTIVAS))],
        "segundos": float(esc.sim_segundos or 0.0),
    }


_MISIL_DE = re.compile(r"^(.+?) \d+/\d+ de (.+)$")


def nombre_amenaza(nombre: str) -> str:
    """Los misiles se nombran «Tomahawk 1/2 de Destructor rojo»: cuentan juntos como «Misiles Tomahawk de Destructor
    rojo» (la amenaza es el lanzador)."""
    m = _MISIL_DE.match(nombre or "")
    return f"Misiles {m.group(1)} de {m.group(2)}" if m else nombre


def _tipo_amenaza(atacante, defensor) -> str:
    from app.engine import catalogo

    if atacante is None:
        return "otra"
    if catalogo.es_misil(atacante):
        return "misil"
    if atacante.tipo == "aerea":
        return "aerea"
    if defensor is not None and defensor.tipo == "aerea":
        return "antiaerea"
    return "naval" if atacante.tipo == "naval" else "terrestre"


def medir(db, esc, bando: str, inicio: dict) -> dict:
    """Lo que paso en una corrida para el bando del plan (y lo que perdio el enemigo)."""
    from app.engine import objetivos as objetivos_mod
    from app.models.aar import Combate
    from app.models.mision import Mision
    from app.models.objetivo import Objetivo
    from app.models.unidad import Unidad

    enemigo = _enemigo(bando)
    us = {u.id: u for u in db.query(Unidad).filter(Unidad.escenario_id == esc.id)}
    f0 = inicio["fuerza"]
    ya = set(inicio["destruidas"])

    def perdida(u) -> float:  # fuerza perdida en la corrida, en fraccion (0..1)
        return max(0.0, f0.get(u.id, 100.0) - float(u.fuerza)) / 100.0

    def perdidas(b: str) -> dict:
        xs = [u for u in us.values() if u.bando == b and u.id not in ya]
        aire = [u for u in xs if _es_aeronave(u)]
        sup = [u for u in xs if not _es_aeronave(u) and u.tipo != "aerea"]
        return {"aeronaves": round(sum((u.aeronaves or 1) for u in aire), 1),
                "aeronaves_perdidas": round(sum((u.aeronaves or 1) * perdida(u) for u in aire), 2),
                "unidades": len(sup),
                "destruidas": sum(1 for u in sup if u.estado == "destruida"),
                "fuerza_perdida": round(sum(perdida(u) for u in sup), 2)}

    objs = {o.id: o for o in db.query(Objetivo).filter(Objetivo.escenario_id == esc.id, Objetivo.bando == bando)}
    objetivos = [{"id": i, "nombre": objs[i].nombre, "tipo": objs[i].tipo, "estado": estado_al_cierre(objs[i], us)}
                 for i in inicio["objetivos"] if i in objs]
    marcador = objetivos_mod.marcador(db, esc)

    amenazas: dict[str, dict] = {}
    fuego_amigo = 0
    for c in db.query(Combate).filter(Combate.escenario_id == esc.id):
        if c.atacante_bando == c.defensor_bando == bando:
            fuego_amigo += 1
            continue
        if c.defensor_bando != bando or c.atacante_bando != enemigo:
            continue
        d, a = us.get(c.defensor_id), us.get(c.atacante_id)
        nombre, tipo = nombre_amenaza(c.atacante_nombre), _tipo_amenaza(a, d)
        if nombre != c.atacante_nombre:
            tipo = "misil"  # los misiles de un mismo lanzador cuentan juntos
        x = amenazas.setdefault(nombre, {"nombre": nombre, "clase": a.clase if a else "", "tipo": tipo,
                                         "aeronaves": 0.0, "unidades": 0.0})
        if d is not None and _es_aeronave(d):
            x["aeronaves"] += (d.aeronaves or 1) * c.perdida_defensor / 100.0
        else:
            x["unidades"] += c.perdida_defensor / 100.0
    misiones = []
    for m in db.query(Mision).filter(Mision.id.in_(inicio["misiones"] or [-1])).order_by(Mision.id):
        u = us.get(m.unidad_id) if m.unidad_id else None
        misiones.append({"id": m.id, "nombre": m.nombre or f"Misión {m.id}", "rol": m.rol, "estado": m.estado,
                         "resultado": (m.resultado or "")[:200],
                         "aeronaves_perdidas": round((u.aeronaves or 1) * perdida(u), 2) if u else 0.0})
    bajos = sorted(u.nombre for u in us.values()
                   if u.bando == bando and u.estado == "activa" and u.tipo != "base" and u.clase not in NO_AERONAVE
                   and (_bajo(u, "combustible") or _bajo(u, "municion")))
    return {
        "exito": exito(objetivos),
        "objetivos": objetivos,
        "puntos": (marcador.get(bando) or {}).get("total", 0), "puntos_enemigo": (marcador.get(enemigo) or {}).get("total", 0),
        "propias": perdidas(bando), "enemigas": perdidas(enemigo),
        "destruidas_propias": sorted(u.nombre for u in us.values()
                                     if u.bando == bando and u.estado == "destruida" and u.id not in ya),
        "amenazas": [dict(v, aeronaves=round(v["aeronaves"], 2), unidades=round(v["unidades"], 2))
                     for v in amenazas.values() if v["aeronaves"] or v["unidades"]],
        "misiones": misiones, "sin_abastecimiento": bajos, "fuego_amigo": fuego_amigo,
        "horas": round((float(esc.sim_segundos or 0.0) - inicio["segundos"]) / 3600.0, 2),
        "ordenes_iniciales": inicio.get("ordenes", 0) + len(inicio["misiones"]),
    }


LOGRADOS = ("cumplido", "mantenido")


def estado_al_cierre(o, unidades: dict) -> str:
    """Como quedo el objetivo al terminar la prueba: "cumplido" o "fallido" (ya resuelto), "mantenido" (proteger con la
    unidad viva: se sostuvo durante toda la prueba), "en_curso" (ocupar con la zona tomada, sin completar el tiempo
    pedido) o "pendiente"."""
    if o.estado in ("cumplido", "fallido"):
        return o.estado
    if o.tipo == "proteger":
        u = unidades.get(o.unidad_id)
        return "mantenido" if u is not None and u.estado != "destruida" else "fallido"
    if o.tipo == "ocupar" and (o.progreso or 0) > 0:
        return "en_curso"
    return "pendiente"


def exito(objetivos: list[dict]) -> bool:
    """La corrida es un exito si se lograron todos los objetivos concretos del bando (los de efecto dependen de ellos;
    solo cuentan si no hay otros)."""
    concretos = [o for o in objetivos if o.get("tipo") != "efecto"] or objetivos
    return bool(concretos) and all(o["estado"] in LOGRADOS for o in concretos)


def _bajo(u, campo: str) -> bool:
    v = getattr(u, campo, None)
    return v is not None and float(v) < BAJO_PCT


# ------------------------------------------------------------------------------------------------ resumen
def _estad(xs: list[float]) -> dict:
    if not xs:
        return {"media": 0.0, "min": 0.0, "max": 0.0}
    return {"media": round(sum(xs) / len(xs), 1), "min": round(min(xs), 1), "max": round(max(xs), 1)}


def _pct(k: int, n: int) -> int:
    return round(100.0 * k / n) if n else 0


def confianza(n: int) -> str:
    return "baja" if n < 5 else "media" if n < 10 else "alta"


def resumir(corridas: list[dict]) -> dict:
    """Junta las corridas de un plan. `corridas`: [{"medicion": {...}, "enemigo": nivel}, ...]."""
    ms = [c["medicion"] for c in corridas]
    n = len(ms)
    if not n:
        return {"corridas": 0}
    objetivos: dict[int, dict] = {}
    for m in ms:
        for o in m["objetivos"]:
            x = objetivos.setdefault(o["id"], {"nombre": o["nombre"], "tipo": o.get("tipo", ""), "cumplido": 0,
                                               "fallido": 0, "en_curso": 0})
            clave = "cumplido" if o["estado"] in LOGRADOS else o["estado"]
            if clave in x:
                x[clave] += 1
    amenazas: dict[str, dict] = {}
    for m in ms:
        for a in m["amenazas"]:
            x = amenazas.setdefault(a["nombre"], {"nombre": a["nombre"], "clase": a["clase"], "tipo": a["tipo"],
                                                  "aeronaves": 0.0, "unidades": 0.0, "corridas": 0})
            x["aeronaves"] += a["aeronaves"] / n
            x["unidades"] += a["unidades"] / n
        for nombre in {a["nombre"] for a in m["amenazas"]}:
            amenazas[nombre]["corridas"] += 1
    total_perdida = sum(a["aeronaves"] + a["unidades"] for a in amenazas.values())
    lista_amenazas = sorted(({**a, "aeronaves": round(a["aeronaves"], 2), "unidades": round(a["unidades"], 2),
                              "parte_pct": _pct(a["aeronaves"] + a["unidades"], total_perdida) if total_perdida else 0,
                              "corridas_pct": _pct(a["corridas"], n)} for a in amenazas.values()),
                            key=lambda a: -(a["aeronaves"] + a["unidades"]))
    misiones: dict[int, dict] = {}
    for m in ms:
        for x in m["misiones"]:
            y = misiones.setdefault(x["id"], {"nombre": x["nombre"], "rol": x["rol"], "cumplida": 0, "veces": 0,
                                              "aeronaves_perdidas": 0.0, "motivos": Counter()})
            y["veces"] += 1
            y["aeronaves_perdidas"] += x["aeronaves_perdidas"]
            if x["estado"] == "cumplida":
                y["cumplida"] += 1
            elif x["estado"] not in ACTIVAS:
                y["motivos"][_motivo(x["resultado"])] += 1
    por_enemigo: dict[str, list] = defaultdict(list)
    for c in corridas:
        por_enemigo[c.get("enemigo") or "normal"].append(c["medicion"]["exito"])
    bajos = Counter(nombre for m in ms for nombre in set(m["sin_abastecimiento"]))
    destruidas = Counter(nombre for m in ms for nombre in set(m["destruidas_propias"]))
    hay_objetivos = any(m["objetivos"] for m in ms)
    return {
        "corridas": n, "confianza": confianza(n), "hay_objetivos": hay_objetivos,
        "exito_pct": _pct(sum(1 for m in ms if m["exito"]), n) if hay_objetivos else None,
        "objetivos": [{"id": i, "nombre": o["nombre"], "tipo": o["tipo"], "cumplido_pct": _pct(o["cumplido"], n),
                       "fallido_pct": _pct(o["fallido"], n), "en_curso_pct": _pct(o["en_curso"], n)}
                      for i, o in objetivos.items()],
        "puntos": _estad([m["puntos"] for m in ms]), "puntos_enemigo": _estad([m["puntos_enemigo"] for m in ms]),
        "aeronaves": _estad([m["propias"]["aeronaves"] for m in ms]),
        "aeronaves_perdidas": _estad([m["propias"]["aeronaves_perdidas"] for m in ms]),
        "unidades_destruidas": _estad([m["propias"]["destruidas"] for m in ms]),
        "fuerza_perdida": _estad([m["propias"]["fuerza_perdida"] for m in ms]),
        "enemigo_aeronaves_perdidas": _estad([m["enemigas"]["aeronaves_perdidas"] for m in ms]),
        "enemigo_unidades_destruidas": _estad([m["enemigas"]["destruidas"] for m in ms]),
        "amenazas": lista_amenazas[:6],
        "misiones": [{"id": i, "nombre": y["nombre"], "rol": y["rol"], "cumplida_pct": _pct(y["cumplida"], y["veces"]),
                      "aeronaves_perdidas": round(y["aeronaves_perdidas"] / y["veces"], 2),
                      "motivo": y["motivos"].most_common(1)[0][0] if y["motivos"] else ""}
                     for i, y in misiones.items()],
        "por_enemigo": {k: {"corridas": len(v), "exito_pct": _pct(sum(v), len(v))} for k, v in por_enemigo.items()}
        if hay_objetivos else {},
        "sin_abastecimiento": [{"nombre": k, "pct": _pct(v, n)} for k, v in bajos.most_common(8)],
        "destruidas_frecuentes": [{"nombre": k, "pct": _pct(v, n)} for k, v in destruidas.most_common(8)],
        "fuego_amigo_pct": _pct(sum(1 for m in ms if m["fuego_amigo"]), n),
        "horas": _estad([m["horas"] for m in ms]),
        "ordenes_iniciales": ms[0].get("ordenes_iniciales", 0),
    }


def _motivo(resultado: str) -> str:
    """El motivo de una mision que no se cumplio, en pocas palabras (del texto que dejo el motor)."""
    t = (resultado or "").lower()
    if "combustible" in t:
        return "combustible"
    if "no pudo despegar" in t or "ninguna aeronave lista" in t:
        return "no pudo despegar"
    if "ya no esta activo" in t or "destruid" in t or "derribad" in t:
        return "grupo derribado"
    if "orden directa" in t:
        return "redirigida"
    if "aterrizo antes" in t:
        return "volvió antes de terminar"
    return "otra"


# ------------------------------------------------------------------------------------------------ recomendaciones
QUE_HACER = {
    "antiaerea": "neutralícela o suprímala antes (SEAD, guerra electrónica o un ataque previo) o trace las rutas fuera de su alcance",
    "aerea": "agregue escolta de caza o una patrulla aérea de combate (CAP) sobre la zona",
    "aerea_superficie": "refuerce la defensa antiaérea de las unidades que ataca o mantenga una patrulla aérea de "
                        "combate (CAP) que la intercepte antes",
    "misil": "refuerce la defensa antimisil y de punto, o ataque antes al lanzador",
    "naval": "manténgase fuera de su alcance o atáquelo primero",
    "terrestre": "bátala antes con fuego de artillería o apoyo aéreo, o evítela",
    "otra": "considérela en el plan",
}
NIVEL_IA = {"prudente": "prudente", "normal": "normal", "agresiva": "agresivo"}


def _clave_orden(r: dict):
    """Para ordenar los planes: mas exito, menos perdidas propias, mas puntos."""
    exito = r["exito_pct"] if r.get("exito_pct") is not None else -1
    perdidas = r["aeronaves_perdidas"]["media"] + r["unidades_destruidas"]["media"]
    return (-exito, round(perdidas, 1), -(r["puntos"]["media"] - r["puntos_enemigo"]["media"]))


def _rec(nivel: str, texto: str, por_que: str = "") -> dict:
    return {"nivel": nivel, "texto": texto, "por_que": por_que}


def recomendaciones_plan(r: dict) -> list[dict]:
    """Recomendaciones para un plan, de la mas importante a la menos ("importante", "aviso" o "bien")."""
    recs: list[dict] = []
    n = r["corridas"]
    if not n:
        return recs
    exito = r.get("exito_pct")
    if not r.get("ordenes_iniciales"):
        recs.append(_rec("importante", "El bando no tiene órdenes ni misiones en curso: el plan está vacío. Dé las "
                                       "órdenes y programe las misiones en el ensayo antes de probarlo.",
                         "En la prueba nadie da órdenes nuevas al bando propio: solo cumple las que ya tiene."))
    if exito is None:
        recs.append(_rec("aviso", "Defina los objetivos del bando para medir el éxito del plan.",
                         "Sin objetivos solo se pueden comparar las pérdidas y los puntos."))
    elif exito < 50:
        recs.append(_rec("importante", f"El plan cumple todos sus objetivos solo en el {exito} % de las simulaciones: "
                                       "revíselo antes de ejecutarlo.",
                         f"{n} corridas contra la IA enemiga."))
    elif exito < 80:
        recs.append(_rec("aviso", f"El plan cumple todos sus objetivos en el {exito} % de las simulaciones: tenga "
                                  "listo un plan alternativo."))
    vacio = not r.get("ordenes_iniciales")
    for o in r["objetivos"]:
        if vacio or exito is None or o.get("tipo") == "efecto" or o["cumplido_pct"] >= 50:
            continue
        if o.get("en_curso_pct", 0) >= 50:
            recs.append(_rec("aviso", f"Objetivo «{o['nombre']}»: la zona se toma, pero al cierre de la prueba aún no "
                                      "se completa el tiempo pedido. Pruebe con más horas o adelante el esfuerzo."))
        elif o["fallido_pct"] >= 50:
            recs.append(_rec("importante", f"Objetivo «{o['nombre']}»: falla en el {o['fallido_pct']} % de las "
                                           "corridas. Asígnele más medios o protéjalo mejor."))
        else:
            recs.append(_rec("importante", f"Objetivo «{o['nombre']}»: se logró solo en el {o['cumplido_pct']} % de las "
                                           "corridas. Asígnele medios, adelante el esfuerzo o pruebe con más horas."))
    for a in r["amenazas"][:3]:
        if a["parte_pct"] >= 25:
            que = QUE_HACER.get(a["tipo"], QUE_HACER["otra"])
            if a["tipo"] == "aerea" and a["unidades"] > a["aeronaves"]:
                que = QUE_HACER["aerea_superficie"]
            primera = not any(x["texto"].startswith("La principal amenaza") for x in recs)
            recs.append(_rec("importante" if a["parte_pct"] >= 40 else "aviso",
                             f"{'La principal amenaza' if primera else 'Otra amenaza'} es «{a['nombre']}»: {que}.",
                             f"Causó el {a['parte_pct']} % de las pérdidas propias (en el {a['corridas_pct']} % de las corridas)."))
    av, perd = r["aeronaves"]["media"], r["aeronaves_perdidas"]["media"]
    if av and perd / av >= 0.15:
        recs.append(_rec("importante", f"Pérdidas aéreas altas: {perd:.1f} de {av:.0f} aeronaves por corrida "
                                       f"({round(100 * perd / av)} %). Reduzca la exposición o refuerce la supresión de defensas."))
    for m in r["misiones"]:
        if m["cumplida_pct"] < 50:
            extra = {"combustible": " Agregue reabastecimiento en vuelo o acorte la ruta.",
                     "no pudo despegar": " Revise la disponibilidad de aeronaves y la base de despegue.",
                     "grupo derribado": " Agregue escolta o cambie la ruta y la altura.",
                     "volvió antes de terminar": " Revise la autonomía y el tiempo en órbita."}.get(m["motivo"], "")
            recs.append(_rec("aviso", f"Misión «{m['nombre']}» ({m['rol']}): se cumplió en el {m['cumplida_pct']} % "
                                      f"de las corridas.{extra}",
                             f"Motivo más frecuente: {m['motivo']}." if m["motivo"] else ""))
    escasos = [x["nombre"] for x in r["sin_abastecimiento"] if x["pct"] >= 50]
    if escasos:
        recs.append(_rec("aviso", "Prevea reabastecimiento (combustible o munición) para: " + ", ".join(escasos[:5]) + ".",
                         "Terminan con menos del 25 % en la mitad de las corridas o más."))
    expuestas = [f"{x['nombre']} ({x['pct']} %)" for x in r["destruidas_frecuentes"] if x["pct"] >= 50]
    if expuestas:
        recs.append(_rec("aviso", "Unidades muy expuestas (destruidas en la mayoría de las corridas): "
                                  + ", ".join(expuestas[:5]) + ". Protéjalas o cambie su tarea."))
    if r["fuego_amigo_pct"]:
        recs.append(_rec("aviso", f"Hubo fuego amigo en el {r['fuego_amigo_pct']} % de las corridas: coordine zonas, "
                                  "corredores y la identificación (IFF)."))
    pe = r.get("por_enemigo") or {}
    if len(pe) > 1:
        peor = min(pe, key=lambda k: pe[k]["exito_pct"])
        mejor = max(pe, key=lambda k: pe[k]["exito_pct"])
        if pe[mejor]["exito_pct"] - pe[peor]["exito_pct"] >= 25:
            recs.append(_rec("aviso", f"El plan es sensible a la conducta del enemigo: frente a uno "
                                      f"{NIVEL_IA.get(peor, peor)} el éxito baja al {pe[peor]['exito_pct']} %."))
    if exito is not None and 30 <= exito <= 70 and n >= 3:
        recs.append(_rec("aviso", "El resultado depende mucho del azar: el plan no es robusto."))
    if exito is not None and exito >= 80 and not any(x["nivel"] == "importante" for x in recs):
        recs.insert(0, _rec("bien", f"Plan sólido: cumple sus objetivos en el {exito} % de las simulaciones."))
    if r["confianza"] == "baja":
        recs.append(_rec("aviso", f"Con {n} corridas la confianza es baja: corra al menos 5 (mejor 10) antes de decidir."))
    return recs


def recomendar(resumenes: list[dict], nombres: list[str]) -> dict:
    """Compara los planes y dice cual conviene: {"mejor": indice | None, "orden": [...], "general": [textos],
    "por_plan": [[recomendacion, ...], ...]}."""
    validos = [i for i, r in enumerate(resumenes) if r.get("corridas")]
    por_plan = [recomendaciones_plan(r) for r in resumenes]
    general: list[str] = []
    if not validos:
        return {"mejor": None, "orden": [], "general": ["No hay resultados todavía."], "por_plan": por_plan}
    orden = sorted(validos, key=lambda i: _clave_orden(resumenes[i]))
    mejor = orden[0]
    r = resumenes[mejor]
    exito = r.get("exito_pct")
    if len(validos) == 1:
        if exito is not None:
            general.append(f"«{nombres[mejor]}» cumple sus objetivos en el {exito} % de las simulaciones, con "
                           f"{r['aeronaves_perdidas']['media']:.1f} aeronaves y {r['unidades_destruidas']['media']:.1f} "
                           "unidades propias perdidas en promedio.")
        if exito is not None and exito < 50:
            general.append("El plan no es satisfactorio: ajústelo con las recomendaciones o diseñe otra forma de acción.")
    elif len({_clave_orden(resumenes[i]) for i in validos}) == 1:
        mejor = None
        general.append("Los planes dieron el mismo resultado: revise que cada ensayo tenga sus propias órdenes y misiones.")
    else:
        segundo = resumenes[orden[1]]
        e2 = segundo.get("exito_pct")
        if exito is not None and exito < 50:
            general.append("Ninguno de los planes es satisfactorio: conviene ajustarlos o diseñar otra forma de acción.")
            general.append(f"El de mejor resultado es «{nombres[mejor]}».")
        elif exito is not None and exito == e2:
            general.append(f"Plan recomendado: «{nombres[mejor]}»: el mismo éxito ({exito} %) que «{nombres[orden[1]]}», "
                           "con menos pérdidas propias o más puntos.")
        elif exito is not None:
            general.append(f"Plan recomendado: «{nombres[mejor]}» (éxito {exito} % contra {e2} % del siguiente, "
                           f"«{nombres[orden[1]]}»).")
        else:
            general.append(f"Plan recomendado: «{nombres[mejor]}» (menos pérdidas propias y más puntos).")
        if exito is not None and e2 is not None and 0 < exito - e2 < 20 and min(r["corridas"], segundo["corridas"]) < 10:
            general.append("La diferencia con el siguiente es pequeña: corra más simulaciones antes de decidir.")
    general.append("Son estimaciones del simulador: valen lo que valen los datos cargados (unidades, armas y "
                   "doctrina del enemigo). Úselas como apoyo a la decisión, no como predicción.")
    return {"mejor": mejor, "orden": orden, "general": general, "por_plan": por_plan}


# ------------------------------------------------------------------------------------------------ corrida
def _escribir(salida: Path, datos: dict) -> None:
    tmp = salida.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, salida)


def nivel_de_corrida(enemigo: str, k: int) -> str:
    return NIVELES[k % len(NIVELES)] if enemigo == "variado" else enemigo


def correr(entrada: dict, salida: Path) -> None:
    import secrets

    from app import db as db_mod
    from app.db import SessionLocal, init_db

    base = entrada.get("base") or ""
    if not base or not db_mod.es_sqlite() or Path(db_mod.DATABASE_URL.split("///", 1)[-1]).resolve() != Path(base).resolve():
        # la prueba vacia su base en cada corrida: nunca debe correr sobre la base real
        raise RuntimeError("La prueba de planes debe correr sobre su propia base temporal.")
    from app.engine import tiempo_real
    from app.models.escenario import Escenario
    from app.terreno import get_terreno

    bando = entrada["bando"]
    enemigo = _enemigo(bando)
    horas = max(0.25, min(HORAS_MAX, float(entrada.get("horas", 2))))
    n = max(1, min(REPETICIONES_MAX, int(entrada.get("repeticiones", 5))))
    modo_enemigo = entrada.get("enemigo", "normal")
    estado = {"estado": "corriendo", "hecho": 0, "total": n, "corridas": [], "nombre": entrada.get("nombre", "")}
    _escribir(salida, estado)
    init_db()
    inst = entrada["instantanea"]
    terreno = get_terreno()
    for k in range(n):
        with SessionLocal() as db:  # una sesion por corrida: nada de la anterior queda en su mapa de objetos
            t0 = time.time()
            nivel = nivel_de_corrida(modo_enemigo, k)
            cambios = {"estado": "activo", "ensayo_de": None, "pausa_auto_json": None, "azar": True,
                       "semilla": secrets.randbelow(2**31), "ia_nivel": nivel,
                       f"ia_{enemigo}": True, f"conduce_{enemigo}": "ia",
                       f"ia_{bando}": False, f"conduce_{bando}": "alumnos"}
            nuevo_id = 1000 + k
            reponer(db, inst, nuevo_id, cambios)
            tiempo_real.MUNDOS.clear()
            esc = db.get(Escenario, nuevo_id)
            inicio = foto_inicial(db, esc, bando)
            fin = inicio["segundos"] + horas * 3600.0
            vueltas = 0
            while (esc.sim_segundos or 0.0) < fin - 1.0 and esc.estado != "finalizado" and vueltas < 2000:
                tiempo_real.paso(db, esc, min(PASO_S, fin - (esc.sim_segundos or 0.0)), terreno)
                if esc.estado == "pausado":  # una pausa automatica no detiene la prueba
                    esc.estado = "activo"
                db.commit()
                vueltas += 1
            estado["corridas"].append({"medicion": medir(db, esc, bando, inicio), "enemigo": nivel,
                                       "segundos": round(time.time() - t0)})
            estado["hecho"] = k + 1
            _escribir(salida, estado)
    estado["estado"] = "listo"
    _escribir(salida, estado)


def main(argv: list[str]) -> int:
    entrada_ruta, salida = Path(argv[1]), Path(argv[2])
    try:
        correr(json.loads(entrada_ruta.read_text(encoding="utf-8")), salida)
    except Exception as exc:  # noqa: BLE001 - el error se informa en la salida para la pagina
        previo = json.loads(salida.read_text(encoding="utf-8")) if salida.exists() else {}
        _escribir(salida, {**previo, "estado": "error", "error": str(exc) or exc.__class__.__name__})
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
