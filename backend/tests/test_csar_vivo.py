"""Busqueda y rescate en combate en tiempo real (engine/rescate.py desde engine/tiempo_real.py): los tripulantes de
las aeronaves derribadas en vuelo se eyectan y un helicoptero propio que pasa cerca los rescata."""

from app.engine import rescate, tiempo_real
from tests.test_orders import _escenario, _unidad
from tests.test_tiempo_real import CAZA, TerrenoFalso, mundo_limpio  # noqa: F401 - fixture automatica

HELO = dict(tipo="aerea", clase="helicoptero", velocidad_kmh=250, alcance_km=10, deteccion_km=20, autonomia_km=500)


def test_las_perdidas_en_vuelo_se_suman_hasta_una_aeronave_y_su_tripulacion_se_eyecta(db_session):
    esc = _escenario(db_session)
    c = _unidad(db_session, esc, nombre="Halcón", modelo="f16", aeronaves=2, lat=0.2, lon=0.3, **CAZA)
    ctx = tiempo_real._Ctx(db_session, esc, TerrenoFalso())
    ctx.perdidas[c.id] = 30.0  # 0,6 aeronaves: todavia nadie se eyecta
    tiempo_real._aplicar_perdidas(ctx)
    assert rescate.lista(esc) == []
    ctx.perdidas[c.id] = 30.0  # suma 1,2: una aeronave entera
    tiempo_real._aplicar_perdidas(ctx)
    (d,) = rescate.lista(esc)
    assert d["bando"] == "azul" and d["estado"] == "aislado" and d["grupo"] == "Halcón" and d["tripulantes"] >= 1


def test_un_helicoptero_propio_cerca_rescata_a_la_tripulacion(db_session):
    esc = _escenario(db_session)
    c = _unidad(db_session, esc, nombre="Halcón", modelo="f16", aeronaves=1, lat=0.2, lon=0.3, **CAZA)
    lejos = _unidad(db_session, esc, nombre="Rescate lejano", aeronaves=2, lat=1.5, lon=0.3, **HELO)
    ctx = tiempo_real._Ctx(db_session, esc, TerrenoFalso())
    ctx.perdidas[c.id] = 100.0
    tiempo_real._aplicar_perdidas(ctx)
    tiempo_real._rescates(ctx)
    assert rescate.lista(esc)[0]["estado"] == "aislado"  # el helicoptero esta a mas de 5 km
    _unidad(db_session, esc, nombre="Rescate", aeronaves=2, lat=0.21, lon=0.3, **HELO)
    ctx = tiempo_real._Ctx(db_session, esc, TerrenoFalso())
    tiempo_real._rescates(ctx)
    d = rescate.lista(esc)[0]
    assert d["estado"] == "rescatado" and d["por"] == "Rescate"
    assert lejos.estado == "activa"


def test_ni_los_drones_ni_las_aeronaves_en_tierra_dejan_tripulacion(db_session):
    esc = _escenario(db_session)
    en_tierra = _unidad(db_session, esc, nombre="En tierra", modelo="f16", aeronaves=2, en_tierra=True, **CAZA)
    ctx = tiempo_real._Ctx(db_session, esc, TerrenoFalso())
    ctx.perdidas[en_tierra.id] = 100.0
    tiempo_real._aplicar_perdidas(ctx)
    assert rescate.lista(esc) == []
