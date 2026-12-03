"""El bando rojo de las operaciones conjuntas: lo conduce la IA y el director elige si es un Estado real, un país
imaginario o un actor no estatal (engine/perfil_adversario.py, adversario.py)."""

from types import SimpleNamespace

from app import adversario
from app.engine import geo, perfil_adversario as pa


def _esc(**kw):
    base = dict(perfil_rojo="", nacion_rojo="", nombre_rojo="", nacion_azul="venezuela")
    return SimpleNamespace(**{**base, **kw})


def test_perfil_nombre_y_validacion():
    assert pa.errores("estado_real", "colombia", "") == []
    assert pa.errores("estado_real", "ostrania", "")            # una nacion ficticia no es un pais real
    assert pa.errores("estado_real", "venezuela", "", "venezuela")  # no puede ser el mismo pais que el azul
    assert pa.errores("estado_real", "atlantida", "")
    assert pa.errores("otro", "", "")
    assert pa.errores("imaginario", "", "x" * 81)
    esc = _esc()
    pa.fijar(esc, "estado_real", "colombia", "ignorado")
    assert (esc.nacion_rojo, esc.nombre_rojo, pa.nombre(esc)) == ("colombia", "", "Colombia")
    pa.fijar(esc, "imaginario", "colombia", "  República de Ostrania ")
    assert esc.nacion_rojo == pa.NACION_IMAGINARIA and pa.nombre(esc) == "República de Ostrania"
    pa.fijar(esc, "no_estatal", "", "")
    assert esc.nacion_rojo == "" and pa.nombre(esc) == "Grupo armado irregular"
    # escenarios previos sin perfil: se deduce de la nacion
    assert pa.perfil_de(_esc(nacion_rojo="estados_unidos")) == "estado_real"
    assert pa.perfil_de(_esc(nacion_rojo="ostrania")) == "imaginario"
    assert pa.perfil_de(_esc()) == ""
    assert all(n.id not in ("ostrania", "valdoria", "venezuela") for n in pa.naciones_reales("venezuela"))


def test_cada_componente_del_adversario_tiene_su_conducta():
    normal = adversario.NIVELES["normal"]
    assert pa.ajustar_nivel(normal, "adv_terrestre") is normal  # convencional: el nivel del director
    g = pa.ajustar_nivel(normal, "irregular")
    assert g["relacion"] >= 1.3 and g["persecucion_km"] <= 15 and g["repliegue_km"] > 0
    c = pa.ajustar_nivel(adversario.NIVELES["agresiva"], "crimen")
    assert c["relacion"] >= 2.0 and c["persecucion_km"] <= 5 and c["repliegue_km"] >= g["repliegue_km"]
    assert pa.ajustar_nivel(normal, "ejercito") is normal  # la FANB conducida por la IA: convencional
    assert set(pa.CONDUCTA_DE) <= {"adv_terrestre", "adv_naval", "adv_aereo", "irregular", "crimen"}


def test_las_plantillas_conjuntas_traen_el_adversario_conducido_por_la_ia(api):
    prof = api("prof")
    for pid, perfil, nombre in (("antiguerrilla_fanb", "no_estatal", "Grupo armado irregular"),
                                ("orden_interno_fanb", "no_estatal", "Banda delictiva organizada"),
                                ("operacion_conjunta_fanb", "imaginario", "País Rojo (ficticio)")):
        eid = prof.post(f"/api/plantillas/{pid}").json()["id"]
        e = prof.get(f"/api/escenarios/{eid}").json()["escenario"]
        assert e["ia_rojo"] and e["perfil_rojo"] == perfil, pid
        assert pa.nombre(SimpleNamespace(**e)) == nombre, pid
    info = prof.get("/api/componentes").json()["perfil_adversario"]
    assert set(info["perfiles"]) == set(pa.PERFILES) and info["conducta_de"]["irregular"] == "guerrilla"


