"""Cargas de armamento por aeronave y existencias de armas en bases y buques (engine/armas.py)."""

import json

from app.engine import aeronaves, armas, ota, tiempo_real, weaponeering
from app.models.unidad import Unidad
from tests.test_api import _preparar
from tests.test_orders import _escenario, _unidad
from tests.test_tiempo_real import CAZA, _correr, _orden, mundo_limpio  # noqa: F401 - fixture automatica

BASE = dict(tipo="base", clase="base_aerea", velocidad_kmh=0, alcance_km=25)


def test_cargas_segun_el_modelo():
    f16 = armas.cargas_de("f16")
    assert set(f16) == {"aire_aire", "ataque", "antibuque", "sead", "reconocimiento"}
    assert f16["aire_aire"] == {"M120": 4, "M9X": 2} and "HPN" in f16["antibuque"] and "HRM" in f16["sead"]
    assert armas.carga_por_defecto("f16") == "aire_aire"
    assert "MA6" in armas.cargas_de("su30")["antibuque"]
    assert set(armas.cargas_de("e2d")) == {"reconocimiento"}  # sin armas
    assert armas.alcance_arma("M120") == 75 and armas.alcance_arma("BMK") == armas.ALCANCE_BOMBA_KM
    assert 0 < armas.pk("M9X") <= 1 and armas.pk("BBU") == armas.PK_GUIADA


def test_el_despegue_arma_al_grupo_desde_las_existencias_de_la_base(db_session):
    esc = _escenario(db_session)
    base = _unidad(db_session, esc, nombre="BA", **BASE)
    o = _orden(db_session, esc, base, "despegar", detalle=aeronaves.codificar("f16", 2, "Halcon", "antibuque"))
    g = db_session.query(Unidad).filter(Unidad.nombre == "Halcon").one()
    assert "carga antibuque" in o.resultado
    assert armas.datos(g)["quedan"] == {"HPN": 4, "M9X": 4} and g.municion == 100.0
    assert armas.existencias(base)["HPN"] == armas.inicial(base, "HPN") - 4


def test_cada_pasada_gasta_misiles_reales_y_sin_armas_vuelve(db_session):
    esc = _escenario(db_session)
    _unidad(db_session, esc, nombre="BA", lat=-0.5, **BASE)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=2, **CAZA)
    armas.armar(c, "aire_aire")
    intruso = _unidad(db_session, esc, nombre="Intruso", bando="rojo", lat=0.3, lon=0.0, fuerza=100.0, aeronaves=4,
                      **{k: v for k, v in CAZA.items()})
    db_session.commit()
    _orden(db_session, esc, c, "atacar", objetivo=intruso)
    _correr(db_session, esc, 30)  # a 33 km: con el AIM-120 (75 km) ya tira
    assert armas.datos(c)["quedan"]["M120"] == 6 and c.municion < 100
    for _ in range(12):
        _correr(db_session, esc, tiempo_real.RECARGA_AIRE_AIRE_S)
        if intruso.estado != "activa" or not armas.utiles(c, intruso):
            break
    assert armas.datos(c)["quedan"]["M120"] < 6


def test_bombas_solo_desde_cerca_y_contra_superficie(db_session):
    esc = _escenario(db_session)
    c = _unidad(db_session, esc, nombre="Ataque", modelo="f16", aeronaves=2, **CAZA)
    armas.armar(c, "ataque")
    blanco = _unidad(db_session, esc, nombre="Deposito", bando="rojo", lat=0.4, lon=0.0, velocidad_kmh=0)
    avion = _unidad(db_session, esc, nombre="Avion", bando="rojo", lat=0.1, **CAZA)
    assert armas.utiles(c, blanco) == ["BGB"]
    assert armas.alcance(c, blanco) == 12  # GBU-10: 12 km
    assert armas.utiles(c, avion) == ["M9X"]  # solo la autodefensa sirve contra aviones
    assert armas.por_pasada(c, "BGB") == 2  # la mitad de las bombas de cada aeronave
    sin = _unidad(db_session, esc, nombre="Viejo", **CAZA)
    assert armas.alcance(sin, blanco) == sin.alcance_km  # sin carga: como antes


def test_al_rearmar_devuelve_lo_que_no_tiro_y_carga_de_nuevo(db_session):
    esc = _escenario(db_session)
    base = _unidad(db_session, esc, nombre="BA", **BASE)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=1, en_tierra=True, base_id=base.id, **CAZA)
    armas.armar(c, "aire_aire", base)
    armas.gastar(c, "M120")
    antes = armas.existencias(base)["M120"]
    c.espera_hasta, c.espera_restante = 10.0, 1
    db_session.commit()
    _correr(db_session, esc, 30)
    assert armas.datos(c)["quedan"]["M120"] == 4
    assert armas.existencias(base)["M120"] == antes + 3 - 4  # devolvio 3 y tomo 4


