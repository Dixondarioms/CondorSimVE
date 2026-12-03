"""Operaciones conjuntas de la FANB: componentes de cada bando, exclusividad de unidades, tipos de operación y plan de
responsabilidades (engine/componentes.py, engine/operaciones.py)."""

from types import SimpleNamespace

import pytest

from app.engine import catalogo, componentes, operaciones, plantillas
from app.models.unidad import Unidad


def _u(clase, bando="azul", tipo=None, componente=""):
    return SimpleNamespace(clase=clase, tipo=tipo or catalogo.CLASES[clase].tipo, componente=componente, bando=bando)


def test_componente_de_la_fanb_por_clase_y_tipo():
    assert componentes.de_unidad(_u("infanteria")) == "ejercito"
    assert componentes.de_unidad(_u("fragata")) == "armada"
    assert componentes.de_unidad(_u("puerto")) == "armada"
    assert componentes.de_unidad(_u("caza")) == "aviacion"
    assert componentes.de_unidad(_u("gnb_seguridad")) == "gnb"
    assert componentes.de_unidad(_u("refineria")) == "gnb"
    assert componentes.de_unidad(_u("milicia")) == "milicia"


def test_el_codai_conduce_la_defensa_aeroespacial_como_un_componente_mas():
    assert "codai" in componentes.FANB
    for clase in ("radar", "alerta_temprana", "antiaerea", "antiaerea_portatil", "artilleria_antiaerea"):
        assert componentes.de_unidad(_u(clase)) == "codai", clase
    # los interceptores son de la Aviacion y pasan al CODAI solo cuando el escenario los asigna
    assert componentes.de_unidad(_u("caza")) == "aviacion"
    assert componentes.de_unidad(_u("caza", componente="codai")) == "codai"
    # el adversario no tiene CODAI: su defensa aerea es de sus fuerzas terrestres
    assert componentes.de_unidad(_u("antiaerea", "rojo")) == "adv_terrestre"
    assert componentes.error_de_componente("codai", "rojo")


def test_la_aviacion_del_ejercito_y_la_infanteria_de_marina_se_asignan_a_su_componente():
    ejercito = {cl for f in componentes.FANB["ejercito"].familias for cl in f.clases}
    armada = {cl for f in componentes.FANB["armada"].familias for cl in f.clases}
    assert {"helicoptero", "helicoptero_artillado"} <= ejercito  # Aviacion del Ejercito
    assert {"infanteria", "helicoptero"} <= armada  # Infanteria de Marina y Aviacion Naval
    assert componentes.de_unidad(_u("helicoptero", componente="ejercito")) == "ejercito"
    assert componentes.de_unidad(_u("helicoptero")) == "aviacion"


def test_la_cadena_de_mando_y_las_regiones_de_defensa_integral():
    from app.engine import territorio

    assert [n["id"] for n in componentes.CADENA_DE_MANDO] == ["comandante_en_jefe", "ministerio", "ceofanb"]
    assert len(territorio.REDIS) == 8
    assert territorio.redi_de(10.48, -68.01) == "central"  # Puerto Cabello
    assert territorio.redi_de(10.49, -66.88) == "capital"
    assert territorio.redi_de(7.24, -70.73) == "llanos"  # Guasdualito
    assert territorio.redi_de(11.9, -67.9) == "maritima"  # en el mar, al norte
    assert territorio.redi_de(6.4, -62.5) == "guayana"


def test_el_adversario_tiene_otra_organizacion_que_la_fanb():
    assert not set(componentes.FANB) & set(componentes.ADVERSARIO)
    assert componentes.de_unidad(_u("infanteria", "rojo")) == "adv_terrestre"
    assert componentes.de_unidad(_u("destructor", "rojo")) == "adv_naval"
    assert componentes.de_unidad(_u("caza", "rojo")) == "adv_aereo"
    assert componentes.de_unidad(_u("radar", "rojo")) == "adv_terrestre"  # sin CODAI: es de sus fuerzas terrestres
    assert componentes.de_unidad(_u("columna_irregular", "rojo")) == "irregular"
    assert componentes.de_unidad(_u("bloqueo_vial", "rojo")) == "crimen"
    assert componentes.de_unidad(_u("infanteria", "neutral")) == ""


def test_el_componente_fijado_manda_solo_dentro_de_su_bando():
    assert componentes.de_unidad(_u("infanteria", componente="armada")) == "armada"
    assert componentes.de_unidad(_u("infanteria", componente="adv_naval")) == "ejercito"  # no es de su bando
    assert componentes.de_unidad(_u("infanteria", "rojo", componente="armada")) == "adv_terrestre"
    assert componentes.error_de_componente("armada", "rojo")
    assert componentes.error_de_componente("irregular", "rojo") is None


