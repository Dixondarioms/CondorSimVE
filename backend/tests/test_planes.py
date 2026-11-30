"""Prueba de planes (modo planificacion): copia del estado, medicion de una corrida, resumen, recomendaciones y la API
que corre los planes en procesos aparte (app/planes.py, routers/planes.py)."""

import time
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import planes
from app.db import Base
from app.models.aar import Combate
from app.models.mision import Mision
from app.models.objetivo import Objetivo
from app.models.unidad import Unidad
from tests.test_orders import _escenario, _unidad


def _medicion(exito=True, objetivos=None, amenazas=None, misiones=None, perdidas=0.0, puntos=10, **kw):
    m = {"exito": exito, "objetivos": objetivos or [], "puntos": puntos, "puntos_enemigo": 5,
         "propias": {"aeronaves": 10, "aeronaves_perdidas": perdidas, "unidades": 5, "destruidas": 0, "fuerza_perdida": 0.0},
         "enemigas": {"aeronaves": 8, "aeronaves_perdidas": 2.0, "unidades": 4, "destruidas": 1, "fuerza_perdida": 1.0},
         "destruidas_propias": [], "amenazas": amenazas or [], "misiones": misiones or [], "sin_abastecimiento": [],
         "fuego_amigo": 0, "horas": 2.0, "ordenes_iniciales": 3}
    m.update(kw)
    return m


def test_los_misiles_de_un_lanzador_cuentan_como_una_amenaza():
    assert planes.nombre_amenaza("Tomahawk 2/2 de Destructor rojo") == "Misiles Tomahawk de Destructor rojo"
    assert planes.nombre_amenaza("SAM Buk") == "SAM Buk"


def test_estado_de_un_objetivo_al_cierre_de_la_prueba():
    viva = SimpleNamespace(estado="activa")
    muerta = SimpleNamespace(estado="destruida")
    ob = lambda **kw: SimpleNamespace(**{"estado": "pendiente", "tipo": "destruir", "unidad_id": 1, "progreso": 0, **kw})
    assert planes.estado_al_cierre(ob(estado="cumplido"), {}) == "cumplido"
    assert planes.estado_al_cierre(ob(tipo="proteger"), {1: viva}) == "mantenido"
    assert planes.estado_al_cierre(ob(tipo="proteger"), {1: muerta}) == "fallido"
    assert planes.estado_al_cierre(ob(tipo="ocupar", progreso=1), {}) == "en_curso"
    assert planes.estado_al_cierre(ob(), {}) == "pendiente"
    # el exito cuenta los objetivos concretos; los de efecto dependen de ellos
    assert planes.exito([{"tipo": "destruir", "estado": "cumplido"}, {"tipo": "efecto", "estado": "pendiente"}])
    assert not planes.exito([{"tipo": "destruir", "estado": "pendiente"}])
    assert not planes.exito([])


def test_resumir_y_recomendar_eligen_el_plan_con_mas_exito_y_nombran_la_amenaza():
    obj_ok = [{"id": 1, "nombre": "Puente", "tipo": "destruir", "estado": "cumplido"}]
    obj_mal = [{"id": 1, "nombre": "Puente", "tipo": "destruir", "estado": "pendiente"}]
    sam = [{"nombre": "Batería Buk", "clase": "antiaerea", "tipo": "antiaerea", "aeronaves": 3.0, "unidades": 0.0}]
    mision = [{"id": 7, "nombre": "Ataque", "rol": "AI", "estado": "abortada", "resultado": "Combustible crítico: regresa",
               "aeronaves_perdidas": 1.0}]
    a = [{"medicion": _medicion(True, obj_ok), "enemigo": n} for n in ("prudente", "normal", "agresiva", "normal", "normal")]
    b = [{"medicion": _medicion(False, obj_mal, sam, mision, perdidas=3.0), "enemigo": "normal"} for _ in range(5)]
    ra, rb = planes.resumir(a), planes.resumir(b)
    assert ra["exito_pct"] == 100 and rb["exito_pct"] == 0 and ra["confianza"] == "media"
    assert rb["amenazas"][0]["nombre"] == "Batería Buk" and rb["amenazas"][0]["parte_pct"] == 100
    assert rb["amenazas"][0]["corridas_pct"] == 100
    assert rb["misiones"][0]["cumplida_pct"] == 0 and rb["misiones"][0]["motivo"] == "combustible"
    assert ra["por_enemigo"]["prudente"] == {"corridas": 1, "exito_pct": 100}
    rec = planes.recomendar([rb, ra], ["F/A 1", "F/A 2"])
    assert rec["mejor"] == 1 and rec["orden"] == [1, 0]
    assert "«F/A 2»" in rec["general"][0]
    textos_b = " ".join(r["texto"] for r in rec["por_plan"][0])
    assert "Batería Buk" in textos_b and "SEAD" in textos_b  # la antiaerea: suprimirla antes
    assert "reabastecimiento en vuelo" in textos_b  # la mision se quedo sin combustible
    assert "Puente" in textos_b
    assert rec["por_plan"][1][0]["nivel"] == "bien"


