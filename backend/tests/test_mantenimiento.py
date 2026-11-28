"""Mantenimiento y disponibilidad de las aeronaves en tiempo real (engine/mantenimiento.py): horas de vuelo,
inspecciones, fallas en vuelo, aeronaves no listas al despegar y taller de las bases con equipos limitados."""

import pytest

from app.engine import aeronaves, disponibilidad, mantenimiento
from tests.test_orders import _escenario, _unidad
from tests.test_tiempo_real import CAZA, _correr, _orden, mundo_limpio  # noqa: F401 - fixture automatica


def _con_fallas(db):
    esc = _escenario(db)
    esc.fallas = True
    db.commit()
    return esc


def _base(db, esc, **kw):
    return _unidad(db, esc, nombre="BA", tipo="base", clase="base_aerea", velocidad_kmh=0, alcance_km=25, **kw)


def _crear(lista):
    """crear_grupo de prueba: arma el grupo reparado y lo anota."""
    def crear(base, modelo, n):
        g = aeronaves.crear_grupo(base, modelo, n, "")
        g.en_tierra, g.base_id = True, base.id
        lista.append(g)
        return g
    return crear


def test_sin_la_opcion_no_hay_horas_ni_taller(db_session):
    esc = _escenario(db_session)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=2, **CAZA)
    _orden(db_session, esc, c, "mover", waypoints=[[0.0, 3.0]])
    _correr(db_session, esc, 600)
    assert (c.horas_vuelo or 0.0) == 0.0 and mantenimiento.publico(c, esc) is None


def test_el_grupo_suma_horas_de_vuelo(db_session):
    esc = _con_fallas(db_session)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=2, **CAZA)
    _orden(db_session, esc, c, "mover", waypoints=[[0.0, 3.0]])
    _correr(db_session, esc, 1800)
    assert c.horas_vuelo == pytest.approx(0.5, abs=0.05)
    p = mantenimiento.publico(c, esc)
    assert p["intervalo"] == mantenimiento.INTERVALO_H["caza"] and not p["en_taller"]


def test_cumplidas_las_horas_va_a_inspeccion_y_no_despega_hasta_terminarla(db_session):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=2, en_tierra=True, base_id=base.id,
                horas_vuelo=15.0, **CAZA)
    _correr(db_session, esc, 120)
    assert c.mant_motivo == "inspeccion" and c.mant_hasta == pytest.approx(60 + 4 * 3600, abs=61)
    assert "inspección programada" in mantenimiento.motivo_sin_despegar(c, esc)
    assert aeronaves.en_mantenimiento(c)
    nuevas = []
    textos, _ = mantenimiento.avanzar(esc, [base, c], c.mant_hasta + 1, _crear(nuevas))
    assert c.mant_hasta is None and c.horas_vuelo == 0.0 and not aeronaves.en_mantenimiento(c)
    assert any("terminó su inspección programada" in t for _, t in textos) and not nuevas
    assert mantenimiento.taller(base) == []


def test_el_taller_tiene_equipos_limitados_y_cola(db_session):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    g = _unidad(db_session, esc, nombre="Grupo", modelo="f16", aeronaves=2, en_tierra=True, base_id=base.id, **CAZA)
    mantenimiento.ingresar(esc, base, "f16", 3, "falla", 0.0)
    mantenimiento.ingresar(esc, base, "f16", 2, "inspeccion", 0.0, grupo=g)
    nuevas = []
    mantenimiento.avanzar(esc, [base, g], 0.0, _crear(nuevas))
    t1, t2 = mantenimiento.taller(base)
    assert t1["hasta"] is not None and t2["hasta"] is None  # 4 equipos: 3 ocupados, el grupo de 2 espera
    assert g.mant_hasta == mantenimiento.EN_COLA and "espera un equipo" in mantenimiento.motivo_sin_despegar(g, esc)
    textos, nuevas_ahora = mantenimiento.avanzar(esc, [base, g], t1["hasta"] + 1, _crear(nuevas))
    assert len(nuevas_ahora) == 1 and nuevas_ahora[0].aeronaves == 3 and nuevas_ahora[0].en_tierra
    assert g.mant_hasta is not None and g.mant_hasta > 0  # ya empezo su inspeccion
    assert any("reparada(s)" in t for _, t in textos)


