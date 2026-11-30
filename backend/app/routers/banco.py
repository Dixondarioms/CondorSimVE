"""Banco de pruebas de realismo (solo el instructor): lanza en un proceso aparte varias corridas de un escenario con la
IA en los dos bandos y devuelve el avance y el resumen de las perdidas (ver app/banco.py). Una prueba a la vez."""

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

from app import auth, banco as banco_mod
from app.db import get_db
from app.engine import plantillas
from app.models.usuario import Usuario

router = APIRouter(prefix="/api/banco", tags=["banco"])
solo_instructor = auth.requiere_roles("instructor")
BACKEND = Path(__file__).resolve().parents[2]
_ACTUAL: dict = {}  # la prueba en curso o la ultima: {"proceso", "carpeta", "salida", "inicio"}


class BancoIn(BaseModel):
    plantilla: str | None = None  # id de una plantilla (del sistema o del instructor)
    escenario_id: int | None = None  # o un escenario existente, tal como esta ahora
    horas: float = Field(default=2.0, ge=0.25, le=banco_mod.HORAS_MAX)
    repeticiones: int = Field(default=3, ge=1, le=banco_mod.REPETICIONES_MAX)
    nivel: str = Field(default="normal", pattern="^(prudente|normal|agresiva)$")
    azar: bool = True


def _corriendo() -> bool:
    p = _ACTUAL.get("proceso")
    return p is not None and p.poll() is None


@router.post("")
def iniciar(payload: BancoIn, db: Session = Depends(get_db), usuario: Usuario = Depends(solo_instructor)):
    if _corriendo():
        raise HTTPException(status_code=409, detail="Ya hay una prueba en curso: espere a que termine o cancélela.")
    entrada: dict = {"horas": payload.horas, "repeticiones": payload.repeticiones, "nivel": payload.nivel,
                     "azar": payload.azar}
    if payload.escenario_id is not None:
        esc = auth.escenario_accesible(db, payload.escenario_id, usuario)
        try:
            entrada["plantilla_datos"] = plantillas.serializar_escenario(db, esc, f"Prueba de {esc.nombre}"[:80], "", False)
        except plantillas.PlantillaInvalida as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        entrada["nombre"] = esc.nombre
    elif payload.plantilla and plantillas.obtener(payload.plantilla) is not None:
        entrada["plantilla"] = payload.plantilla
        entrada["nombre"] = plantillas.obtener(payload.plantilla).nombre
    else:
        raise HTTPException(status_code=400, detail="Elija una plantilla o un escenario para probar.")
    if _ACTUAL.get("carpeta"):
        shutil.rmtree(_ACTUAL["carpeta"], ignore_errors=True)
    carpeta = Path(tempfile.mkdtemp(prefix="condor_banco_"))
    (carpeta / "entrada.json").write_text(json.dumps(entrada, ensure_ascii=False), encoding="utf-8")
    salida = carpeta / "salida.json"
    # su propia base SQLite aunque el servidor use PostgreSQL (SIMULADOR_DATABASE_URL manda sobre DATABASE_URL)
    entorno = {**os.environ, "SIMULADOR_DB": str(carpeta / "banco.db"),
               "SIMULADOR_DATABASE_URL": f"sqlite:///{carpeta / 'banco.db'}", "SIMULADOR_RESPALDO_HORAS": "0"}
    proceso = subprocess.Popen([sys.executable, "-m", "app.banco", str(carpeta / "entrada.json"), str(salida)],
                               cwd=str(BACKEND), env=entorno, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _ACTUAL.clear()
    parametros = {"horas": payload.horas, "repeticiones": payload.repeticiones, "nivel": payload.nivel,
                  "azar": payload.azar, "nombre": entrada.get("nombre", "")}
    _ACTUAL.update({"proceso": proceso, "carpeta": str(carpeta), "salida": str(salida), "inicio": time.time(),
                    "parametros": parametros})
    return {"estado": "corriendo", "hecho": 0, "total": payload.repeticiones, "parametros": parametros}


@router.get("")
def estado(_: Usuario = Depends(solo_instructor)):
    """El avance o el resultado de la prueba en curso (o de la ultima); {"estado": "ninguna"} si no hubo."""
    if not _ACTUAL.get("salida"):
        return {"estado": "ninguna"}
    ruta = Path(_ACTUAL["salida"])
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {
        "estado": "corriendo", "hecho": 0, "total": _ACTUAL["parametros"]["repeticiones"], "parametros": _ACTUAL["parametros"]}
    if datos.get("estado") == "corriendo" and not _corriendo():
        datos = {**datos, "estado": "error", "error": datos.get("error") or "La prueba se interrumpió."}
    datos["segundos"] = round(time.time() - _ACTUAL.get("inicio", time.time()))
    return datos


@router.delete("")
def cancelar(_: Usuario = Depends(solo_instructor)):
    if _corriendo():
        _ACTUAL["proceso"].terminate()
        return {"estado": "cancelada"}
    return {"estado": "ninguna"}