def test_las_unidades_exclusivas_no_cruzan_de_bando():
    for clase in ("milicia", "gnb_seguridad"):
        assert componentes.error_de_exclusividad(clase, "azul") is None
        assert "FANB" in componentes.error_de_exclusividad(clase, "rojo")
    for clase in ("columna_irregular", "celula_urbana", "grupo_delictivo", "bloqueo_vial", "lancha_irregular",
                  "avioneta_ilicita", "campamento_irregular"):
        assert componentes.error_de_exclusividad(clase, "rojo") is None
        assert "adversario" in componentes.error_de_exclusividad(clase, "azul")
    assert componentes.error_de_exclusividad("infanteria", "rojo") is None


def test_las_clases_de_cada_componente_existen_y_pertenecen_a_su_bando():
    for c in componentes.TODOS.values():
        vistas = [cl for f in c.familias for cl in f.clases]
        assert len(vistas) == len(set(vistas)), c.id
        for cl in vistas:
            assert cl in catalogo.CLASES, (c.id, cl)
            exclusiva = catalogo.CLASES[cl].solo_bando
            assert not exclusiva or exclusiva == c.bando, (c.id, cl)


def test_toda_plantilla_respeta_la_exclusividad_y_los_componentes_de_su_bando():
    for p in plantillas.PLANTILLAS.values():
        for u in p.unidades:
            assert componentes.error_de_exclusividad(u.clase, u.bando) is None, (p.id, u.nombre)
            assert componentes.error_de_componente(u.componente, u.bando) is None, (p.id, u.nombre)


@pytest.mark.parametrize("pid", ["operacion_conjunta_fanb", "ejercicio_conjunto_fanb", "orden_interno_fanb",
                                 "antiguerrilla_fanb"])
def test_las_plantillas_conjuntas_tienen_a_la_fanb_y_un_adversario_con_otras_unidades(pid):
    p = plantillas.PLANTILLAS[pid]
    assert p.ia_rojo and p.tipo_operacion in operaciones.OPERACIONES
    por_bando = {"azul": set(), "rojo": set()}
    for u in p.unidades:
        por_bando[u.bando].add(componentes.de_unidad(_u(u.clase, u.bando, componente=u.componente)))
    assert por_bando["azul"] <= set(componentes.FANB) and por_bando["rojo"] <= set(componentes.ADVERSARIO)
    esperado = set(operaciones.OPERACIONES[p.tipo_operacion].componentes_adversarios)
    assert por_bando["rojo"] <= esperado, pid
    nombres_azul = {u.nombre for u in p.unidades if u.bando == "azul"}
    nombres_rojo = {u.nombre for u in p.unidades if u.bando == "rojo"}
    assert not nombres_azul & nombres_rojo
    if pid != "ejercicio_conjunto_fanb" and pid != "operacion_conjunta_fanb":
        assert por_bando["azul"] == set(componentes.FANB)


def test_crear_la_plantilla_guarda_componente_tipo_y_aplica_reglas(db_session):
    esc = plantillas.crear_desde_plantilla(db_session, "orden_interno_fanb")
    assert esc.tipo_operacion == "orden_interno"
    from app.engine import doctrina
    assert doctrina.de_bando(esc, "azul")["armas_superficie"] == "restringido"  # fuerza publica: fuego restringido
    assert doctrina.de_bando(esc, "rojo")["armas_superficie"] == "retenido"  # no cambia lo del adversario
    assert esc.fases_json and "Restablecimiento" in esc.fases_json
    filas = db_session.query(Unidad).filter(Unidad.escenario_id == esc.id).all()
    por_nombre = {u.nombre: u for u in filas}
    assert por_nombre["Infantería de Marina (seguridad del puerto)"].componente == "armada"
    assert {componentes.de_unidad(u) for u in filas if u.bando == "rojo"} == {"crimen"}

    esc2 = plantillas.crear_desde_plantilla(db_session, "ejercicio_conjunto_fanb")
    assert esc2.practica  # ejercicio: el alumno maneja el reloj


def test_el_plan_por_defecto_cubre_a_los_cinco_componentes_y_un_cambio_se_suma():
    for op in operaciones.OPERACIONES.values():
        assert set(op.plan) == set(componentes.FANB), op.id
        assert any(c.rol == "principal" for c in op.plan.values()), op.id
        assert set(op.componentes_adversarios) <= set(componentes.ADVERSARIO), op.id
    esc = SimpleNamespace(tipo_operacion="antiguerrilla", plan_operacion_json=None)
    plan = operaciones.plan_de(esc)
    assert plan["ejercito"]["rol"] == "principal" and plan["armada"]["modo"] == "individual"
    operaciones.fijar_plan(esc, {"armada": {"rol": "principal", "modo": "conjunto"}})
    nuevo = operaciones.plan_de(esc)
    assert nuevo["armada"]["rol"] == "principal" and nuevo["armada"]["modo"] == "conjunto"
    assert nuevo["armada"]["cometido"] == plan["armada"]["cometido"]  # lo que no se cambia queda
    assert nuevo["ejercito"] == plan["ejercito"]


