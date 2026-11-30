"""Prueba de planes (modo planificacion): lanza la prueba de 1 a 3 planes de un bando, cada uno en un proceso aparte con
su propia base temporal, y devuelve el avance, el resumen de cada plan y las recomendaciones (ver app/planes.py).

Los planes son el ejercicio tal como esta o sus ensayos de F/A del bando. Pueden probarlos el director y, para su
bando, quienes crean los ensayos (Comandante, JEM, A-3, A-3 D/A, A-2). Una prueba a la vez en el servidor."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import auth, ensayos
from app import planes as planes_mod
from app.db import get_db
from app.models.escenario import Escenario
from app.models.usuario import Usuario
from app.routers.tiem import _puede_ensayar

router = APIRouter(prefix="/api/planes", tags=["planes"])
BACKEND = Path(__file__).resolve().parents[2]
_ACTUAL: dict = {}  # la prueba en curso o la ultima: {"procesos", "salidas", "nombres", "carpeta", "inicio", ...}


class PlanesIn(BaseModel):
    escenario_id: int
    bando: str = Field(pattern="^(azul|rojo)$")
    planes: list[int] = Field(min_length=1, max_length=planes_mod.PLANES_MAX)  # ids: el ejercicio o sus ensayos
    horas: float = Field(default=2.0, ge=0.25, le=planes_mod.HORAS_MAX)
    repeticiones: int = Field(default=5, ge=1, le=planes_mod.REPETICIONES_MAX)
    enemigo: str = Field(default="normal", pattern="^(prudente|normal|agresiva|variado)$")


def _original(db: Session, esc: Escenario) -> Escenario:
    return db.get(Escenario, esc.ensayo_de) if esc.ensayo_de else esc


def _corriendo() -> bool:
    return any(p.poll() is None for p in _ACTUAL.get("procesos", []))


def _exigir(usuario: Usuario, bando: str) -> None:
    if not _puede_ensayar(usuario, bando):
        raise HTTPException(status_code=403, detail="Prueban los planes el director y, de su bando, el Comandante, "
                                                    "el JEM, la A-3, la A-3 D/A o la A-2.")


@router.get("/opciones")
def opciones(escenario_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(auth.usuario_actual)):
    """Los planes que se pueden probar del ejercicio: el ejercicio tal como esta y los ensayos de F/A de cada bando."""
    esc = _original(db, auth.escenario_accesible(db, escenario_id, usuario))
    bandos = {}
    for b in ("azul", "rojo"):
        if not _puede_ensayar(usuario, b):
            continue
        bandos[b] = [{"id": esc.id, "nombre": "El ejercicio tal como está ahora", "fa": ""}] + [
            {"id": e.id, "nombre": e.nombre, "fa": e.ensayo_fa or ""} for e in ensayos.ensayos_de(db, esc, b)]
    return {"escenario": {"id": esc.id, "nombre": esc.nombre}, "bandos": bandos,
            "limites": {"planes": planes_mod.PLANES_MAX, "repeticiones": planes_mod.REPETICIONES_MAX,
                        "horas": planes_mod.HORAS_MAX}}


@router.post("")
def iniciar(payload: PlanesIn, db: Session = Depends(get_db), usuario: Usuario = Depends(auth.usuario_actual)):
    _exigir(usuario, payload.bando)
    if _corriendo():
        raise HTTPException(status_code=409, detail="Ya hay una prueba de planes en curso: espere a que termine o cancélela.")
    esc = _original(db, auth.escenario_accesible(db, payload.escenario_id, usuario))
    validos = {esc.id: "El ejercicio tal como está"} | {e.id: (e.ensayo_fa or e.nombre)
                                                         for e in ensayos.ensayos_de(db, esc, payload.bando)}
    ids = list(dict.fromkeys(payload.planes))
    if any(i not in validos for i in ids):
        raise HTTPException(status_code=400, detail="Elija el ejercicio o sus ensayos de F/A del bando.")
    if _ACTUAL.get("carpeta"):
        shutil.rmtree(_ACTUAL["carpeta"], ignore_errors=True)
    carpeta = Path(tempfile.mkdtemp(prefix="condor_planes_"))
    procesos, salidas, nombres = [], [], []
    for k, i in enumerate(ids):
        base = carpeta / f"plan{k}.db"
        entrada = {"nombre": validos[i][:120], "bando": payload.bando, "horas": payload.horas,
                   "repeticiones": payload.repeticiones, "enemigo": payload.enemigo, "base": str(base),
                   "instantanea": planes_mod.instantanea(db, db.get(Escenario, i))}
        ruta_entrada, salida = carpeta / f"entrada{k}.json", carpeta / f"salida{k}.json"
        ruta_entrada.write_text(json.dumps(entrada, ensure_ascii=False), encoding="utf-8")
        entorno = {**os.environ, "SIMULADOR_DATABASE_URL": f"sqlite:///{base}", "SIMULADOR_DB": str(base),
                   "SIMULADOR_RESPALDO_HORAS": "0"}
        procesos.append(subprocess.Popen([sys.executable, "-m", "app.planes", str(ruta_entrada), str(salida)],
                                         cwd=str(BACKEND), env=entorno, stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL))
        salidas.append(str(salida))
        nombres.append(validos[i][:120])
    parametros = {"escenario_id": esc.id, "escenario": esc.nombre, "bando": payload.bando, "horas": payload.horas,
                  "repeticiones": payload.repeticiones, "enemigo": payload.enemigo}
    _ACTUAL.clear()
    _ACTUAL.update({"procesos": procesos, "salidas": salidas, "nombres": nombres, "carpeta": str(carpeta),
                    "inicio": time.time(), "parametros": parametros})
    return {"estado": "corriendo", "hecho": 0, "total": payload.repeticiones * len(ids), "parametros": parametros,
            "nombres": nombres}


def armar(salidas: list[dict], nombres: list[str], parametros: dict) -> dict:
    """La respuesta de la pagina con lo que escribieron los procesos: avance, resumen de cada plan y recomendaciones."""
    hecho = sum(s.get("hecho", 0) for s in salidas)
    total = sum(s.get("total", parametros["repeticiones"]) for s in salidas)
    errores = [f"{n}: {s['error']}" for n, s in zip(nombres, salidas) if s.get("estado") == "error"]
    listos = all(s.get("estado") in ("listo", "error") for s in salidas)
    resumenes = [planes_mod.resumir(s.get("corridas", [])) for s in salidas]
    salida = {"estado": "error" if errores and listos and not any(r.get("corridas") for r in resumenes)
              else "listo" if listos else "corriendo",
              "hecho": hecho, "total": total, "parametros": parametros, "nombres": nombres, "errores": errores,
              "planes": [{"nombre": n, **r} for n, r in zip(nombres, resumenes)]}
    if any(r.get("corridas") for r in resumenes):
        salida["recomendacion"] = planes_mod.recomendar(resumenes, nombres)
    return salida


@router.get("")
def estado(usuario: Usuario = Depends(auth.usuario_actual)):
    """El avance o el resultado de la prueba en curso (o de la ultima); {"estado": "ninguna"} si no hubo."""
    if not _ACTUAL.get("salidas"):
        return {"estado": "ninguna"}
    parametros = _ACTUAL["parametros"]
    if not _puede_ensayar(usuario, parametros["bando"]):
        return {"estado": "ninguna"}  # la prueba de otro bando no se muestra
    salidas = []
    for ruta, p in zip(_ACTUAL["salidas"], _ACTUAL["procesos"]):
        ruta = Path(ruta)
        try:
            d = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
        except (OSError, ValueError):
            d = {}
        d = d or {"estado": "corriendo", "hecho": 0, "total": parametros["repeticiones"]}
        if d.get("estado") == "corriendo" and p.poll() is not None:
            d = {**d, "estado": "error", "error": d.get("error") or "La prueba se interrumpió."}
        salidas.append(d)
    datos = armar(salidas, _ACTUAL["nombres"], parametros)
    datos["segundos"] = round(time.time() - _ACTUAL.get("inicio", time.time()))
    return datos


@router.delete("")
def cancelar(usuario: Usuario = Depends(auth.usuario_actual)):
    if not _ACTUAL.get("procesos"):
        return {"estado": "ninguna"}
    _exigir(usuario, _ACTUAL["parametros"]["bando"])
    if _corriendo():
        for p in _ACTUAL["procesos"]:
            if p.poll() is None:
                p.terminate()
        return {"estado": "cancelada"}
    return {"estado": "ninguna"}
