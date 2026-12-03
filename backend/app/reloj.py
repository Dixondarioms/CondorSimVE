"""Reloj del Cóndor: cada segundo avanza los escenarios en marcha y difunde las posiciones.

Solo corre un escenario "activo" que alguien tiene abierto (una conexion WebSocket, o la repeticion 3D en vivo, que
consulta cada pocos segundos: ws_manager.marcar_presencia): sin nadie mirando, el tiempo no pasa. Cada vuelta avanza `segundos reales x velocidad` simulados (engine/tiempo_real.py), confirma y envia a cada
conexion un mensaje liviano de posiciones; el estado completo se reenvia cuando algo cambio (una deteccion, un combate,
un aterrizaje...) a lo sumo cada ESTADO_MIN_S, y de todos modos cada ESTADO_MAX_S.

El paso del motor corre en un hilo aparte (el servidor sigue atendiendo mientras calcula) y con el candado del motor
(app/candado.py): las ordenes y demas escrituras esperan a que termine, asi nunca se mezclan con un paso a medias.
"""

import asyncio
import logging
import time

from app import candado
from app.db import SessionLocal
from app.engine import tiempo_real
from app.models.escenario import Escenario
from app.ws_manager import manager

log = logging.getLogger("uvicorn.error")

TICK_S = 1.0
ESTADO_MIN_S = 2.0
ESTADO_MAX_S = 15.0
MAX_ATRASO_S = 5.0  # si el servidor se demoro (suspension, depurador), no se simula de golpe mas que esto

_ultimo_estado: dict[int, float] = {}
_pendiente: set[int] = set()
# cuanto tardo el ultimo reenvio del estado completo de cada escenario: el intervalo se adapta para no pasar de
# FRACCION_ESTADO del tiempo armando estados (con cientos de unidades, cada 2 s saturaba el servidor; en la tablet,
# mas lenta, se adapta solo)
_costo_estado: dict[int, float] = {}
FRACCION_ESTADO = 0.25


def intervalo_estado(escenario_id: int) -> float:
    """Cada cuanto se reenvia como minimo el estado completo (segundos reales): ESTADO_MIN_S, o mas si armarlo cuesta."""
    return max(ESTADO_MIN_S, _costo_estado.get(escenario_id, 0.0) / FRACCION_ESTADO)


def marcar_cambios(escenario_id: int) -> None:
    """Pide reenviar el estado completo del escenario en la proxima vuelta."""
    _pendiente.add(escenario_id)


def _avanzar(db, esc, segundos: float):
    """El paso del motor y su confirmacion, en un hilo aparte (no congela el servidor mientras la IA piensa)."""
    informe = tiempo_real.paso(db, esc, segundos)
    db.commit()
    return informe


async def vuelta(db, real_s: float) -> list[int]:
    """Una vuelta del reloj: avanza y difunde cada escenario en marcha con conexiones. Devuelve los avanzados."""
    avanzados = []
    ids = [eid for eid in manager.escenarios_con_conexiones()]
    if not ids:
        return avanzados
    for esc in db.query(Escenario).filter(Escenario.id.in_(ids)).all():
        if esc.estado == "activo" and not esc.archivado:
            async with candado.motor():  # ninguna escritura se cruza con el paso (app/candado.py)
                db.refresh(esc)  # una orden o una pausa pudo llegar mientras se esperaba el turno
                if esc.estado != "activo" or esc.archivado:
                    continue
                informe = await asyncio.to_thread(_avanzar, db, esc, real_s * max(1, esc.velocidad or 1))
            avanzados.append(esc.id)
            if informe.cambios:
                _pendiente.add(esc.id)
            await manager.difundir_alertas(esc.id, informe.alertas)
            await manager.difundir_chats(esc.id, informe.chats)
            if esc.estado != "activo":  # pausa automatica: el estado nuevo sale ya
                _pendiente.add(esc.id)
                _ultimo_estado[esc.id] = 0.0
        await manager.difundir_posiciones(db, esc)
        ahora = time.monotonic()
        ultimo = _ultimo_estado.get(esc.id, 0.0)
        minimo = intervalo_estado(esc.id)
        if (esc.id in _pendiente and ahora - ultimo >= minimo) or (
                esc.estado == "activo" and ahora - ultimo >= max(ESTADO_MAX_S, minimo)):
            _pendiente.discard(esc.id)
            _ultimo_estado[esc.id] = ahora
            await manager.difundir_estado(db, esc)
            _costo_estado[esc.id] = time.monotonic() - ahora
    return avanzados


async def correr(intervalo: float = TICK_S) -> None:
    """Bucle de fondo del reloj."""
    antes = time.monotonic()
    while True:
        await asyncio.sleep(intervalo)
        ahora = time.monotonic()
        real = min(ahora - antes, MAX_ATRASO_S)
        antes = ahora
        try:
            with SessionLocal() as db:
                await vuelta(db, real)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Error en el reloj de tiempo real")