def test_planes_iguales_o_todos_malos():
    obj_mal = [{"id": 1, "nombre": "Puente", "tipo": "destruir", "estado": "pendiente"}]
    r = planes.resumir([{"medicion": _medicion(False, obj_mal), "enemigo": "normal"} for _ in range(3)])
    rec = planes.recomendar([r, r], ["F/A 1", "F/A 2"])
    assert rec["mejor"] is None and "mismo resultado" in rec["general"][0]
    peor = planes.resumir([{"medicion": _medicion(False, obj_mal, perdidas=4.0), "enemigo": "normal"} for _ in range(3)])
    rec = planes.recomendar([peor, r], ["F/A 1", "F/A 2"])
    assert rec["mejor"] == 1 and "Ninguno de los planes es satisfactorio" in rec["general"][0]
    assert "«F/A 2»" in rec["general"][1]


def test_un_plan_sin_ordenes_propias_se_avisa():
    r = planes.resumir([{"medicion": _medicion(ordenes_iniciales=0), "enemigo": "normal"}])
    recs = planes.recomendaciones_plan(r)
    assert recs[0]["nivel"] == "importante" and "plan está vacío" in recs[0]["texto"]
    assert any("confianza es baja" in x["texto"] for x in recs)


def test_medir_cuenta_lo_que_cambio_en_la_corrida(db_session):
    esc = _escenario(db_session)
    caza = _unidad(db_session, esc, nombre="Caza", bando="azul", tipo="aerea", clase="caza", aeronaves=4)
    tanque = _unidad(db_session, esc, nombre="Tanques", bando="azul", tipo="terrestre", clase="blindados")
    sam = _unidad(db_session, esc, nombre="SAM", bando="rojo", tipo="terrestre", clase="antiaerea")
    objetivo = Objetivo(escenario_id=esc.id, bando="azul", tipo="proteger", nombre="Cuidar los tanques",
                        unidad_id=tanque.id)
    mision = Mision(escenario_id=esc.id, bando="azul", rol="CAS", nombre="Apoyo", estado="programada", unidad_id=caza.id,
                    turno_despegue=0, creada_turno=0)
    db_session.add_all([objetivo, mision])
    db_session.commit()
    inicio = planes.foto_inicial(db_session, esc, "azul")
    assert inicio["objetivos"] == [objetivo.id] and inicio["misiones"] == [mision.id]
    # lo que pasa en la corrida: la antiaerea derriba la mitad de los cazas y la mision falla
    caza.fuerza = 50.0
    mision.estado, mision.resultado = "fallida", "El grupo ya no esta activo."
    db_session.add(Combate(escenario_id=esc.id, turno=1, atacante_id=sam.id, defensor_id=caza.id, atacante_nombre="SAM",
                           defensor_nombre="Caza", atacante_bando="rojo", defensor_bando="azul", ratio=1.0,
                           fuerza_ini_atacante=100, fuerza_ini_defensor=100, perdida_atacante=0, perdida_defensor=50.0,
                           lat=0, lon=0, sim_segundos=60.0))
    esc.sim_segundos = 7200.0
    db_session.commit()
    m = planes.medir(db_session, esc, "azul", inicio)
    assert m["propias"]["aeronaves"] == 4 and m["propias"]["aeronaves_perdidas"] == 2.0
    assert m["amenazas"] == [{"nombre": "SAM", "clase": "antiaerea", "tipo": "antiaerea", "aeronaves": 2.0, "unidades": 0.0}]
    assert m["misiones"][0]["estado"] == "fallida" and m["misiones"][0]["aeronaves_perdidas"] == 2.0
    assert m["objetivos"][0]["estado"] == "mantenido" and m["exito"]
    assert m["horas"] == 2.0 and m["ordenes_iniciales"] == 1


