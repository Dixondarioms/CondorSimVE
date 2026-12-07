"""Mantenimiento y disponibilidad de las aeronaves (Cóndor, con la opción «Disponibilidad y fallas» del escenario).

- Cada grupo acumula horas de vuelo; cuando cumple el intervalo de inspección de su clase, al aterrizar entra al taller
  de su base (inspección programada) y no puede despegar hasta terminarla.
- En vuelo, cada aeronave puede fallar (probabilidad por hora de vuelo de su modelo o clase, engine/disponibilidad.py).
  Si fallan todas, el grupo regresa a la base más cercana y al aterrizar va al taller; si no, las que fallan dejan el
  grupo y van al taller de esa base.
- Al despegar desde una base, las aeronaves que no están listas (disponibilidad del modelo, rebajada por la falta de
  técnicos del bando) quedan en el taller de la base en lugar de salir.
- Cada base tiene equipos de mantenimiento (4; un portaaviones, 2; con la base muy dañada, la mitad): cada aeronave
  ocupa un equipo y las demás esperan en cola, por orden de llegada. Al terminar, las aeronaves sueltas vuelven a la
  base como un grupo listo (o se suman a uno del mismo modelo que esté en tierra) y los grupos quedan disponibles.
- Las aeronaves del taller cuentan para el tope de aeronaves del bando y ocupan plazas de la base.

Cifras didácticas, ajustables (no son las de ningún manual de mantenimiento).
"""

from __future__ import annotations

import hashlib
import json
import random

from app.engine import catalogo
from app.engine import disponibilidad as disp_mod

# horas de vuelo entre inspecciones y duracion de la inspeccion, por clase
INTERVALO_H = {"caza": 15.0, "ataque": 20.0, "helicoptero": 10.0, "helicoptero_artillado": 10.0,
               "dron_reconocimiento": 25.0, "dron_ataque": 25.0}
INTERVALO_POR_DEFECTO = 20.0
INSPECCION_H = {"caza": 4.0, "ataque": 3.0, "helicoptero": 5.0, "helicoptero_artillado": 5.0,
                "dron_reconocimiento": 2.0, "dron_ataque": 2.0}
INSPECCION_POR_DEFECTO = 4.0
REPARACION_H = (2.0, 6.0)  # una falla tecnica: entre 2 y 6 horas de trabajo
NO_LISTA_H = (1.0, 4.0)    # una aeronave que no estaba lista para despegar
EQUIPOS_BASE = 4
EQUIPOS_PORTAAVIONES = 2
FUERZA_BASE_DANADA = 50.0  # con menos, la base trabaja con la mitad de sus equipos
EN_COLA = -1.0
MOTIVOS = {"falla": "falla técnica", "inspeccion": "inspección programada", "no_lista": "no estaba lista para despegar"}


def aplica(escenario) -> bool:
    return bool(getattr(escenario, "fallas", False))


