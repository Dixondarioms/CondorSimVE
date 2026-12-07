"""Clases de abastecimiento I a X (engine/abastecimiento.py): consumo, efectos de la falta, existencias de las bases,
mezcla de los convoyes que fija la A-4 y su paso por el reabastecimiento."""
import json
from types import SimpleNamespace

from app.engine import abastecimiento as ab
from app.engine import logistica


def unidad(tipo="terrestre", **kw):
    base = dict(id=1, tipo=tipo, clase="infanteria", estado="activa", fuerza=100.0, combustible=100.0, municion=100.0,
                clases_json=None, existencias_clases_json=None, mezcla_json=None, en_tierra=True)
    base.update(kw)
    return SimpleNamespace(**base)


def base_logistica(**kw):
    return unidad("base", clase="deposito", stock_combustible=1000.0, stock_municion=1000.0, dano_combustible=0.0, **kw)


def test_las_diez_clases_estan_y_las_unidades_empiezan_llenas():
    assert ab.TODAS == ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
    assert set(ab.CLASES) == set(ab.TODAS)
    assert ab.niveles(unidad()) == {c: 100.0 for c in ab.EN_UNIDAD}
    assert ab.nivel(unidad(combustible=40.0), "III") == 40.0  # la III y la V son las de siempre


def test_consumo_y_aviso_cuando_se_acaba_una_clase():
    u = unidad()
    ab.consumir(u, 24, en_marcha=False)
    n = ab.niveles(u)
    assert 64 < n["I"] < 70, "un dia de viveres: un tercio de la autonomia"
    acabadas = ab.consumir(u, 60, en_marcha=False)
    assert acabadas == {"I": True}
    assert ab.niveles(u)["I"] == 0
    assert ab.desgaste(u, 2) == 2 * ab.HAMBRE_H, "sin viveres pierde fuerza"
    # las aeronaves solo gastan repuestos, y mas en vuelo
    a = unidad("aerea", clase="caza")
    ab.consumir(a, 10, en_marcha=True)
    n = ab.niveles(a)
    assert n["I"] == 100 and n["IX"] < 100


def test_efectos_de_la_falta():
    u = unidad()
    assert (ab.factor_combate(u), ab.factor_bajas(u), ab.factor_velocidad(u)) == (1.0, 1.0, 1.0)
    ab.poner_niveles(u, {"I": 10, "II": 10, "VI": 50, "VIII": 0, "IX": 0})
    assert ab.factor_combate(u) == 0.8 * 0.95
    assert ab.factor_bajas(u) == 1.2
    assert ab.factor_velocidad(u) == 0.6
    a = unidad("aerea", clase="caza", clases_json=json.dumps({"IX": 0}))
    assert ab.factor_fallas(a) == 2.0 and ab.factor_combate(a) == 1.0
    assert ab.faltantes(a) == ["IX"]
    ab.gastar_por_perdidas(u, 10)  # sin sanidad no baja de cero
    assert ab.niveles(u)["VIII"] == 0


def test_existencias_de_la_base_y_reabastecimiento_de_una_unidad():
    b = base_logistica()
    ex = ab.existencias(b)
    assert ex["III"] == 1000 and ex["V"] == 1000
    assert all(ex[c] > 0 for c in ab.TODAS)
    u = unidad(clases_json=json.dumps({"I": 20, "VIII": 90}))
    dado = ab.reabastecer_unidad(u, b, 0.5)
    assert dado["I"] == 25 and dado["VIII"] == 10
    assert ab.niveles(u)["I"] == 45
    assert ab.existencias(b)["I"] == ex["I"] - 25
    # reemplazos (VII): la unidad dañada recupera fuerza gastando equipos mayores
    herida = unidad(fuerza=60.0)
    puntos = ab.reemplazos(herida, b, 1.0)
    assert puntos == ab.REEMPLAZO_H
    assert ab.existencias(b)["VII"] == ex["VII"] - puntos * ab.VII_POR_PUNTO


def test_construccion_paga_la_reparacion_con_ingenieros():
    b = base_logistica(existencias_clases_json=json.dumps({"IV": 10}))
    assert ab.gastar_construccion(b, 25) == 10 / (25 * ab.IV_POR_PUNTO_REPARADO)
    assert ab.existencias(b)["IV"] == 0
    assert ab.gastar_construccion(b, 25) == 0


def test_mezcla_del_convoy_por_defecto_mantiene_combustible_y_municion_como_antes():
    m = ab.mezcla(unidad(clase="transporte"))
    assert abs(sum(m.values()) - ab.PUNTOS_POR_CARGA) < 1e-9
    assert m["III"] == logistica.CARGA_A_STOCK / 2 and m["V"] == logistica.CARGA_A_STOCK / 2


def test_la_a4_fija_la_mezcla_y_el_convoy_carga_y_entrega_esas_clases():
    conv = unidad(clase="transporte", mezcla_json=json.dumps(ab.normalizar_mezcla({"I": 50, "VIII": 50})))
    m = ab.mezcla(conv)
    assert ab.porcentajes(m)["I"] == 50 and m["III"] == 0
    deposito, destino = base_logistica(), base_logistica(existencias_clases_json=json.dumps({"I": 0, "VIII": 0}))
    antes = ab.existencias(deposito)
    carga = ab.carga_disponible(deposito, 20, m)
    assert carga == 20
    ab.retirar_carga(deposito, carga, m)
    assert ab.existencias(deposito)["I"] == antes["I"] - 20 * m["I"]
    assert ab.existencias(deposito)["III"] == antes["III"], "no llevo combustible"
    ab.depositar_carga(destino, carga, m)
    assert ab.existencias(destino)["I"] == 20 * m["I"]
    # en marcha da a las unidades solo las clases que lleva
    r = unidad(clases_json=json.dumps({"I": 10, "IX": 10}))
    ab.entregar_en_marcha(conv, r, 1.0, 40)
    assert ab.niveles(r)["I"] == 50 and ab.niveles(r)["IX"] == 10


def test_mezcla_por_api_solo_la_a4_y_solo_convoyes(api):
    prof = api("prof")
    esc = prof.post("/api/escenarios", json={"nombre": "Clases"}).json()
    base = f"/api/escenarios/{esc['id']}"
    conv = prof.post(f"{base}/unidades", json=dict(nombre="Convoy", bando="azul", tipo="terrestre", clase="transporte",
                                                   lat=10.0, lon=-66.0)).json()
    inf = prof.post(f"{base}/unidades", json=dict(nombre="Infantería", bando="azul", tipo="terrestre", clase="infanteria",
                                                  lat=10.0, lon=-66.0)).json()
    assert conv["mezcla"]["III"] > 0 and inf["clases"]["I"] == 100 and inf["mezcla"] is None
    r = prof.post(f"{base}/unidades/{conv['id']}/mezcla", json={"mezcla": {"I": 3, "VIII": 1}})
    assert r.status_code == 200, r.text
    assert r.json()["mezcla"]["I"] == 75 and r.json()["mezcla"]["VIII"] == 25
    assert prof.post(f"{base}/unidades/{inf['id']}/mezcla", json={"mezcla": {"I": 1}}).status_code == 400
    assert prof.post(f"{base}/unidades/{conv['id']}/mezcla", json={"mezcla": {"I": 0}}).status_code == 400
    # el estado del bando muestra las clases propias y las existencias de las bases
    estado = api("alfa").get(f"{base}/estado")
    if estado.status_code == 200:
        propias = {u["nombre"]: u for u in estado.json()["unidades"]}
        assert propias["Convoy"]["mezcla"]["I"] == 75
