"""Asistente del director (Cóndor): sugerencias según cómo va el ejercicio, solo para el director.

No decide nada: avisa lo que conviene mirar y propone qué hacer (inyectar un evento, pedir órdenes, preparar el
cierre). Reglas sencillas sobre lo que ya registra el simulador:
- un bando conducido por alumnos que lleva un rato sin dar órdenes;
- un rato largo sin combates (el ejercicio se enfrió);
- un desequilibrio grande de pérdidas entre los bandos;
- muchas unidades de un bando con combustible o munición crítica;
- muchas aeronaves de un bando en el taller (con «Disponibilidad, fallas y mantenimiento»);
- tripulaciones aisladas esperando rescate;
- el final planificado del ejercicio cerca.
Cada sugerencia tiene un id estable (para que el director la descarte) y un nivel ("info" | "aviso").
Umbrales didácticos, ajustables.
"""

from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.engine import mantenimiento as mant_mod
from app.engine import rescate as rescate_mod
from app.models.aar import Combate
from app.models.orden import Orden
from app.models.unidad import Unidad

SIN_ORDENES_MIN = 30
SIN_COMBATE_MIN = 45
DESEQUILIBRIO = 3.0  # perdidas de un bando por cada una del otro
PERDIDAS_MINIMAS = 100.0  # puntos de fuerza perdidos antes de juzgar el desequilibrio
CRITICO_PCT = 25.0
CRITICAS_MINIMAS = 4
TALLER_MINIMO = 4
FINAL_FALTA_TURNOS = 1
NOMBRE = {"azul": "Azul", "rojo": "Rojo"}


def _min(segundos: float) -> int:
    return int(round(segundos / 60.0))


def sugerencias(db: Session, esc, unidades: list[Unidad] | None = None) -> list[dict]:
    if esc.estado == "finalizado":
        return []
    t = float(esc.sim_segundos or 0.0)
    unidades = unidades if unidades is not None else db.query(Unidad).filter(Unidad.escenario_id == esc.id).all()
    out: list[dict] = []

    def poner(id_, nivel, texto, accion=""):
        out.append({"id": id_, "nivel": nivel, "texto": texto, "accion": accion})

    hora = int(t // 3600)
    # bandos de alumnos sin ordenes
    for b in ("azul", "rojo"):
        if esc.conduccion(b) != "alumnos" or t < SIN_ORDENES_MIN * 60:
            continue
        ultima = (db.query(func.max(Orden.emitida_seg)).join(Unidad, Unidad.id == Orden.unidad_id)
                  .filter(Orden.escenario_id == esc.id, Unidad.bando == b).scalar())
        quieto = t - (ultima or 0.0)
        if quieto >= SIN_ORDENES_MIN * 60:
            poner(f"sin_ordenes_{b}_{hora}", "aviso",
                  f"El bando {NOMBRE[b]} lleva {_min(quieto)} min sin dar órdenes. Conviene preguntar al Comandante qué "
                  "planea o inyectar un informe de inteligencia que lo obligue a decidir.", "eventos")
    # el ejercicio se enfrio
    ultimo_combate = db.query(func.max(Combate.sim_segundos)).filter(Combate.escenario_id == esc.id).scalar()
    if t >= SIN_COMBATE_MIN * 60 and t - (ultimo_combate or 0.0) >= SIN_COMBATE_MIN * 60:
        poner(f"sin_combate_{hora}", "info",
              f"Hace {_min(t - (ultimo_combate or 0.0))} min que no hay combates. Puede programar un ataque o una incursión "
              "con los eventos automáticos, o adelantar el reloj.", "eventos")
    # desequilibrio de perdidas
    perdidas = {b: 0.0 for b in ("azul", "rojo")}
    for lado, columna in ((Combate.defensor_bando, Combate.perdida_defensor), (Combate.atacante_bando, Combate.perdida_atacante)):
        for c_bando, c_perdida in db.query(lado, func.sum(columna)).filter(Combate.escenario_id == esc.id).group_by(lado):
            if c_bando in perdidas:
                perdidas[c_bando] += float(c_perdida or 0.0)
    total = perdidas["azul"] + perdidas["rojo"]
    if total >= PERDIDAS_MINIMAS:
        for b, o in (("azul", "rojo"), ("rojo", "azul")):
            if perdidas[b] >= DESEQUILIBRIO * max(1.0, perdidas[o]):
                poner(f"desequilibrio_{b}_{hora}", "aviso",
                      f"El bando {NOMBRE[b]} pierde {perdidas[b] / max(1.0, perdidas[o]):.1f} veces más que el {NOMBRE[o]} "
                      f"({perdidas[b]:.0f} contra {perdidas[o]:.0f} puntos). Puede ser buen momento para una pausa de "
                      "análisis o para reforzarlo con unidades.", "pausa")
    # logistica critica
    for b in ("azul", "rojo"):
        criticas = [u for u in unidades if u.bando == b and u.estado == "activa" and u.tipo != "base"
                    and (u.combustible < CRITICO_PCT or u.municion < CRITICO_PCT)]
        if len(criticas) >= CRITICAS_MINIMAS:
            poner(f"logistica_{b}_{hora}", "info",
                  f"{len(criticas)} unidades del bando {NOMBRE[b]} tienen combustible o munición crítica "
                  f"({', '.join(u.nombre for u in criticas[:3])}…). Buen momento para observar a su A-4.")
    # aeronaves en el taller
    if mant_mod.aplica(esc):
        for b in ("azul", "rojo"):
            en_taller = sum(mant_mod.sueltas_en_taller(u) for u in unidades if u.bando == b and getattr(u, "taller_json", None))
            en_taller += sum(max(1, u.aeronaves or 1) for u in unidades if u.bando == b and u.estado == "activa"
                             and getattr(u, "mant_hasta", None) is not None)
            if en_taller >= TALLER_MINIMO:
                poner(f"taller_{b}_{hora}", "info",
                      f"El bando {NOMBRE[b]} tiene {en_taller} aeronaves en el taller: su capacidad aérea baja. Observe si "
                      "la A-4 y la A-3 lo tienen en cuenta.")
    # tripulaciones aisladas
    for b in ("azul", "rojo"):
        aisladas = [d for d in rescate_mod.lista(esc) if d["bando"] == b and d["estado"] == "aislado"]
        if aisladas:
            n = sum(d["tripulantes"] for d in aisladas)
            poner(f"csar_{b}_{len(aisladas)}", "aviso",
                  f"El bando {NOMBRE[b]} tiene {n} tripulante(s) derribado(s) esperando rescate. ¿Planifica un rescate (CSAR)?")
    # final planificado
    if esc.turno_final and esc.turno_actual >= esc.turno_final - FINAL_FALTA_TURNOS:
        poner(f"final_{esc.turno_final}", "aviso",
              f"Se acerca el final planificado (hora {esc.turno_final}). Prepare la finalización y la sesión de análisis "
              "con el informe.", "finalizar")
    return out
