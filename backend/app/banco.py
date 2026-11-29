"""Banco de pruebas de realismo (para el director): corre un escenario varias veces, aparte, y resume las perdidas.

Antes de usar un escenario con alumnos sirve para ver si sus resultados son creibles: cuantas aeronaves, unidades de
tierra y buques pierde cada bando por hora, por que causa (combate aire-aire o antiaerea), cuantos objetivos cumple y
cuanto varian los resultados de una corrida a otra (con el azar encendido cada corrida usa otra semilla).

Corre en un proceso propio (``python -m app.banco ENTRADA SALIDA``) con una base de datos temporal (SIMULADOR_DB):
no toca los ejercicios reales ni frena el servidor. La IA conduce los dos bandos.
  ENTRADA (JSON): {"plantilla": id | "plantilla_datos": {...}, "horas", "repeticiones", "nivel", "azar"}
  SALIDA (JSON, se reescribe con el avance): {"estado": "corriendo" | "listo" | "error", "hecho", "total",
                                              "corridas": [...], "resumen": {...}, "lectura": {...}, "error"}
Las cuentas (`medir`, `resumir`, `leer`) son puras salvo `medir`, que lee la base; se prueban en tests/test_banco.py.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

NO_AERONAVE = ("misil_crucero", "misil_balistico", "municion_merodeadora", "torpedo")
HORAS_MAX = 8.0
POCAS = 10  # con menos aeronaves (o unidades) una sola perdida pesa mucho en el porcentaje: la lectura lo advierte
REPETICIONES_MAX = 5
# Referencias para la lectura (perdida por hora de combate intenso). Son orientativas: en la historia, una fuerza
# aerea pierde pocas aeronaves por salida (1 a 5 %); por encima de estos valores conviene revisar el escenario.
REFERENCIA = {
    "aeronaves": (10.0, 20.0),  # % de las aeronaves por hora: hasta el primero, creible; despues, alto; muy alto
    "tierra": (5.0, 10.0),      # % de la fuerza de las unidades de tierra por hora
    "naval": (5.0, 10.0),       # % de la fuerza de los buques por hora
}


# ------------------------------------------------------------------------------------------------ medicion
def medir(db, esc) -> dict:
    """Lo que paso en una corrida: por bando, aeronaves (total, perdidas, por causa, grupos destruidos), tierra y mar
    (fuerza perdida en %, unidades destruidas), objetivos y puntos."""
    from app.engine import objetivos as objetivos_mod
    from app.models.aar import Combate
    from app.models.objetivo import Objetivo
    from app.models.unidad import Unidad

    us = {u.id: u for u in db.query(Unidad).filter(Unidad.escenario_id == esc.id)}
    combates = db.query(Combate).filter(Combate.escenario_id == esc.id).all()
    marcador = objetivos_mod.marcador(db, esc)
    salida = {}
    for b in ("azul", "rojo"):
        aire = [u for u in us.values() if u.bando == b and u.tipo == "aerea" and u.clase not in NO_AERONAVE]
        total_av = sum(u.aeronaves or 1 for u in aire)
        perdidas_av = sum((u.aeronaves or 1) * (100.0 - u.fuerza) / 100.0 for u in aire)
        causas = {"aire_aire": 0.0, "antiaerea": 0.0}
        for c in combates:
            d, a = us.get(c.defensor_id), us.get(c.atacante_id)
            if d is None or d.bando != b or d.tipo != "aerea" or d.clase in NO_AERONAVE:
                continue
            clave = "aire_aire" if a is not None and a.tipo == "aerea" else "antiaerea"
            causas[clave] += (d.aeronaves or 1) * c.perdida_defensor / 100.0

        def superficie(tipo: str) -> dict:
            xs = [u for u in us.values() if u.bando == b and u.tipo == tipo]
            return {"unidades": len(xs), "destruidas": sum(1 for u in xs if u.estado == "destruida"),
                    "fuerza_perdida_pct": round(sum(100.0 - u.fuerza for u in xs) / len(xs), 1) if xs else 0.0}

        objs = db.query(Objetivo).filter(Objetivo.escenario_id == esc.id, Objetivo.bando == b).all()
        salida[b] = {
            "aeronaves": total_av, "aeronaves_perdidas": round(perdidas_av, 1),
            "aeronaves_perdidas_pct": round(100.0 * perdidas_av / total_av, 1) if total_av else 0.0,
            "por_aire_aire": round(causas["aire_aire"], 1), "por_antiaerea": round(causas["antiaerea"], 1),
            "grupos_destruidos": sum(1 for u in aire if u.estado == "destruida"),
            "tierra": superficie("terrestre"), "naval": superficie("naval"),
            "objetivos_cumplidos": sum(1 for o in objs if o.estado == "cumplido"), "objetivos": len(objs),
            "puntos": (marcador.get(b) or {}).get("total", 0),
        }
    return salida


def _hojas(d: dict, prefijo: str = "") -> dict:
    """{"azul.tierra.destruidas": valor, ...}: los numeros de una medicion, aplanados."""
    salida = {}
    for k, v in d.items():
        clave = f"{prefijo}{k}"
        if isinstance(v, dict):
            salida.update(_hojas(v, clave + "."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            salida[clave] = float(v)
    return salida


def resumir(mediciones: list[dict]) -> dict:
    """Media, minimo y maximo de cada cifra entre las corridas: {"azul.aeronaves_perdidas_pct": {"media", "min", "max"}}."""
    hojas = [_hojas(m) for m in mediciones]
    if not hojas:
        return {}
    return {k: {"media": round(sum(h[k] for h in hojas) / len(hojas), 1), "min": round(min(h[k] for h in hojas), 1),
                "max": round(max(h[k] for h in hojas), 1)} for k in hojas[0] if all(k in h for h in hojas)}


def _nivel(valor_por_hora: float, referencia: tuple[float, float]) -> str:
    return "creible" if valor_por_hora <= referencia[0] else "alto" if valor_por_hora <= referencia[1] else "muy alto"


def leer(resumen: dict, horas: float) -> dict:
    """Lectura en palabras de cada bando: perdida por hora de aeronaves, tierra y mar comparada con REFERENCIA."""
    lectura = {}
    h = max(horas, 1e-9)
    for b in ("azul", "rojo"):
        partes = {}
        aeronaves = resumen.get(f"{b}.aeronaves", {}).get("media", 0.0)
        if aeronaves:
            ph = resumen[f"{b}.aeronaves_perdidas_pct"]["media"] / h
            partes["aeronaves"] = {"por_hora": round(ph, 1), "nivel": _nivel(ph, REFERENCIA["aeronaves"]),
                                   "pocas": aeronaves < POCAS}
        for tipo in ("tierra", "naval"):
            if resumen.get(f"{b}.{tipo}.unidades", {}).get("media", 0.0):
                ph = resumen[f"{b}.{tipo}.fuerza_perdida_pct"]["media"] / h
                partes[tipo] = {"por_hora": round(ph, 1), "nivel": _nivel(ph, REFERENCIA[tipo]),
                                "pocas": resumen[f"{b}.{tipo}.unidades"]["media"] < POCAS}
        lectura[b] = partes
    return lectura


# ------------------------------------------------------------------------------------------------ corrida
def _escribir(salida: Path, datos: dict) -> None:
    tmp = salida.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, salida)


def correr(entrada: dict, salida: Path) -> None:
    import dataclasses
    import secrets

    from app.db import SessionLocal, init_db
    from app.engine import plantillas, tiempo_real
    from app.terreno import get_terreno

    horas = max(0.25, min(HORAS_MAX, float(entrada.get("horas", 2))))
    n = max(1, min(REPETICIONES_MAX, int(entrada.get("repeticiones", 3))))
    estado = {"estado": "corriendo", "hecho": 0, "total": n, "corridas": [], "resumen": {}, "lectura": {},
              "parametros": {"horas": horas, "repeticiones": n, "nivel": entrada.get("nivel", "normal"),
                             "azar": bool(entrada.get("azar", True)), "nombre": entrada.get("nombre", "")}}
    _escribir(salida, estado)
    init_db()
    base = (plantillas.desde_dict(entrada["plantilla_datos"]) if entrada.get("plantilla_datos")
            else plantillas.obtener(entrada.get("plantilla", "")))
    if base is None:
        raise ValueError("No se encontró el escenario a probar.")
    campos = {f.name for f in dataclasses.fields(base)}
    extra = {k: "ia" for k in ("conduce_azul", "conduce_rojo") if k in campos}
    prueba = dataclasses.replace(base, id="banco_de_pruebas", ia_azul=True, ia_rojo=True, **extra)
    plantillas.PLANTILLAS[prueba.id] = prueba
    terreno = get_terreno()
    pasos = max(1, round(horas * 3600.0 / 300.0))
    with SessionLocal() as db:
        for k in range(n):
            t0 = time.time()
            esc = plantillas.crear_desde_plantilla(db, prueba.id)
            esc.ia_nivel = estado["parametros"]["nivel"]
            esc.azar = estado["parametros"]["azar"]
            esc.semilla = secrets.randbelow(2**31)
            esc.estado = "activo"
            db.commit()
            for _ in range(pasos):
                tiempo_real.paso(db, esc, 300.0, terreno)
                db.commit()
            estado["corridas"].append({"medicion": medir(db, esc), "segundos": round(time.time() - t0)})
            estado["hecho"] = k + 1
            estado["resumen"] = resumir([c["medicion"] for c in estado["corridas"]])
            estado["lectura"] = leer(estado["resumen"], horas)
            _escribir(salida, estado)
    estado["estado"] = "listo"
    _escribir(salida, estado)


def main(argv: list[str]) -> int:
    entrada_ruta, salida = Path(argv[1]), Path(argv[2])
    try:
        correr(json.loads(entrada_ruta.read_text(encoding="utf-8")), salida)
    except Exception as exc:  # noqa: BLE001 - el error se informa en la salida para la pagina del banco
        previo = json.loads(salida.read_text(encoding="utf-8")) if salida.exists() else {}
        _escribir(salida, {**previo, "estado": "error", "error": str(exc) or exc.__class__.__name__})
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
