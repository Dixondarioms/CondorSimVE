"""Banco de pruebas de realismo: cuentas (resumir, leer, medir) y la API que lanza las corridas en un proceso aparte."""

import time

from app import banco
from app.models.aar import Combate
from tests.test_orders import _escenario, _unidad


def test_resumir_da_media_minimo_y_maximo_de_cada_cifra():
    m1 = {"azul": {"aeronaves_perdidas_pct": 10.0, "tierra": {"destruidas": 1}}, "rojo": {"puntos": 5}}
    m2 = {"azul": {"aeronaves_perdidas_pct": 30.0, "tierra": {"destruidas": 3}}, "rojo": {"puntos": 15}}
    r = banco.resumir([m1, m2])
    assert r["azul.aeronaves_perdidas_pct"] == {"media": 20.0, "min": 10.0, "max": 30.0}
    assert r["azul.tierra.destruidas"]["media"] == 2.0
    assert r["rojo.puntos"]["max"] == 15.0
    assert banco.resumir([]) == {}


def test_leer_compara_la_perdida_por_hora_con_la_referencia():
    resumen = {
        "azul.aeronaves": {"media": 100.0}, "azul.aeronaves_perdidas_pct": {"media": 16.0},  # 8 %/h: creible
        "azul.tierra.unidades": {"media": 10.0}, "azul.tierra.fuerza_perdida_pct": {"media": 30.0},  # 15 %/h: muy alto
        "azul.naval.unidades": {"media": 0.0},
        "rojo.aeronaves": {"media": 50.0}, "rojo.aeronaves_perdidas_pct": {"media": 30.0},  # 15 %/h: alto
    }
    lec = banco.leer(resumen, 2.0)
    assert lec["azul"]["aeronaves"] == {"por_hora": 8.0, "nivel": "creible", "pocas": False}
    assert lec["azul"]["tierra"]["pocas"] is False
    assert lec["azul"]["tierra"]["nivel"] == "muy alto"
    assert "naval" not in lec["azul"]  # sin buques no se lee
    assert lec["rojo"]["aeronaves"]["nivel"] == "alto"


def test_medir_cuenta_aeronaves_perdidas_por_causa_y_la_tierra(db_session):
    esc = _escenario(db_session)
    caza = _unidad(db_session, esc, nombre="Caza", bando="azul", tipo="aerea", clase="caza", aeronaves=4, fuerza=50.0)
    rojo = _unidad(db_session, esc, nombre="Caza rojo", bando="rojo", tipo="aerea", clase="caza", aeronaves=2)
    sam = _unidad(db_session, esc, nombre="SAM", bando="rojo", tipo="terrestre", clase="antiaerea")
    tanque = _unidad(db_session, esc, nombre="Tanques", bando="azul", tipo="terrestre", fuerza=0.0, estado="destruida")
    for atacante, perdida in ((rojo, 25.0), (sam, 25.0)):
        db_session.add(Combate(escenario_id=esc.id, turno=1, atacante_id=atacante.id, defensor_id=caza.id,
                               atacante_nombre=atacante.nombre, defensor_nombre=caza.nombre, atacante_bando="rojo",
                               defensor_bando="azul", ratio=1.0, fuerza_ini_atacante=100, fuerza_ini_defensor=100,
                               perdida_atacante=0, perdida_defensor=perdida, lat=0, lon=0, sim_segundos=60.0))
    db_session.commit()
    m = banco.medir(db_session, esc)["azul"]
    assert m["aeronaves"] == 4 and m["aeronaves_perdidas"] == 2.0 and m["aeronaves_perdidas_pct"] == 50.0
    assert m["por_aire_aire"] == 1.0 and m["por_antiaerea"] == 1.0
    assert m["tierra"] == {"unidades": 1, "destruidas": 1, "fuerza_perdida_pct": 100.0}
    assert m["naval"]["unidades"] == 0
    assert tanque.id  # la unidad de tierra destruida cuenta


def test_la_api_corre_la_prueba_aparte_y_solo_para_el_instructor(api):
    prof = api("prof")
    assert api("alfa").post("/api/banco", json={"plantilla": "demo_llanos"}).status_code == 403
    assert prof.post("/api/banco", json={"plantilla": "no_existe"}).status_code == 400
    r = prof.post("/api/banco", json={"plantilla": "demo_llanos", "horas": 0.25, "repeticiones": 1, "azar": True})
    assert r.status_code == 200, r.text
    assert prof.post("/api/banco", json={"plantilla": "demo_llanos"}).status_code == 409  # una a la vez
    limite = time.time() + 180
    while time.time() < limite:
        e = prof.get("/api/banco").json()
        if e["estado"] != "corriendo":
            break
        time.sleep(1)
    assert e["estado"] == "listo", e
    assert e["hecho"] == 1 and len(e["corridas"]) == 1
    assert "azul.aeronaves_perdidas_pct" in e["resumen"] and set(e["lectura"]) == {"azul", "rojo"}
    assert e["parametros"]["horas"] == 0.25 and e["parametros"]["nombre"]
    # los ejercicios reales no se tocan: la prueba corre en su propia base
    assert all(x["nombre"] != "banco_de_pruebas" for x in prof.get("/api/escenarios").json())