def _rng(escenario, *claves) -> random.Random:
    h = hashlib.sha256(":".join(str(c) for c in (getattr(escenario, "semilla", 0), "mant", *claves)).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def _clase_modelo(modelo_id: str | None) -> str:
    m = catalogo.MODELOS.get(modelo_id or "")
    return m.clase if m else ""


def intervalo_h(u) -> float:
    return INTERVALO_H.get(getattr(u, "clase", "") or _clase_modelo(getattr(u, "modelo", None)), INTERVALO_POR_DEFECTO)


def duracion_s(escenario, motivo: str, clase: str, *claves) -> float:
    if motivo == "inspeccion":
        return INSPECCION_H.get(clase, INSPECCION_POR_DEFECTO) * 3600.0
    lo, hi = REPARACION_H if motivo == "falla" else NO_LISTA_H
    return _rng(escenario, motivo, *claves).uniform(lo, hi) * 3600.0


def es_grupo(u) -> bool:
    """Aeronave (o grupo) que lleva horas de vuelo y puede ir al taller: no los misiles."""
    return getattr(u, "tipo", "") == "aerea" and not catalogo.es_misil(u)


# ------------------------------------------------------------------------------------------- taller de una base
def taller(base) -> list[dict]:
    try:
        lista = json.loads(getattr(base, "taller_json", None) or "[]")
    except ValueError:
        return []
    return lista if isinstance(lista, list) else []


def _guardar(base, lista: list[dict]) -> None:
    base.taller_json = json.dumps(lista, ensure_ascii=False) if lista else None


def equipos(base) -> int:
    n = EQUIPOS_PORTAAVIONES if catalogo.es_portaaviones(base) else EQUIPOS_BASE
    return max(1, n // 2) if (base.fuerza or 0) < FUERZA_BASE_DANADA else n


def sueltas_en_taller(base, drones: bool | None = None) -> int:
    """Aeronaves del taller que no son un grupo (fallas en vuelo y no listas al despegar): las de los grupos ya se
    cuentan con su grupo. Con `drones`, solo drones (True) o solo tripuladas (False)."""
    total = 0
    for e in taller(base):
        if e.get("grupo"):
            continue
        if drones is not None:
            m = catalogo.MODELOS.get(e.get("modelo") or "")
            if m is None or catalogo.CLASES[m.clase].dron != drones:
                continue
        total += int(e.get("n") or 0)
    return total


def ingresar(escenario, base, modelo_id: str, n: int, motivo: str, t: float, grupo=None) -> dict:
    """Aeronaves (o un grupo entero) que entran al taller de `base`: quedan en cola hasta que haya equipos."""
    lista = taller(base)
    clase = getattr(grupo, "clase", None) or _clase_modelo(modelo_id)
    m = catalogo.MODELOS.get(modelo_id or "")
    e = {
        "nombre": (grupo.nombre if grupo is not None else (m.corto if m else "Aeronaves")),
        "modelo": modelo_id, "n": int(n), "motivo": motivo, "desde": t, "hasta": None,
        "dur": duracion_s(escenario, motivo, clase, base.id, round(t), getattr(grupo, "id", ""), len(lista)),
        "grupo": getattr(grupo, "id", None),
    }
    lista.append(e)
    _guardar(base, lista)
    if grupo is not None:
        grupo.mant_hasta = EN_COLA
        grupo.mant_motivo = motivo
    return e


def fallas(escenario, u, horas: float, t: float) -> int:
    """Aeronaves del grupo `u` que tienen una falla en las `horas` de vuelo que pasaron."""
    from app.engine import abastecimiento  # importacion tardia: sin repuestos (clase IX) fallan mas

    p = disp_mod.falla_por_hora(u) * max(0.0, horas) * abastecimiento.factor_fallas(u)
    if p <= 0:
        return 0
    rng = _rng(escenario, "falla", round(t), u.id)
    operativas = max(1, round((u.aeronaves or 1) * max(0.0, u.fuerza) / 100.0))
    return sum(1 for _ in range(operativas) if rng.random() < p)


def listas_al_despegar(escenario, base, modelo_id: str, n: int, tecnicos: float, pilotos: float, tripulaciones: int,
                       clave) -> tuple[int, int, str]:
    """De `n` aeronaves pedidas: (las que salen, las que van al taller por no estar listas, motivo de las que faltan)."""
    p = disp_mod.tasa_disponibilidad(modelo_id) * (0.5 + 0.5 * max(0.0, min(1.0, tecnicos)))
    rng = _rng(escenario, "despegue", base.id, clave)
    listas = sum(1 for _ in range(n) if rng.random() < p)
    al_taller = n - listas
    motivo = []
    if al_taller:
        motivo.append(f"{al_taller} no estaba lista y quedó en el taller de la base" if al_taller == 1
                      else f"{al_taller} no estaban listas y quedaron en el taller de la base")
    con_tripulacion = int(n * tripulaciones * max(0.0, pilotos))
    if con_tripulacion < listas:
        motivo.append(f"solo hay tripulaciones para {con_tripulacion}")
        listas = con_tripulacion
    return listas, al_taller, "; ".join(motivo)


def pendientes_en_tierra(escenario, unidades, t: float) -> list[tuple[str, str]]:
    """Grupos ya en tierra que deben ir al taller: los que regresaron por una falla y los que cumplieron sus horas."""
    por_id = {u.id: u for u in unidades}
    textos = []
    for u in unidades:
        if not es_grupo(u) or u.estado != "activa" or not u.en_tierra or u.mant_hasta is not None or not u.base_id:
            continue
        base = por_id.get(u.base_id)
        if base is None:
            continue
        if u.mant_motivo == "falla":
            motivo = "falla"
        elif (u.horas_vuelo or 0.0) >= intervalo_h(u):
            motivo = "inspeccion"
        else:
            continue
        ingresar(escenario, base, u.modelo, max(1, u.aeronaves or 1), motivo, t, grupo=u)
        textos.append((u.bando, f"{u.nombre} entró al taller de {base.nombre} ({MOTIVOS[motivo]}"
                                + (f", {u.horas_vuelo:.0f} h de vuelo" if motivo == "inspeccion" else "") + ")."))
    return textos


def avanzar(escenario, unidades, t: float, crear_grupo) -> tuple[list[tuple[str, str]], list]:
    """Avanza los talleres: termina lo que se cumplió y empieza lo que espera si hay equipos libres.
    Devuelve los textos para cada bando y las unidades nuevas (aeronaves sueltas que vuelven a la base como grupo).
    `crear_grupo(base, modelo, n)` arma un grupo en tierra (engine/tiempo_real.py)."""
    por_id = {u.id: u for u in unidades}
    textos, nuevas = [], []
    for base in [u for u in unidades if getattr(u, "taller_json", None)]:
        lista = taller(base)
        if base.estado != "activa":
            sueltas = sum(int(e.get("n") or 0) for e in lista if not e.get("grupo"))
            if sueltas:
                textos.append((base.bando, f"Se perdieron {sueltas} aeronave(s) que estaban en el taller de {base.nombre}."))
            _guardar(base, [])
            continue
        quedan = []
        for e in lista:
            if e.get("hasta") is not None and t >= e["hasta"]:
                g = por_id.get(e.get("grupo")) if e.get("grupo") else None
                if e.get("grupo"):
                    if g is not None and g.estado == "activa":
                        g.mant_hasta, g.mant_motivo = None, None
                        if e["motivo"] == "inspeccion":
                            g.horas_vuelo = 0.0
                        textos.append((base.bando, f"{g.nombre} terminó su {MOTIVOS[e['motivo']]} en {base.nombre}: "
                                                   "disponible."))
                    continue
                destino = next((x for x in unidades if x.bando == base.bando and x.estado == "activa" and x.en_tierra
                                and x.base_id == base.id and x.modelo == e.get("modelo") and x.mant_hasta is None
                                and not x.orden_id), None)
                if destino is not None:
                    destino.aeronaves = (destino.aeronaves or 1) + int(e["n"])
                    textos.append((base.bando, f"{e['n']} {e['nombre']} reparada(s) en {base.nombre} se sumaron a "
                                               f"{destino.nombre}."))
                else:
                    g = crear_grupo(base, e["modelo"], int(e["n"]))
                    if g is not None:
                        nuevas.append(g)
                        textos.append((base.bando, f"{e['n']} {e['nombre']} reparada(s) en {base.nombre}: listas para "
                                                   "despegar."))
                continue
            quedan.append(e)
        libres = equipos(base) - sum(int(e["n"]) for e in quedan if e.get("hasta") is not None)
        for e in quedan:
            if e.get("hasta") is None and libres >= min(int(e["n"]), equipos(base)):
                e["hasta"] = t + e["dur"]
                libres -= int(e["n"])
                g = por_id.get(e.get("grupo")) if e.get("grupo") else None
                if g is not None:
                    g.mant_hasta = e["hasta"]
        _guardar(base, quedan)
    return textos, nuevas


# ------------------------------------------------------------------------------------------- para la pantalla
def _minutos(hasta, t) -> int | None:
    return None if hasta is None or hasta < 0 else max(0, round((hasta - t) / 60.0))


def publico(u, escenario) -> dict | None:
    """Lo que muestra la ficha: horas de vuelo y estado de un grupo, o el taller de una base (None sin la opcion)."""
    if not aplica(escenario):
        return None
    t = escenario.sim_segundos or 0.0
    if catalogo.opera_aeronaves(u):
        lista = taller(u)
        return {
            "equipos": equipos(u),
            "ocupados": sum(int(e["n"]) for e in lista if e.get("hasta") is not None),
            "taller": [{"nombre": e.get("nombre"), "modelo": e.get("modelo"), "n": int(e.get("n") or 0),
                        "motivo": MOTIVOS.get(e.get("motivo"), e.get("motivo")), "en_cola": e.get("hasta") is None,
                        "listo_en_min": _minutos(e.get("hasta"), t)} for e in lista],
        }
    if not es_grupo(u):
        return None
    return {
        "horas": round(u.horas_vuelo or 0.0, 1), "intervalo": intervalo_h(u),
        "en_taller": u.mant_hasta is not None, "en_cola": u.mant_hasta == EN_COLA,
        "motivo": MOTIVOS.get(u.mant_motivo) if u.mant_motivo else None,
        "listo_en_min": _minutos(u.mant_hasta, t),
    }


def motivo_sin_despegar(u, escenario) -> str | None:
    """Por qué el grupo `u` no puede despegar por mantenimiento (None si puede)."""
    if u.mant_hasta is None:
        return None
    motivo = MOTIVOS.get(u.mant_motivo, "mantenimiento")
    if u.mant_hasta == EN_COLA:
        return f"En el taller ({motivo}): espera un equipo de mantenimiento libre"
    falta = _minutos(u.mant_hasta, escenario.sim_segundos or 0.0) or 0
    return f"En el taller ({motivo}): disponible en {falta // 60} h {falta % 60:02d} min"
