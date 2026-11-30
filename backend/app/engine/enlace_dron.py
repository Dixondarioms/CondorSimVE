"""Enlace de datos de los drones (como en los simuladores de mando modernos).

Un dron en vuelo recibe ordenes por su enlace de datos. Lo pierde:
- por interferencia: dentro de una zona de interferencia enemiga (engine/guerra_electronica.py);
- fuera de alcance: los de enlace por radio solo llegan a su alcance nominal (TIPO_ENLACE, km) y, ademas, a lo que da
  el horizonte de radio a su altura de vuelo (una antena de ANTENA_ESTACION_M en la estacion; a ras del suelo el dron
  se pierde a pocas decenas de km); se mide a la estacion de control propia mas cercana (su base, otra base o un
  buque); sin ninguna, no tiene enlace. Los de enlace satelital no tienen ese limite (si la interferencia).
Las municiones de un solo uso que vuelan una ruta programada (Shahed-136...) no dependen de un enlace.

Al perderlo, el dron hace lo que dice la doctrina «sin_enlace» (engine/doctrina.py): «regresar» a su base por su cuenta
(lo habitual), «esperar» orbitando donde esta o «continuar» con su tarea en forma autonoma. Mientras no lo recupere no
recibe ordenes nuevas. Lo decide el motor en cada paso (tiempo_real._enlace_drones); el estado vive en el Mundo.
"""

import math

from app.engine import aeronaves, catalogo, geo, relieve

ANTENA_ESTACION_M = 20.0
ALCANCE_POR_DEFECTO_KM = 150.0  # un dron sin modelo o de un modelo sin dato
SATELITAL, AUTONOMO = "satelital", "autonomo"
# enlace de cada modelo: satelital, autonomo (ruta programada) o el alcance del enlace por radio en km
TIPO_ENLACE = {
    "mq9": SATELITAL, "mq1": SATELITAL, "mq1c": SATELITAL, "rq4": SATELITAL, "rq170": SATELITAL,
    "heron": SATELITAL, "hermes900": SATELITAL, "eitan": SATELITAL, "akinci": SATELITAL, "anka": SATELITAL,
    "tb3": SATELITAL, "wingloong2": SATELITAL, "ch4": SATELITAL,
    "tb2": 300.0, "hermes450": 300.0, "forpost": 250.0, "uav_armado": 200.0, "shahed129": 200.0,
    "merodeadora": 200.0, "rq7": 125.0, "orlan10": 120.0, "uav_reco": 100.0,
    "switchblade600": 40.0, "lancet3": 40.0,
    "shahed136": AUTONOMO, "lucas": AUTONOMO,
}
MOTIVOS = {
    "interferencia": "interferencia enemiga",
    "alcance": "fuera del alcance de su estación de control",
    "sin_estacion": "sin estación de control propia",
}


def es_dron(u) -> bool:
    return u.tipo == "aerea" and bool(catalogo.obtener(u.clase, u.tipo).dron)


def tipo_enlace(u):
    """SATELITAL, AUTONOMO o el alcance nominal del enlace por radio (km)."""
    return TIPO_ENLACE.get(getattr(u, "modelo", None) or "", ALCANCE_POR_DEFECTO_KM)


def horizonte_radio_km(altura_m: float) -> float:
    """Hasta donde llega el enlace por radio entre la antena de la estacion y el dron a esa altura (radio 4/3)."""
    return 4.12 * (math.sqrt(ANTENA_ESTACION_M) + math.sqrt(max(0.0, altura_m)))


def alcance_km(u) -> float | None:
    """Alcance efectivo del enlace por radio a la altura a la que vuela ahora (None: satelital o autonomo)."""
    t = tipo_enlace(u)
    if t in (SATELITAL, AUTONOMO):
        return None
    return min(float(t), horizonte_radio_km(relieve.altura_sobre_terreno(u)))


def estaciones(u, unidades) -> list:
    """Donde puede estar su estacion de control: su base, las bases propias y los buques propios en servicio."""
    return [x for x in unidades if x.bando == u.bando and x.estado == "activa" and x.id != u.id
            and (x.tipo in ("base", "naval") or x.id == u.base_id) and not catalogo.es_misil(x)]


MARGEN_RECUPERO = 0.9  # quien perdio el enlace por alcance lo recupera recien al 90 % del alcance (no parpadea en el borde)


def motivo_perdida(u, unidades, ge=None, margen: float = 1.0) -> str | None:
    """Por que el dron en vuelo no tiene enlace ("interferencia", "alcance", "sin_estacion"), o None si lo tiene (o
    si no es un dron en vuelo, o vuela una ruta programada sin enlace). `margen` < 1 achica el alcance (para recuperar
    el enlace hay que volver bien adentro)."""
    if not es_dron(u) or not aeronaves.en_vuelo(u) or catalogo.es_misil(u):
        return None
    t = tipo_enlace(u)
    if t == AUTONOMO:
        return None
    if ge is not None and ge.interferido(u):
        return "interferencia"
    if t == SATELITAL:
        return None
    ests = estaciones(u, unidades)
    if not ests:
        return "sin_estacion"
    cerca = min(geo.distancia_km(u.lat, u.lon, x.lat, x.lon) for x in ests)
    return "alcance" if cerca > alcance_km(u) * margen else None


def publico(u, motivo: str | None) -> dict | None:
    """Para la ficha del dron propio: tipo de enlace, alcance a su altura y si lo perdio."""
    if not es_dron(u):
        return None
    t = tipo_enlace(u)
    return {"tipo": "satelital" if t == SATELITAL else "autonomo" if t == AUTONOMO else "radio",
            "nominal_km": None if t in (SATELITAL, AUTONOMO) else float(t),
            "alcance_km": round(alcance_km(u)) if t not in (SATELITAL, AUTONOMO) else None,
            "perdido": MOTIVOS.get(motivo) if motivo else None}