def test_las_reparadas_se_suman_a_un_grupo_igual_en_tierra(db_session):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    g = _unidad(db_session, esc, nombre="Halcón", modelo="f16", aeronaves=2, en_tierra=True, base_id=base.id, **CAZA)
    mantenimiento.ingresar(esc, base, "f16", 1, "falla", 0.0)
    mantenimiento.avanzar(esc, [base, g], 0.0, _crear([]))
    textos, nuevas = mantenimiento.avanzar(esc, [base, g], 7 * 3600, _crear([]))
    assert not nuevas and g.aeronaves == 3 and "se sumaron a Halcón" in textos[0][1]


def test_base_danada_trabaja_con_la_mitad_de_equipos(db_session):
    esc = _con_fallas(db_session)
    sana = _base(db_session, esc)
    danada = _unidad(db_session, esc, nombre="BB", tipo="base", clase="base_aerea", velocidad_kmh=0, fuerza=40.0)
    assert mantenimiento.equipos(sana) == 4 and mantenimiento.equipos(danada) == 2


def test_las_del_taller_ocupan_plazas_y_cuentan_para_el_tope(db_session):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    antes_plazas = aeronaves.plazas_libres(base, [base])
    antes = aeronaves.aeronaves_en_servicio([base])
    mantenimiento.ingresar(esc, base, "f16", 3, "falla", 0.0)
    assert aeronaves.plazas_libres(base, [base]) == antes_plazas - 3
    assert aeronaves.aeronaves_en_servicio([base]) == antes + 3
    assert aeronaves.aeronaves_en_servicio([base], drones=True) == 0


def test_si_fallan_todas_en_vuelo_el_grupo_regresa_y_al_aterrizar_va_al_taller(db_session, monkeypatch):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=2, lat=0.0, lon=0.3, **CAZA)
    _orden(db_session, esc, c, "mover", waypoints=[[0.0, 3.0]])
    monkeypatch.setattr(disponibilidad, "falla_por_hora", lambda u: 1e6)  # fallan todas en el primer minuto
    _correr(db_session, esc, 120)
    assert c.mant_motivo == "falla"
    monkeypatch.setattr(disponibilidad, "falla_por_hora", lambda u: 0.0)
    _correr(db_session, esc, 1800)
    assert c.en_tierra and c.base_id == base.id and c.mant_hasta is not None


def test_si_falla_una_sola_las_demas_siguen_y_la_averiada_va_al_taller(db_session, monkeypatch):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    c = _unidad(db_session, esc, nombre="Caza", modelo="f16", aeronaves=4, lat=0.0, lon=0.3, **CAZA)
    _orden(db_session, esc, c, "mover", waypoints=[[0.0, 3.0]])
    monkeypatch.setattr(mantenimiento, "fallas", lambda esc_, u, h, t: 1 if u.id == c.id and t < 70 else 0)
    _correr(db_session, esc, 120)
    assert c.aeronaves == 3 and c.mant_motivo is None
    assert mantenimiento.sueltas_en_taller(base) == 1


def test_al_despegar_las_que_no_estan_listas_quedan_en_el_taller(db_session, monkeypatch):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    monkeypatch.setattr(disponibilidad, "tasa_disponibilidad", lambda m: 0.0)
    o = _orden(db_session, esc, base, "despegar", detalle=aeronaves.codificar("f16", 2, "Halcón"))
    assert o.estado == "rechazada" and "Ninguna aeronave lista" in o.resultado
    assert mantenimiento.sueltas_en_taller(base) == 2
    monkeypatch.setattr(disponibilidad, "tasa_disponibilidad", lambda m: 1.0)
    o = _orden(db_session, esc, base, "despegar", detalle=aeronaves.codificar("f16", 2, "Águila"))
    assert o.estado == "resuelta" and "Salieron" not in o.resultado


def test_la_ficha_de_la_base_muestra_su_taller(db_session):
    esc = _con_fallas(db_session)
    base = _base(db_session, esc)
    mantenimiento.ingresar(esc, base, "f16", 2, "falla", 0.0)
    mantenimiento.avanzar(esc, [base], 0.0, _crear([]))
    p = mantenimiento.publico(base, esc)
    assert p["equipos"] == 4 and p["ocupados"] == 2
    assert p["taller"][0]["motivo"] == "falla técnica" and not p["taller"][0]["en_cola"]
