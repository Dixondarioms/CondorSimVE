"""Asistente del director (engine/asistente.py): sugerencias segun como va el ejercicio, solo para el director."""

from app.engine import asistente, rescate
from app.models.aar import Combate
from tests.test_api import _preparar
from tests.test_orders import _escenario, _unidad


def test_avisa_si_un_bando_de_alumnos_no_da_ordenes_y_si_no_hay_combates(db_session):
    esc = _escenario(db_session)
    _unidad(db_session, esc, nombre="A")
    esc.sim_segundos = 10 * 60.0
    assert asistente.sugerencias(db_session, esc) == []
    esc.sim_segundos = 50 * 60.0
    textos = " ".join(s["texto"] for s in asistente.sugerencias(db_session, esc))
    assert "El bando Azul lleva 50 min sin dar órdenes" in textos and "no hay combates" in textos
    esc.ia_azul = esc.ia_rojo = True  # la IA no necesita que le pregunten
    assert not any(s["id"].startswith("sin_ordenes") for s in asistente.sugerencias(db_session, esc))


def test_avisa_el_desequilibrio_de_perdidas(db_session):
    esc = _escenario(db_session)
    a = _unidad(db_session, esc, nombre="A")
    r = _unidad(db_session, esc, nombre="R", bando="rojo")
    db_session.add(Combate(escenario_id=esc.id, turno=1, atacante_id=r.id, defensor_id=a.id, atacante_nombre="R",
                           defensor_nombre="A", atacante_bando="rojo", defensor_bando="azul", ratio=3.0,
                           fuerza_ini_atacante=100.0, fuerza_ini_defensor=100.0, perdida_atacante=10.0,
                           perdida_defensor=120.0, lat=0.0, lon=0.0, sim_segundos=60.0))
    db_session.commit()
    esc.sim_segundos = 120.0
    s = [x for x in asistente.sugerencias(db_session, esc) if x["id"].startswith("desequilibrio_azul")]
    assert s and "12.0 veces" in s[0]["texto"] and s[0]["accion"] == "pausa"


def test_avisa_tripulaciones_esperando_rescate_y_el_final_cercano(db_session):
    esc = _escenario(db_session)
    c = _unidad(db_session, esc, nombre="Halcón", tipo="aerea", clase="caza", modelo="f16", aeronaves=1)
    rescate.registrar(esc, c, 1, 1)
    esc.turno_final = 3
    esc.turno_actual = 2
    textos = " ".join(s["texto"] for s in asistente.sugerencias(db_session, esc))
    assert "esperando rescate" in textos and "final planificado (hora 3)" in textos
    esc.estado = "finalizado"
    assert asistente.sugerencias(db_session, esc) == []


def test_solo_el_director_recibe_las_sugerencias(api):
    prof, base, *_ = _preparar(api)
    assert isinstance(prof.get(base).json()["asistente"], list)
    assert api("alfa").get(base).json()["asistente"] == []
