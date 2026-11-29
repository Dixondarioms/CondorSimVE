"""Repeticion animada del informe: GET /api/escenarios/{id}/aar/replay entrega, en tiempo real, un cuadro cada 5
minutos simulados con las posiciones de todas las unidades, los combates de ese lapso con su lugar, las novedades
publicas y el marcador acumulado."""

from app.engine import tiempo_real
from tests.test_api import _preparar
from tests.test_tiempo_real import mundo_limpio  # noqa: F401 - fixture automatica (los ids se repiten entre pruebas)


def _jugar_tres_horas(api):
    """A avanza hacia el norte, vuelve junto a R1 y la ataca en la tercera hora (cada hora, adelantando el reloj)."""
    prof, base, a, r1, r2 = _preparar(api)
    azul = api("alfa")
    r = azul.post(f"{base}/ordenes", json={"unidad_id": a["id"], "tipo": "mover", "waypoints": [[0.1, 0.0]]})
    assert r.status_code == 200, r.text
    prof.post(f"{base}/avanzar_turno")  # hora 1: ~11 km al norte (llega en unos 22 min)
    r = azul.post(f"{base}/ordenes", json={"unidad_id": a["id"], "tipo": "mover", "waypoints": [[0.02, 0.0]]})
    assert r.status_code == 200, r.text
    prof.post(f"{base}/avanzar_turno")  # hora 2: vuelve al sur, a ~3 km de R1
    r = azul.post(f"{base}/ordenes", json={"unidad_id": a["id"], "tipo": "atacar", "objetivo_unidad_id": r1["id"]})
    assert r.status_code == 200, r.text
    prof.post(f"{base}/avanzar_turno")  # hora 3: combate continuo
    return prof, base, a, r1, r2