def test_la_copia_del_estado_se_repone_en_otra_base(db_session):
    esc = _escenario(db_session)
    u = _unidad(db_session, esc, nombre="Fragata", bando="azul", tipo="naval", clase="fragata", ruta_json='[[1, 2]]')
    db_session.add(Objetivo(escenario_id=esc.id, bando="azul", tipo="destruir", nombre="Blanco", unidad_id=u.id))
    db_session.commit()
    inst = planes.instantanea(db_session, esc)
    assert len(inst["tablas"]["unidades"]) == 1 and inst["escenario"]["id"] == esc.id
    otra = create_engine("sqlite://")
    Base.metadata.create_all(otra)
    with sessionmaker(bind=otra)() as db2:
        planes.reponer(db2, inst, 1000, {"ia_rojo": True})
        planes.reponer(db2, inst, 1001, {"ia_rojo": True})  # cada corrida vacia la base y vuelve a cargar
        us = db2.query(Unidad).all()
        assert [(x.id, x.escenario_id, x.ruta_json) for x in us] == [(u.id, 1001, "[[1, 2]]")]
        assert db2.query(Objetivo).one().unidad_id == u.id


def test_el_proceso_no_corre_sobre_la_base_real(tmp_path):
    with pytest.raises(RuntimeError, match="base temporal"):
        planes.correr({"bando": "azul", "instantanea": {}, "base": str(tmp_path / "otra.db")}, tmp_path / "salida.json")


def test_la_api_prueba_los_planes_aparte_y_recomienda(api):
    prof = api("prof")
    esc = prof.post("/api/plantillas/demo_llanos").json()
    antes = prof.get("/api/escenarios").json()
    op = prof.get(f"/api/planes/opciones?escenario_id={esc['id']}").json()
    assert set(op["bandos"]) == {"azul", "rojo"} and op["bandos"]["azul"][0]["id"] == esc["id"]
    pedido = {"escenario_id": esc["id"], "bando": "azul", "planes": [esc["id"]], "horas": 0.25, "repeticiones": 1,
              "enemigo": "variado"}
    assert api("alfa").post("/api/planes", json=pedido).status_code in (403, 404)  # sin puesto de Estado Mayor
    assert prof.post("/api/planes", json={**pedido, "planes": [999999]}).status_code == 400
    r = prof.post("/api/planes", json=pedido)
    assert r.status_code == 200, r.text
    assert prof.post("/api/planes", json=pedido).status_code == 409  # una prueba a la vez
    assert api("bravo").get("/api/planes").json() == {"estado": "ninguna"}  # el otro bando no la ve
    limite = time.time() + 180
    while time.time() < limite:
        e = prof.get("/api/planes").json()
        if e["estado"] != "corriendo":
            break
        time.sleep(1)
    assert e["estado"] == "listo", e
    assert e["hecho"] == 1 and e["planes"][0]["corridas"] == 1
    assert e["recomendacion"]["mejor"] == 0 and e["recomendacion"]["general"]
    # los ejercicios reales no se tocan: las corridas van en su propia base
    assert prof.get("/api/escenarios").json() == antes