def test_existencias_escasas_dan_carga_incompleta(db_session):
    esc = _escenario(db_session)
    base = _unidad(db_session, esc, nombre="BA", **BASE)
    base.existencias_json = json.dumps({"M120": 1, "M9X": 0})
    g = _unidad(db_session, esc, nombre="G", modelo="f16", aeronaves=2, **CAZA)
    texto = armas.armar(g, "aire_aire", base)
    assert "incompleta" in texto and armas.datos(g)["quedan"] == {"M120": 1, "M9X": 0}
    assert armas.error_de_carga("f16", "aire_aire", 2, base) is not None  # sin AIM-9X no despega con esa carga


def test_weaponeering_usa_la_cantidad_de_la_carga():
    w = weaponeering.calcular("BGB", "radar", dmpi=2, aeronaves=2, por_aeronave=4)
    assert w["por_aeronave"] == 4 and w["lleva"] == 8


def test_api_despegue_con_carga_ota_y_existencias(api):
    prof, base_url, a, r1, r2 = _preparar(api)
    alfa = api("alfa")
    ba = prof.post(f"{base_url}/unidades", json=dict(nombre="BA Sur", bando="azul", tipo="base", clase="base_aerea",
                                                    lat=-0.5, lon=0.0)).json()
    r = alfa.post(f"{base_url}/ordenes", json={"unidad_id": ba["id"], "tipo": "despegar", "modelo": "f16", "aeronaves": 2,
                                              "indicativo": "Rayo", "carga": "sead"})
    assert r.status_code == 200, r.text
    assert "carga sead" in r.json()["resultado"].lower()
    r = alfa.post(f"{base_url}/ordenes", json={"unidad_id": ba["id"], "tipo": "despegar", "modelo": "e2d", "aeronaves": 1,
                                              "carga": "ataque"})
    assert r.status_code == 400 and "no lleva la carga" in r.json()["detail"]
    est = alfa.get(base_url).json()
    rayo = next(u for u in est["unidades"] if u["nombre"] == "Rayo")
    assert rayo["armamento"]["nombre"] == "sead" and "AGM-88" in rayo["armamento_texto"]
    base_est = next(u for u in est["unidades"] if u["id"] == ba["id"])
    assert base_est["existencias_armas"]["HRM"] == armas.inicial(type("B", (), {"tipo": "base"})(), "HRM") - 4
    assert api("bravo").get(base_url).status_code == 200
    r = prof.put(f"{base_url}/unidades/{ba['id']}/existencias", json={"HRM": 0})
    assert r.status_code == 200 and r.json()["HRM"] == 0
    assert alfa.put(f"{base_url}/unidades/{ba['id']}/existencias", json={"HRM": 5}).status_code == 403
    assert ota.validar("CAP", "f16", None, {"carga": "ataque"})
    assert not ota.validar("CAP", "f16", None, {"carga": "aire_aire", "armamento_primario": "M120"})
    cat = alfa.get("/api/catalogo").json()
    assert cat["cargas"]["f16"]["aire_aire"]["M120"] == 4 and cat["armas"]["HPN"]["tipo"] == "ab"


# ---------- aire-aire misil por misil ----------
def test_derribos_aire_aire_reparte_los_misiles_entre_los_blancos():
    # 2 misiles a 0.5 contra 2 aeronaves: uno a cada una -> 1 derribo esperado
    assert armas.derribos_aire_aire(0.5, 2, 2) == 1.0
    # 2 misiles contra 1 aeronave: 1 - 0.5^2
    assert armas.derribos_aire_aire(0.5, 2, 1) == 0.75
    # 3 misiles contra 2: una recibe dos (0.75) y la otra uno (0.5)
    assert armas.derribos_aire_aire(0.5, 3, 2) == 1.25
    assert armas.derribos_aire_aire(0.5, 0, 2) == 0.0
    assert armas.derribos_aire_aire(0.0, 4, 2) == 0.0
    # con sorteo, resultado entero
    assert armas.derribos_aire_aire(0.5, 2, 2, sorteo=lambda: 0.1) == 2.0
    assert armas.derribos_aire_aire(0.5, 2, 2, sorteo=lambda: 0.9) == 0.0


def test_aeronaves_vivas_y_tope_de_misiles_por_pasada():
    u = Unidad(nombre="G", bando="azul", tipo="aerea", lat=0, lon=0, aeronaves=4, fuerza=50.0)
    assert armas.aeronaves_vivas(u) == 2
    u.fuerza = 0.0
    assert armas.aeronaves_vivas(u) == 0
    u.fuerza, u.aeronaves = 100.0, 4
    u.armamento_json = json.dumps({"nombre": "aire_aire", "quedan": {"M120": 8}, "por_aeronave": {"M120": 2}})
    assert armas.gastar(u, "M120", maximo=2) == 2  # dos misiles por blanco contra una sola aeronave
    assert json.loads(u.armamento_json)["quedan"]["M120"] == 6
    assert armas.gastar(u, "M120") == 4