def test_api_el_director_configura_el_adversario(api):
    prof = api("prof")
    eid = prof.post("/api/escenarios", json={"nombre": "Conjunto"}).json()["id"]
    url = f"/api/escenarios/{eid}/adversario"
    assert api("alfa").put(url, json={"perfil": "no_estatal"}).status_code in (403, 404)  # no es el director
    r = prof.put(url, json={"perfil": "estado_real", "nacion": "colombia", "ia": True, "nivel": "agresiva"})
    assert r.status_code == 200, r.text
    assert r.json() == {"perfil": "estado_real", "nombre": "Colombia", "ia": True, "nivel": "agresiva"}
    e = prof.get(f"/api/escenarios/{eid}").json()
    assert e["escenario"]["nacion_rojo"] == "colombia" and e["escenario"]["conduccion_rojo"] == "ia"
    assert any("Colombia" in ev["descripcion"] for ev in e.get("eventos", []))
    assert prof.put(url, json={"perfil": "estado_real", "nacion": "venezuela"}).status_code == 400
    assert prof.put(url, json={"perfil": "imaginario", "nombre": "x" * 90}).status_code == 400
    assert prof.put(url, json={"nivel": "suicida"}).status_code == 400
    assert prof.put(url, json={"otra": 1}).status_code == 400
    r = prof.put(url, json={"perfil": "imaginario", "nombre": "República de Ostrania"}).json()
    assert r["perfil"] == "imaginario" and r["nombre"] == "República de Ostrania"
    assert prof.put(url, json={"ia": False}).json()["ia"] is False


def test_los_alumnos_de_un_bando_conducido_por_la_ia_no_le_dan_ordenes(api):
    from tests.test_api import _preparar
    prof, base, a, r1, _ = _preparar(api)
    orden = {"unidad_id": r1["id"], "tipo": "mover", "waypoints": [[0.1, 0.1]]}
    assert prof.put(f"{base}/adversario", json={"ia": True}).status_code == 200
    r = api("bravo").post(f"{base}/ordenes", json=orden)
    assert r.status_code == 403 and "IA" in r.json()["detail"]
    # el bando azul sigue con sus alumnos
    assert api("alfa").post(f"{base}/ordenes", json={"unidad_id": a["id"], "tipo": "mover", "waypoints": [[0.01, 0.01]]}).status_code == 200
    assert prof.put(f"{base}/adversario", json={"ia": False}).status_code == 200
    assert api("bravo").post(f"{base}/ordenes", json=orden).status_code == 200


def test_aplicar_un_tipo_de_operacion_conjunta_pone_al_rojo_bajo_la_ia(api):
    prof = api("prof")
    eid = prof.post("/api/escenarios", json={"nombre": "Conjunto"}).json()["id"]
    assert prof.put(f"/api/escenarios/{eid}/operacion", json={"tipo": "antiguerrilla"}).status_code == 200
    assert prof.get(f"/api/escenarios/{eid}").json()["escenario"]["ia_rojo"] is True


def test_la_guerrilla_se_repliega_ante_una_fuerza_superior_en_vez_de_atacarla(api):
    prof = api("prof")
    eid = prof.post("/api/escenarios", json={"nombre": "Antiguerrilla"}).json()["id"]
    base = f"/api/escenarios/{eid}"

    def unidad(**kw):
        r = prof.post(f"{base}/unidades", json=kw)
        assert r.status_code == 200, r.text
        return r.json()

    columna = unidad(nombre="Columna", bando="rojo", tipo="terrestre", clase="columna_irregular", lat=0.0, lon=0.0,
                     deteccion_km=20)
    campamento = unidad(nombre="Campamento", bando="rojo", tipo="base", clase="campamento_irregular", lat=-0.25, lon=0.0)
    unidad(nombre="Batallón blindado", bando="azul", tipo="terrestre", clase="blindado", lat=0.05, lon=0.0)
    assert prof.put(f"{base}/adversario", json={"perfil": "no_estatal", "ia": True}).status_code == 200
    ordenes = [o for o in prof.get(base).json()["ordenes"] if o["unidad_id"] == columna["id"]
               and o["estado"] in ("pendiente", "en_ejecucion")]
    assert ordenes, "la IA debe decidir algo para la columna"
    assert all(o["tipo"] != "atacar" for o in ordenes)
    destino = ordenes[-1]["waypoints"][-1]
    # se aleja del blindado: hacia su campamento, al sur
    assert geo.distancia_km(destino[0], destino[1], campamento["lat"], campamento["lon"]) < 5