def test_el_replay_tiene_un_cuadro_cada_cinco_minutos(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    rp = prof.get(f"{base}/aar/replay").json()
    assert rp["escenario"]["id"] == int(base.rsplit("/", 1)[1]) and rp["escenario"]["hora_inicio_min"] == 360
    assert rp["escenario"]["tiempo_real"] is True and rp["escenario"]["duracion_cuadro_ms"] > 0
    cuadros = rp["turnos"]
    f, n = tiempo_real.FOTOGRAMA_CADA_S, int(3600 / tiempo_real.FOTOGRAMA_CADA_S)  # cuadros por hora
    assert [c["sim_segundos"] for c in cuadros] == [f * i for i in range(3 * n + 1)]  # 3 h: inicio + 3n cuadros
    assert rp["escenario"]["segundos_por_cuadro"] == f
    assert cuadros[0]["hora"] == "06:00" and cuadros[n]["hora"] == "07:00" and cuadros[-1]["hora"] == "09:00"
    assert cuadros[0]["turno"] == 1 and cuadros[-1]["turno"] == 4
    for c in cuadros:
        assert len(c["unidades"]) == 3
        for u in c["unidades"]:
            assert set(u) == {"id", "nombre", "bando", "tipo", "clase", "modelo", "sidc", "lat", "lon", "fuerza", "estado"}
    lat_a = [next(u for u in c["unidades"] if u["id"] == a["id"])["lat"] for c in cuadros]
    assert lat_a[0] == 0.0 and 0 < lat_a[1] < lat_a[2] < lat_a[4]  # avanza de a poco, cuadro a cuadro
    assert abs(lat_a[n] - 0.1) < 0.005 and abs(lat_a[2 * n] - 0.02) < 0.005  # al final de las horas 1 y 2
    assert {next(u for u in c["unidades"] if u["id"] == r2["id"])["lat"] for c in cuadros} == {1.8}


def test_el_replay_ubica_los_combates_en_su_cuadro(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    cuadros = prof.get(f"{base}/aar/replay").json()["turnos"]
    n = int(3600 / tiempo_real.FOTOGRAMA_CADA_S)
    assert all(c["combates"] == [] for c in cuadros[:2 * n + 1])  # nada hasta la hora 3
    con = [c for c in cuadros if c["combates"]]
    assert con, "el combate continuo de la hora 3 tiene que figurar"
    c = con[0]["combates"][0]
    assert c["atacante_id"] == a["id"] and c["defensor_id"] == r1["id"] and c["perdida_defensor"] > 0
    fuerza = lambda cuadro, uid: next(u for u in cuadro["unidades"] if u["id"] == uid)["fuerza"]  # noqa: E731
    assert fuerza(cuadros[2 * n], r1["id"]) == 100 and fuerza(cuadros[-1], r1["id"]) < 100
    assert cuadros[-1]["marcador"] == prof.get(f"{base}/aar").json()["marcador"]


def test_el_replay_solo_muestra_novedades_publicas(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    prof.post(f"{base}/eventos", json={"tipo": "inteligencia", "descripcion": "Solo para azul", "bando_destino": "azul"})
    prof.post(f"{base}/eventos", json={"tipo": "inteligencia", "descripcion": "Para todos", "bando_destino": "todos"})
    prof.patch(f"{base}/config", json={"clima": "lluvia"})
    prof.post(f"{base}/avanzar_turno")  # los eventos ocurrieron a las 09:00: van en el cuadro siguiente
    cuadros = prof.get(f"{base}/aar/replay").json()["turnos"]
    c = next(x for x in cuadros if x["sim_segundos"] == 3 * 3600 + tiempo_real.FOTOGRAMA_CADA_S)
    assert c["clima"] == "lluvia"
    descripciones = [e["descripcion"] for e in c["eventos"]]
    assert "Para todos" in descripciones and "El clima cambia a lluvia." in descripciones
    assert "Solo para azul" not in descripciones
    assert all("Para todos" not in [e["descripcion"] for e in x["eventos"]] for x in cuadros if x is not c)


def test_el_replay_respeta_los_permisos_del_informe(api):
    prof, base, *_ = _jugar_tres_horas(api)
    for nombre in ("alfa", "bravo"):
        assert api(nombre).get(f"{base}/aar/replay").status_code == 403  # antes de finalizar
    assert api("obs").get(f"{base}/aar/replay").status_code == 200
    prof.post(f"{base}/finalizar")
    for nombre in ("alfa", "bravo"):
        assert api(nombre).get(f"{base}/aar/replay").status_code == 200
    assert api().get(f"{base}/aar/replay").status_code == 401


def test_sin_turnos_resueltos_el_replay_esta_vacio(api):
    prof, base, *_ = _preparar(api)
    rp = prof.get(f"{base}/aar/replay").json()
    assert rp["turnos"] == [] and rp["escenario"]["turno_actual"] == 1
    # el informe completo sigue entregando lo mismo de siempre
    assert prof.get(f"{base}/aar").json()["turnos"] == []


def test_el_replay_trae_fichas_de_cada_unidad_y_rutas_de_misiones(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    rp = prof.get(f"{base}/aar/replay").json()
    assert set(rp["fichas"]) == {str(a["id"]), str(r1["id"]), str(r2["id"])}
    f = rp["fichas"][str(a["id"])]
    assert f["alcance_km"] == 50 and f["deteccion_km"] == 10 and f["tipo_nombre"]
    assert rp["misiones"] == []  # sin misiones aereas en este escenario


def test_comparar_dos_ejercicios(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    otro = prof.post("/api/escenarios", json={"nombre": "Otra vez"}).json()
    r = prof.get(f"{base}/aar/comparar/{otro['id']}")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["a"]["escenario"]["id"] == int(base.rsplit("/", 1)[1]) and d["b"]["escenario"]["id"] == otro["id"]
    azul = d["a"]["bandos"]["azul"]
    assert {"puntos", "destruidas", "dano_infligido", "fuerza_perdida", "misiles", "perdidas"} <= set(azul)
    assert d["a"]["bandos"]["rojo"]["fuerza_perdida"] > 0  # A ataco a R1
    assert len(d["a"]["curva"]) == 3 * int(3600 / tiempo_real.FOTOGRAMA_CADA_S) + 1 and d["a"]["curva"][-1]["x"] == 180.0
    assert d["b"]["curva"] == []
    # los alumnos no comparan ejercicios sin finalizar (mismos permisos que el informe)
    assert api("alfa").get(f"{base}/aar/comparar/{otro['id']}").status_code in (403, 404)
    assert prof.get(f"{base}/aar/comparar/999999").status_code == 404


def test_replay_ahora_para_el_3d_en_vivo(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    d = prof.get(f"{base}/aar/replay/ahora").json()
    c = d["cuadro"]
    assert c["vivo"] is True and c["sim_segundos"] == 3 * 3600.0 and c["hora"] == "09:00"
    assert {u["id"] for u in c["unidades"]} == {a["id"], r1["id"], r2["id"]}
    assert set(c["unidades"][0]) == {"id", "nombre", "bando", "tipo", "clase", "modelo", "sidc", "lat", "lon", "fuerza", "estado"}
    assert c["combates"] and "azul" in c["marcador"]
    # solo los combates despues de `desde`
    assert prof.get(f"{base}/aar/replay/ahora", params={"desde": 3 * 3600.0}).json()["cuadro"]["combates"] == []
    # los alumnos no lo ven mientras el ejercicio no termine
    assert api("alfa").get(f"{base}/aar/replay/ahora").status_code == 403


def test_el_replay_trae_los_objetivos_con_lugar(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    r = prof.post(f"{base}/objetivos", json={"bando": "azul", "tipo": "destruir", "nombre": "Batir R1", "unidad_id": r1["id"], "puntos": 20})
    assert r.status_code == 200, r.text
    obj = prof.get(f"{base}/aar/replay").json()["objetivos"]
    assert [(o["nombre"], o["unidad_id"], o["puntos"]) for o in obj] == [("Batir R1", r1["id"], 20)]
    assert {"estado", "turno_resuelto", "radio_km", "lat", "lon", "bando"} <= set(obj[0])


def test_se_guardan_las_detecciones_y_el_informe_cuenta_la_alerta_temprana(api):
    prof, base, a, r1, r2 = _jugar_tres_horas(api)
    rp = prof.get(f"{base}/aar/replay").json()
    pares = {tuple(p) for c in rp["turnos"] for p in (c["detecciones"] or [])}
    assert (a["id"], r1["id"]) in pares and (r1["id"], a["id"]) in pares  # se ven entre si (a 5 km)
    assert all((s, r2["id"]) not in pares for s in (a["id"],))  # R2 esta a 200 km: nadie lo ve
    det = prof.get(f"{base}/aar").json()["deteccion"]
    assert det["azul"]["contactos"] >= 1 and det["rojo"]["contactos"] >= 1
    rojo = det["rojo"]
    assert rojo["ataques_recibidos"] > 0 and rojo["con_aviso"] == rojo["ataques_recibidos"] and rojo["sorpresas"] == 0
    assert rojo["aviso_medio_min"] > 0
    assert any(s["nombre"] == "R1" for s in rojo["sensores"])
    assert "Detección y alerta temprana" in prof.get(f"{base}/aar.html").text