# ---------- ataque a unidades de tierra arma por arma ----------
def test_elementos_de_una_unidad_de_tierra_por_escalon_clase_o_bateria():
    def u(**kw):
        return Unidad(nombre="X", bando="rojo", tipo="terrestre", lat=0, lon=0, **kw)

    assert tiempo_real.elementos(u(clase="infanteria", echelon="batallon")) == 40
    assert tiempo_real.elementos(u(clase="infanteria", echelon="compania")) == 12
    assert tiempo_real.elementos(u(clase="radar")) == 3
    bat = u(clase="antiaerea", modelo="buk_m3")
    from app.engine import defensa_aerea

    assert tiempo_real.elementos(bat) == defensa_aerea.sistema(bat).total_vehiculos > 0
    assert tiempo_real.blanco_por_elementos(u(clase="infanteria"))
    assert not tiempo_real.blanco_por_elementos(Unidad(nombre="B", bando="rojo", tipo="base", clase="base_aerea", lat=0, lon=0))


# ---------------------------------------------------------------- interferencia de GPS (engine/zonas.py)
def test_que_armas_dependen_del_gps():
    assert armas.guia_gps("JDM") == "solo" and armas.guia_gps("JAS") == "buscador"
    assert armas.guia_gps("BBU") is None and armas.guia_gps("HRM") is None  # laser y antirradiacion, no
    assert armas.FACTOR_GPS["solo"] < armas.FACTOR_GPS["buscador"] < 1
    assert armas.publico()["JDM"]["gps"] == "solo"


def _ataque_jdam(db_session, zona_de=None, inhibidor_cae=False):
    """Un F-15E con JDAM ataca un deposito rojo; con `zona_de`, ese bando interfiere el GPS sobre el blanco."""
    from app.engine import zonas
    from app.models.aar import Combate
    from app.models.zona import Zona

    tiempo_real.MUNDOS.clear()
    esc = _escenario(db_session)
    c = _unidad(db_session, esc, nombre="Strike", modelo="f15e", aeronaves=2, **CAZA)
    armas.armar(c, "ataque")
    blanco = _unidad(db_session, esc, nombre="Deposito", bando="rojo", lat=0.15, lon=0.0, velocidad_kmh=0)
    if zona_de:
        inhibidor = _unidad(db_session, esc, nombre="Inhibidor", bando=zona_de, clase="guerra_electronica",
                            lat=0.2, lon=0.0, velocidad_kmh=0)
        z = Zona(escenario_id=esc.id, bando=zona_de, tipo="gps", puntos_json=json.dumps(zonas.circulo(0.2, 0.0, 30)))
        zonas.anclar(z, inhibidor)
        db_session.add(z)
        if inhibidor_cae:
            inhibidor.estado = "destruida"
    db_session.commit()
    _orden(db_session, esc, c, "atacar", objetivo=blanco)
    _correr(db_session, esc, 60)
    return [cb.efectos or "" for cb in db_session.query(Combate).filter(Combate.escenario_id == esc.id)]


def test_la_interferencia_de_gps_del_enemigo_le_quita_precision_a_las_jdam(db_session):
    assert any("JDAM" in d or "GBU-31" in d for d in _ataque_jdam(db_session))  # sin interferencia ataca normal
    assert not any("GPS interferido" in d for d in _ataque_jdam(db_session))
    assert any("GPS interferido x0.30" in d for d in _ataque_jdam(db_session, zona_de="rojo"))
    assert not any("GPS interferido" in d for d in _ataque_jdam(db_session, zona_de="azul"))  # la propia no afecta
    assert not any("GPS interferido" in d for d in _ataque_jdam(db_session, zona_de="rojo", inhibidor_cae=True))


def test_api_zona_de_interferencia_de_gps(api):
    prof, base, a, r1, r2 = _preparar(api)
    alfa = api("alfa")
    ge = prof.post(f"{base}/unidades", json=dict(nombre="Inhibidor", bando="azul", clase="guerra_electronica",
                                                 lat=0.1, lon=0.1)).json()
    # el bando: alrededor de su unidad de guerra electronica, hasta 150 km
    assert alfa.post(f"{base}/zonas", json={"tipo": "gps", "puntos": [[0, 0], [0, 1], [1, 1]]}).status_code == 400
    assert alfa.post(f"{base}/zonas", json={"tipo": "gps", "unidad_id": a["id"], "radio_km": 50}).status_code == 400
    assert alfa.post(f"{base}/zonas", json={"tipo": "gps", "unidad_id": ge["id"], "radio_km": 200}).status_code == 400
    r = alfa.post(f"{base}/zonas", json={"tipo": "gps", "unidad_id": ge["id"], "radio_km": 80, "armas": True})
    assert r.status_code == 200, r.text
    assert r.json()["tipo"] == "gps" and r.json()["armas"] is False and r.json()["unidad_id"] == ge["id"]
    assert alfa.patch(f"{base}/zonas/{r.json()['id']}", json={"armas": True}).status_code == 400
    # el director, donde quiera
    assert prof.post(f"{base}/zonas", json={"tipo": "gps", "puntos": [[0, 0], [0, 1], [1, 1]]}).status_code == 200