def test_errores_del_plan():
    assert operaciones.errores_plan({"armada": {"rol": "principal", "modo": "individual", "cometido": "x"}}) == []
    assert operaciones.errores_plan({"marte": {"rol": "apoyo"}})
    assert operaciones.errores_plan({"armada": {"rol": "jefe"}})
    assert operaciones.errores_plan({"armada": {"modo": "solo"}})
    assert operaciones.errores_plan({"armada": {"cometido": "x" * 400}})
    assert operaciones.errores_plan({"armada": {"otro": 1}})
    assert operaciones.errores_plan([])


def test_api_componentes_operaciones_y_plan(api, db_session):
    prof, alfa, bravo = api("prof"), api("alfa"), api("bravo")
    r = prof.get("/api/componentes").json()
    assert [c["id"] for c in r["componentes"]] == list(componentes.ORDEN)
    assert [c["id"] for c in r["adversario"]] == list(componentes.ORDEN_ADVERSARIO)
    assert api().get("/api/componentes").status_code in (401, 403)
    ops = prof.get("/api/operaciones").json()
    assert {"orden_interno", "antiguerrilla", "ejercicio_conjunto"} <= {o["id"] for o in ops["operaciones"]}
    assert ops["mando"] == "Comandancia en Jefe"

    esc = prof.post("/api/plantillas/antiguerrilla_fanb")
    assert esc.status_code == 200, esc.text
    eid = esc.json()["id"]
    estado = prof.get(f"/api/escenarios/{eid}").json()
    assert estado["escenario"]["tipo_operacion"] == "antiguerrilla"
    azul = {u["componente"] for u in estado["unidades"] if u["bando"] == "azul"}
    rojo = {u["componente"] for u in estado["unidades"] if u["bando"] == "rojo"}
    assert azul == set(componentes.FANB) and rojo == {"irregular"}

    # la Comandancia en Jefe (bando azul) cambia un cometido; el bando rojo y el tipo no son suyos
    ids = {u["username"]: u["id"] for u in prof.get("/api/usuarios").json()}
    prof.put(f"/api/escenarios/{eid}/usuarios", json={"usuario_ids": [ids["alfa"], ids["bravo"]]})
    url = f"/api/escenarios/{eid}/operacion"
    assert bravo.put(url, json={"plan": {"armada": {"rol": "principal"}}}).status_code == 403
    assert alfa.put(url, json={"tipo": "orden_interno"}).status_code == 403
    r = alfa.put(url, json={"plan": {"armada": {"rol": "principal", "modo": "conjunto", "cometido": "Control del río"}}})
    assert r.status_code == 200, r.text
    assert r.json()["plan"]["armada"]["rol"] == "principal" and r.json()["plan"]["armada"]["cometido"] == "Control del río"
    assert alfa.put(url, json={"plan": {"armada": {"rol": "jefe"}}}).status_code == 400
    assert prof.put(url, json={"tipo": "inexistente"}).status_code == 400
    assert prof.put(url, json={}).status_code == 400
    # cambiar el tipo restablece el plan
    r = prof.put(url, json={"tipo": "orden_interno"})
    assert r.status_code == 200 and r.json()["plan"]["gnb"]["rol"] == "principal"


def test_api_no_deja_crear_unidades_de_un_bando_en_el_otro(api, db_session):
    prof = api("prof")
    eid = prof.post("/api/plantillas/demo_llanos").json()["id"]
    base = {"lat": 8.6, "lon": -70.6}
    mala = prof.post(f"/api/escenarios/{eid}/unidades", json={**base, "nombre": "Milicia roja", "bando": "rojo", "clase": "milicia"})
    assert mala.status_code == 400 and "FANB" in mala.json()["detail"]
    mala = prof.post(f"/api/escenarios/{eid}/unidades",
                     json={**base, "nombre": "Guerrilla azul", "bando": "azul", "clase": "columna_irregular"})
    assert mala.status_code == 400 and "adversario" in mala.json()["detail"]
    mala = prof.post(f"/api/escenarios/{eid}/unidades",
                     json={**base, "nombre": "Inf", "bando": "rojo", "clase": "infanteria", "componente": "ejercito"})
    assert mala.status_code == 400
    ok = prof.post(f"/api/escenarios/{eid}/unidades",
                   json={**base, "nombre": "Columna", "bando": "rojo", "clase": "columna_irregular", "componente": "irregular"})
    assert ok.status_code == 200, ok.text
    assert ok.json()["componente"] == "irregular"
