"""Enlace de datos de los drones (engine/enlace_dron.py): alcance por radio segun la altura, enlace satelital,
interferencia y lo que hace el dron al perderlo segun la doctrina «sin_enlace»."""

import json

import pytest

from app.engine import doctrina, enlace_dron, tiempo_real
from app.models.evento import Evento
from app.models.orden import Orden
from tests.test_api import _preparar
from tests.test_orders import _escenario, _unidad
from tests.test_tiempo_real import _correr, _orden, mundo_limpio  # noqa: F401 - fixture automatica

BASE = dict(tipo="base", clase="base_aerea", velocidad_kmh=0, alcance_km=25)
TB2 = dict(tipo="aerea", clase="dron_ataque", modelo="tb2", velocidad_kmh=220, alcance_km=8, deteccion_km=30,
           autonomia_km=5000, en_tierra=False, perfil_vuelo="medio")


def test_alcance_del_enlace_por_radio_segun_la_altura_y_satelital():
    tb2 = type("U", (), dict(tipo="aerea", clase="dron_ataque", modelo="tb2", estado="activa", en_tierra=False,
                             perfil_vuelo="medio", lat=0.0, lon=0.0))()
    assert enlace_dron.tipo_enlace(tb2) == 300.0
    alto = enlace_dron.alcance_km(tb2)
    assert 150 < alto < 300  # a 1 500 m el horizonte de radio corta antes del alcance nominal
    tb2.perfil_vuelo = "rasante"
    assert enlace_dron.alcance_km(tb2) < 60  # a ras del suelo se pierde enseguida
    mq9 = type("U", (), dict(tipo="aerea", clase="dron_ataque", modelo="mq9"))()
    assert enlace_dron.tipo_enlace(mq9) == enlace_dron.SATELITAL and enlace_dron.alcance_km(mq9) is None
    assert enlace_dron.tipo_enlace(type("U", (), dict(modelo="shahed136"))()) == enlace_dron.AUTONOMO


def _vuelo_lejano(db_session, sin_enlace=None, modelo="tb2"):
    """Un dron azul sale de su base hacia un punto a ~330 km (mas alla de su enlace por radio a 1 500 m)."""
    esc = _escenario(db_session)
    if sin_enlace:
        esc.doctrina_json = json.dumps({"azul": {"sin_enlace": sin_enlace}})
    base = _unidad(db_session, esc, nombre="Base", **BASE)
    dron = _unidad(db_session, esc, nombre="Dron", lon=0.9, base_id=base.id, **{**TB2, "modelo": modelo})
    db_session.commit()
    o = _orden(db_session, esc, dron, "mover", waypoints=[[0.0, 3.0]])
    for _ in range(12):  # hasta una hora de vuelo, de a 5 minutos
        _correr(db_session, esc, 300)
        if dron.id in tiempo_real.mundo_de(esc.id).drones_sin_enlace or dron.orden_id != o.id:
            break
    return esc, base, dron, o


def test_fuera_de_alcance_vuelve_a_su_base_por_su_cuenta(db_session):
    esc, base, dron, o = _vuelo_lejano(db_session)
    actual = db_session.get(Orden, dron.orden_id)
    assert actual.tipo == "aterrizar" and actual.objetivo_unidad_id == base.id and actual.detalle == "sin enlace"
    assert db_session.get(Orden, o.id).estado == "cancelada"
    textos = [e.descripcion for e in db_session.query(Evento).filter(Evento.bando_destino == "azul")]
    assert any("perdió el enlace de datos (fuera del alcance de su estación de control)" in t for t in textos)
    for _ in range(10):  # al volver entra en alcance y lo recupera
        _correr(db_session, esc, 300)
        if dron.id not in tiempo_real.mundo_de(esc.id).drones_sin_enlace:
            break
    textos = [e.descripcion for e in db_session.query(Evento).filter(Evento.bando_destino == "azul")]
    assert any("recuperó el enlace de datos" in t for t in textos)


def test_con_doctrina_espera_queda_orbitando_y_con_continuar_sigue(db_session):
    esc, base, dron, o = _vuelo_lejano(db_session, sin_enlace="esperar")
    assert dron.mision == "espera" and db_session.get(Orden, o.id).estado == "cancelada"
    tiempo_real.MUNDOS.clear()
    esc, base, dron, o = _vuelo_lejano(db_session, sin_enlace="continuar")
    assert dron.id in tiempo_real.mundo_de(esc.id).drones_sin_enlace
    assert dron.orden_id == o.id and db_session.get(Orden, o.id).estado != "cancelada"  # sigue por su cuenta


def test_el_dron_satelital_no_pierde_el_enlace_por_distancia(db_session):
    esc, base, dron, o = _vuelo_lejano(db_session, modelo="mq9")
    assert dron.id not in tiempo_real.mundo_de(esc.id).drones_sin_enlace and dron.orden_id == o.id


def test_la_api_no_le_da_ordenes_a_un_dron_sin_enlace(api):
    prof, base, a, r1, r2 = _preparar(api)
    bid = prof.post(f"{base}/unidades", json=dict(nombre="BA", bando="azul", clase="base_aerea", lat=0.0, lon=0.0)).json()["id"]
    dron = prof.post(f"{base}/unidades", json=dict(nombre="Lejano", bando="azul", clase="dron_ataque", modelo="tb2",
                                                   lat=0.0, lon=3.0)).json()  # ~330 km de su estacion
    alfa = api("alfa")
    r = alfa.post(f"{base}/ordenes", json={"unidad_id": dron["id"], "tipo": "mover", "waypoints": [[0.0, 2.5]]})
    assert r.status_code == 400 and "no tiene enlace de datos" in r.json()["detail"], (r.status_code, r.text, bid)
    ficha = next(u for u in alfa.get(base).json()["unidades"] if u["id"] == dron["id"])
    assert ficha["enlace_dron"]["tipo"] == "radio" and ficha["enlace_dron"]["perdido"]
    enemiga = next(u for u in api("bravo").get(base).json()["unidades"] if u["id"] == dron["id"]) if any(
        u["id"] == dron["id"] for u in api("bravo").get(base).json()["unidades"]) else None
    assert enemiga is None or enemiga["enlace_dron"] is None  # el enemigo no lo sabe


def test_doctrina_sin_enlace():
    d = dict(doctrina.DEFECTO)
    assert d["sin_enlace"] == "regresar" and "drones" not in doctrina.texto(d)
    d["sin_enlace"] = "continuar"
    assert "drones sin enlace: siguen con su tarea por su cuenta" in doctrina.texto(d)
    assert doctrina.errores({"sin_enlace": "volar"}) and not doctrina.errores({"sin_enlace": "esperar"})


@pytest.mark.parametrize("perfil", ["rasante", "medio", "alto"])
def test_horizonte_de_radio_crece_con_la_altura(perfil):
    from app.engine import relieve

    h = relieve.ALTURA_PERFIL_M[perfil]
    assert enlace_dron.horizonte_radio_km(h) > enlace_dron.horizonte_radio_km(h / 2)
