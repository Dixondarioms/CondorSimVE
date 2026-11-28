"""Ciberdefensa (engine/ciber.py): la C-E de un bando lanza ciberataques, cambia la postura y restaura sistemas.
Puede hacerlo un alumno con la funcion de guerra electronica de su bando o el instructor que lo conduce."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import auth, reloj
from app.db import get_db
from app.engine import ciber
from app.models.escenario import Escenario
from app.models.evento import Evento
from app.models.unidad import Unidad

router = APIRouter(prefix="/api/escenarios", tags=["ciber"])


class AtaqueIn(BaseModel):
    tipo: str


class PosturaIn(BaseModel):
    postura: str


class RestaurarIn(BaseModel):
    efecto_id: int


def _quien(escenario_id: int, db: Session, conductor) -> tuple[Escenario, str]:
    esc = db.get(Escenario, escenario_id)
    if esc is None:
        raise HTTPException(status_code=404, detail="Escenario no encontrado")
    if esc.estado == "finalizado":
        raise HTTPException(status_code=400, detail="El ejercicio terminó")
    auth.exigir_funcion(conductor, "guerra_electronica")
    return esc, conductor.rol


def _evento(db, esc, bando, texto) -> None:
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, sim_segundos=esc.sim_segundos, tipo="ciber",
                  bando_destino=bando, descripcion=texto))


@router.post("/{escenario_id}/ciber/ataque")
def atacar(escenario_id: int, payload: AtaqueIn, db: Session = Depends(get_db), conductor=Depends(auth.conductor)):
    esc, bando = _quien(escenario_id, db, conductor)
    unidades = db.query(Unidad).filter(Unidad.escenario_id == esc.id).all()
    motivo = ciber.error_de_ataque(esc, unidades, bando, payload.tipo)
    if motivo:
        raise HTTPException(status_code=400, detail=motivo)
    exito, textos = ciber.atacar(esc, bando, payload.tipo)
    for b, t in textos:
        _evento(db, esc, b, t)
    db.commit()
    reloj.marcar_cambios(esc.id)
    return {"exito": exito, "texto": next(t for b, t in textos if b == bando)}


@router.post("/{escenario_id}/ciber/postura")
def postura(escenario_id: int, payload: PosturaIn, db: Session = Depends(get_db), conductor=Depends(auth.conductor)):
    esc, bando = _quien(escenario_id, db, conductor)
    if payload.postura not in ciber.POSTURAS:
        raise HTTPException(status_code=400, detail="Postura normal o reforzada")
    texto = ciber.poner_postura(esc, bando, payload.postura)
    _evento(db, esc, bando, texto)
    db.commit()
    reloj.marcar_cambios(esc.id)
    return {"texto": texto}


@router.post("/{escenario_id}/ciber/restaurar")
def restaurar(escenario_id: int, payload: RestaurarIn, db: Session = Depends(get_db), conductor=Depends(auth.conductor)):
    esc, bando = _quien(escenario_id, db, conductor)
    motivo = ciber.error_de_restaurar(esc, bando, payload.efecto_id)
    if motivo:
        raise HTTPException(status_code=400, detail=motivo)
    texto = ciber.restaurar(esc, bando, payload.efecto_id)
    _evento(db, esc, bando, texto)
    db.commit()
    reloj.marcar_cambios(esc.id)
    return {"texto": texto}
