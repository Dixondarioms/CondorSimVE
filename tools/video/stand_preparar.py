"""Video del stand (tools/video/video_stand.py), paso 1: base de datos propia del video, aparte de la del aula.

Crea dist/video/stand/stand.db con:
  - una cuenta de director solo para el video, con una contrasena al azar que se guarda en
    dist/video/stand/cuentas.json (dist/ no va al repositorio);
  - el ejercicio "País Azul contra País Rojo" sobre el MAPA FICTICIO (plantilla teatro_ficticio), con modelos reales
    (y su foto) para aviones, helicopteros, tanques, artilleria, radares y defensa aerea, y una flota por bando en el
    mar del norte del teatro (fragatas, destructor, corbeta, patrulleros y submarinos);
  - los dos bandos conducidos por el adversario automatico (modo demostracion), para que el ejercicio avance solo.

    backend\\venv\\Scripts\\python tools/video/stand_preparar.py          # rehace la base desde cero
"""

import dataclasses
import json
import os
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "dist" / "video" / "stand"
BASE_DATOS = CARPETA / "stand.db"
CUENTAS = CARPETA / "cuentas.json"
os.environ["SIMULADOR_DB"] = str(BASE_DATOS)
os.environ.setdefault("SIMULADOR_RESPALDO_HORAS", "0")
os.chdir(RAIZ / "backend")
sys.path.insert(0, str(RAIZ / "backend"))

from app import auth  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.engine import plantillas  # noqa: E402
from app.models.usuario import Usuario  # noqa: E402

PLANTILLA = "teatro_ficticio"
NOMBRE = "Ejercicio de demostración: País Azul contra País Rojo"
DIRECTOR = "director.video"

# modelo real (con foto) para las unidades de la plantilla: (bando, clase) -> modelo
MODELOS = {
    ("azul", "antiaerea"): "s300vm", ("rojo", "antiaerea"): "pantsir_s1",
    ("azul", "radar"): "jy27a", ("rojo", "radar"): "nebo_m",
    ("azul", "blindado"): "t72b1", ("rojo", "blindado"): "leopard2a6",
    ("azul", "artilleria"): "msta_s", ("rojo", "artilleria"): "m109a7",
    ("azul", "infanteria"): "bmp3", ("rojo", "infanteria"): "m2a3",
    ("azul", "reconocimiento"): "tiuna", ("rojo", "reconocimiento"): "lav25",
}

BASE_AZUL = "Base Aérea de Capital Azul"
BASE_ROJA = "Base Aérea de Capital Roja"
EXTRA = [
    # flota azul, en el mar al norte de País Azul
    dict(nombre="Fragata «Centinela»", bando="azul", clase="fragata", modelo="lupo", lat=11.95, lon=-25.85),
    dict(nombre="Patrullero «Vigía»", bando="azul", clase="patrullero", modelo="guaiqueri", lat=11.85, lon=-25.55),
    dict(nombre="Submarino «Sombra»", bando="azul", clase="submarino", modelo="u209", lat=11.75, lon=-26.3),
    # flota roja, en el mar al norte de País Rojo
    dict(nombre="Destructor «Tormenta»", bando="rojo", clase="destructor", modelo="sovremenny", lat=11.35, lon=-22.3),
    dict(nombre="Fragata «Relámpago»", bando="rojo", clase="fragata", modelo="grigorovich", lat=11.15, lon=-22.65),
    dict(nombre="Corbeta «Rayo»", bando="rojo", clase="patrullero", modelo="molniya", lat=11.05, lon=-22.95),
    dict(nombre="Submarino «Abismo»", bando="rojo", clase="submarino", modelo="kilo636", lat=11.5, lon=-23.2),
    # mas defensa aerea, radares y fuegos
    dict(nombre="Batería Buk-M3 roja", bando="rojo", clase="antiaerea", modelo="buk_m3", lat=9.2, lon=-23.05),
    dict(nombre="Radar táctico azul", bando="azul", clase="radar", modelo="giraffe_amb", lat=9.6, lon=-24.6),
    dict(nombre="Lanzacohetes BM-30 azul", bando="azul", clase="artilleria", modelo="bm30", lat=9.25, lon=-24.45),
    dict(nombre="Batería costera Bal-E roja", bando="rojo", clase="lanzador_misiles", modelo="bal_e", lat=10.85, lon=-23.1),
    # aviacion: mas aeronaves en las dos bases
    dict(nombre="Cazas Gripen azules", bando="azul", clase="caza", modelo="gripen", aeronaves=4, en_tierra=True, base=BASE_AZUL),
    dict(nombre="Ataque Super Tucano azul", bando="azul", clase="ataque", modelo="a29", aeronaves=4, en_tierra=True, base=BASE_AZUL),
    dict(nombre="Cazas Typhoon rojos", bando="rojo", clase="caza", modelo="typhoon", aeronaves=4, en_tierra=True, base=BASE_ROJA),
    dict(nombre="Helicópteros Ka-52 rojos", bando="rojo", clase="helicoptero", modelo="ka52", aeronaves=4, en_tierra=True, base=BASE_ROJA),
]


def crear_escenario(db):
    base = plantillas.obtener(PLANTILLA)
    pos = {u.nombre: u for u in base.unidades}
    unidades = [dataclasses.replace(u, modelo=MODELOS.get((u.bando, u.clase), u.modelo)) for u in base.unidades]
    for e in EXTRA:
        donde = pos[e["base"]] if "base" in e else None
        unidades.append(plantillas.UnidadPlantilla(**{**({"lat": donde.lat, "lon": donde.lon} if donde else {}), **e}))
    demo = dataclasses.replace(base, id="video_stand", nombre=NOMBRE, unidades=tuple(unidades),
                               ia_azul=True, ia_rojo=True, conduce_azul="ia", conduce_rojo="ia")
    plantillas.PLANTILLAS[demo.id] = demo  # solo en este proceso
    try:
        esc = plantillas.crear_desde_plantilla(db, demo.id)
    finally:
        plantillas.PLANTILLAS.pop(demo.id, None)
    esc.ia_nivel = "agresiva"
    esc.velocidad = 60
    db.commit()
    return esc


def main() -> None:
    CARPETA.mkdir(parents=True, exist_ok=True)
    for f in CARPETA.glob("stand.db*"):
        f.unlink()
    init_db()
    clave = secrets.token_urlsafe(18)
    with SessionLocal() as db:
        db.add(Usuario(username=DIRECTOR, password_hash=auth.hash_password(clave), rol="instructor",
                       debe_cambiar_clave=False))
        db.commit()
        esc = crear_escenario(db)
        CUENTAS.write_text(json.dumps({"usuario": DIRECTOR, "clave": clave, "escenario": esc.id}), encoding="utf-8")
        print(f"Base del video: {BASE_DATOS}\nEscenario {esc.id}: {esc.nombre}")


if __name__ == "__main__":
    main()
