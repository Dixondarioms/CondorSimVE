"""Ciberdefensa (engine/ciber.py, app/routers/ciber.py): ataques a la red de radares y a las comunicaciones,
postura reforzada, restauracion y efecto sobre los sensores, el enlace de datos y la API."""

import random

import pytest

from app.engine import ciber, enlace, sistemas
from tests.test_api import _preparar
from tests.test_orders import _escenario, _unidad


@pytest.fixture(autouse=True)
def registro_limpio():
    ciber._ACTIVOS.clear()
    yield
    ciber._ACTIVOS.clear()


class _Azar(random.Random):
    def __init__(self, valor):
        super().__init__(0)
        self.valor = valor

    def random(self):
        return self.valor


def _con_celulas(db):
    esc = _escenario(db)
    ge = _unidad(db, esc, nombre="GE azul", clase="guerra_electronica")
    cc = _unidad(db, esc, nombre="CC rojo", bando="rojo", clase="centro_comunicaciones", velocidad_kmh=0)
    radar = _unidad(db, esc, nombre="Radar rojo", bando="rojo", clase="radar", velocidad_kmh=0)
    tropa = _unidad(db, esc, nombre="Tropa roja", bando="rojo", clase="infanteria")
    return esc, [ge, cc, radar, tropa], radar, tropa


def test_un_ataque_exitoso_a_los_radares_les_baja_la_deteccion_mientras_dura(db_session):
    esc, unidades, radar, tropa = _con_celulas(db_session)
    assert ciber.error_de_ataque(esc, unidades, "azul", "radares") is None
    exito, textos = ciber.atacar(esc, "azul", "radares", _Azar(0.1))
    assert exito and any(b == "rojo" and "afectada" in t for b, t in textos)
    assert sistemas.factor(radar, "sensores") == pytest.approx(0.4)
    assert sistemas.factor(tropa, "sensores") == 1.0  # solo radares y defensa aerea
    esc.sim_segundos = 46 * 60.0
    ciber.fijar(esc)
    assert sistemas.factor(radar, "sensores") == 1.0  # se vencio


def test_sin_comunicaciones_las_unidades_salen_del_enlace(db_session):
    esc, unidades, radar, tropa = _con_celulas(db_session)
    assert enlace._puede(tropa, None)
    ciber.atacar(esc, "azul", "comunicaciones", _Azar(0.1))
    assert sistemas.factor(tropa, "comunicaciones") == 0.0 and not enlace._puede(tropa, None)


def test_la_postura_reforzada_baja_el_exito_enemigo_y_no_deja_atacar(db_session):
    esc, unidades, *_ = _con_celulas(db_session)
    ciber.poner_postura(esc, "rojo", "reforzada")
    exito, textos = ciber.atacar(esc, "azul", "radares", _Azar(0.45))  # con postura normal habria salido
    assert not exito and any(b == "rojo" and "rechazó" in t for b, t in textos)
    assert "ocupada defendiendo" in ciber.error_de_ataque(esc, unidades, "rojo", "comunicaciones")


def test_entre_ataques_hay_que_esperar_y_hace_falta_una_celula(db_session):
    esc, unidades, *_ = _con_celulas(db_session)
    ciber.atacar(esc, "azul", "radares", _Azar(0.9))
    assert "faltan 30 min" in ciber.error_de_ataque(esc, unidades, "azul", "comunicaciones")
    esc.sim_segundos = 31 * 60.0
    assert ciber.error_de_ataque(esc, unidades, "azul", "comunicaciones") is None
    assert "no tiene célula" in ciber.error_de_ataque(esc, unidades[2:], "azul", "radares")
    assert ciber.error_de_ataque(esc, unidades, "azul", "otro")


def test_restaurar_acorta_a_la_mitad_y_tiene_espera(db_session):
    esc, unidades, radar, _ = _con_celulas(db_session)
    ciber.atacar(esc, "azul", "radares", _Azar(0.1))
    efecto = ciber.activos(esc)[0]
    assert ciber.error_de_restaurar(esc, "azul", efecto["id"])  # no es del bando azul
    assert ciber.error_de_restaurar(esc, "rojo", efecto["id"]) is None
    texto = ciber.restaurar(esc, "rojo", efecto["id"])
    assert ciber.activos(esc)[0]["hasta"] == pytest.approx(45 * 60.0 / 2) and "vuelve en 22 min" in texto
    assert "faltan 30 min" in ciber.error_de_restaurar(esc, "rojo", efecto["id"])


def test_cada_bando_ve_lo_suyo_y_el_director_los_dos(db_session):
    esc, unidades, *_ = _con_celulas(db_session)
    ciber.atacar(esc, "azul", "radares", _Azar(0.1))
    azul = ciber.publico(esc, unidades, "azul")
    assert list(azul) == ["azul"] and azul["azul"]["lanzados"][0]["exito"] and azul["azul"]["celula"]
    rojo = ciber.publico(esc, unidades, "rojo")["rojo"]
    assert rojo["sufridos"][0]["nombre"] == "Red de radares" and rojo["sufridos"][0]["resta_min"] == 45
    assert set(ciber.publico(esc, unidades, "instructor")) == {"azul", "rojo"}


def test_por_la_api_la_c_e_ataca_y_el_estado_lo_muestra(api):
    prof, base, *_ = _preparar(api)
    alfa = api("alfa")
    r = alfa.post(f"{base}/ciber/ataque", json={"tipo": "radares"})
    assert r.status_code == 400 and "célula" in r.json()["detail"]
    assert prof.post(f"{base}/unidades", json=dict(nombre="GE", bando="azul", tipo="terrestre", clase="guerra_electronica",
                                                   lat=0.0, lon=0.0)).status_code == 200
    r = alfa.post(f"{base}/ciber/ataque", json={"tipo": "radares"})
    assert r.status_code == 200, r.text
    assert "Ciberataque" in r.json()["texto"]
    assert alfa.post(f"{base}/ciber/ataque", json={"tipo": "radares"}).status_code == 400  # espera
    assert alfa.post(f"{base}/ciber/postura", json={"postura": "reforzada"}).status_code == 200
    estado = alfa.get(base).json()
    assert estado["ciber"]["azul"]["postura"] == "reforzada" and "rojo" not in estado["ciber"]
    assert prof.post(f"{base}/ciber/ataque", json={"tipo": "radares"}).status_code == 403  # el director no conduce
