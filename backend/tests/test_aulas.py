"""Cada componente trabaja como un aula: un Estado Mayor completo (Comandante, JEM, A-1…C-E) que conduce solo las
unidades de su componente; el aula del Estado Mayor Conjunto (Comandancia en Jefe) conduce todo el bando y decide el
tipo de operación, el rol y el modo de cada componente (engine/componentes.py, auth.exigir_funcion)."""

from types import SimpleNamespace

from app.engine import componentes
from tests.test_api import _preparar


def _alumno(prof, nombre, rol="azul", puesto="comandante", componente=""):
    r = prof.post("/api/usuarios", json={"username": nombre, "password": "clave-segura-1", "rol": rol, "puesto": puesto,
                                         "componente": componente})
    assert r.status_code == 200, r.text
    return r.json()


def _mover(cliente, base, unidad):
    return cliente.post(f"{base}/ordenes", json={"unidad_id": unidad["id"], "tipo": "mover", "waypoints": [[0.31, 0.31]]})


def test_error_de_aula_logica_pura():
    fragata = SimpleNamespace(nombre="F-21", bando="azul", clase="fragata", tipo="naval", componente="")
    armada = SimpleNamespace(rol="azul", componente="armada")
    ejercito = SimpleNamespace(rol="azul", componente="ejercito")
    conjunto = SimpleNamespace(rol="azul", componente="")
    assert componentes.error_de_aula(armada, fragata) is None
    assert componentes.error_de_aula(conjunto, fragata) is None
    motivo = componentes.error_de_aula(ejercito, fragata)
    assert "ARB" in motivo and "(EB)" in motivo
    assert componentes.error_de_aula(ejercito, None) is None
    assert componentes.nombre_aula("", "azul").startswith("Estado Mayor Conjunto")
    assert componentes.nombre_aula("irregular", "rojo").endswith("(FIR)")


def test_el_aula_se_valida_por_bando_y_se_conserva_o_se_pierde_al_cambiar_de_rol(api):
    prof = api("prof")
    assert _alumno(prof, "arb.cmdte", componente="armada")["componente"] == "armada"
    mala = prof.post("/api/usuarios", json={"username": "x.rojo", "password": "clave-segura-1", "rol": "rojo",
                                            "componente": "armada"})
    assert mala.status_code == 400
    # un instructor u observador no pertenece a ningun aula
    assert _alumno(prof, "obs2", rol="observador", componente="armada")["componente"] == ""
    uid = prof.get("/api/usuarios").json()
    uid = next(u["id"] for u in uid if u["username"] == "arb.cmdte")
    assert prof.patch(f"/api/usuarios/{uid}", json={"componente": "codai"}).json()["componente"] == "codai"
    assert prof.patch(f"/api/usuarios/{uid}", json={"componente": "inexistente"}).status_code == 400
    # pasa al bando rojo: el CODAI no existe alli y vuelve al mando conjunto del adversario
    assert prof.patch(f"/api/usuarios/{uid}", json={"rol": "rojo"}).json()["componente"] == ""
    assert prof.patch(f"/api/usuarios/{uid}", json={"componente": "irregular"}).json()["componente"] == "irregular"
    assert api("arb.cmdte").get("/api/auth/yo").json()["componente"] == "irregular"


def test_cada_aula_ordena_solo_las_unidades_de_su_componente_con_los_puestos_del_tiem(api):
    prof = api("prof")
    for nombre, puesto, comp in (("eb.cmdte", "comandante", "ejercito"), ("eb.a3", "a3", "ejercito"),
                                 ("eb.a4", "a4", "ejercito"), ("arb.a3", "a3", "armada")):
        _alumno(prof, nombre, puesto=puesto, componente=comp)
    prof, base, a, _, _ = _preparar(api)  # "A" es infanteria del Ejercito; los alumnos quedan asignados
    # infanteria de marina: la clase es de tierra, pero el escenario la asigna a la Armada
    r = prof.post(f"{base}/unidades", json={"nombre": "1er Btn IM", "bando": "azul", "tipo": "terrestre",
                                           "clase": "infanteria", "componente": "armada", "lat": 0.01, "lon": 0.01})
    assert r.status_code == 200, r.text
    im = r.json()
    estado = {u["id"]: u for u in prof.get(base).json()["unidades"]}
    assert estado[im["id"]]["componente"] == "armada" and estado[a["id"]]["componente"] == "ejercito"

    assert _mover(api("eb.a3"), base, a).status_code == 200          # A-3 del Ejercito: maniobra de su componente
    assert _mover(api("eb.cmdte"), base, a).status_code == 200        # Comandante del Ejercito: todo lo del Ejercito
    r = _mover(api("eb.a3"), base, im)                              # ... pero no la infanteria de marina
    assert r.status_code == 403 and "ARB" in r.json()["detail"]
    assert _mover(api("eb.cmdte"), base, im).status_code == 403
    assert _mover(api("arb.a3"), base, im).status_code == 200       # el A-3 de la Armada si
    assert _mover(api("arb.a3"), base, a).status_code == 403
    # dentro del aula sigue mandando el puesto: el A-4 no conduce la maniobra de la infanteria
    assert _mover(api("eb.a4"), base, a).status_code == 403
    # el aula del Estado Mayor Conjunto (alfa: Comandante sin componente) conduce todo el bando
    assert _mover(api("alfa"), base, im).status_code == 200
    assert _mover(api("alfa"), base, a).status_code == 200


def test_la_comandancia_en_jefe_decide_el_plan_y_cada_aula_precisa_su_cometido(api):
    prof = api("prof")
    _alumno(prof, "arb.cmdte", componente="armada")
    _alumno(prof, "arb.a3", puesto="a3", componente="armada")
    eid = prof.post("/api/plantillas/antiguerrilla_fanb").json()["id"]
    ids = {u["username"]: u["id"] for u in prof.get("/api/usuarios").json()}
    prof.put(f"/api/escenarios/{eid}/usuarios", json={"usuario_ids": [ids["alfa"], ids["arb.cmdte"], ids["arb.a3"]]})
    url = f"/api/escenarios/{eid}/operacion"
    cmdte = api("arb.cmdte")

    r = cmdte.put(url, json={"plan": {"armada": {"cometido": "Control fluvial del Arauca"}}})
    assert r.status_code == 200, r.text
    assert r.json()["plan"]["armada"]["cometido"] == "Control fluvial del Arauca"
    eventos = prof.get(f"/api/escenarios/{eid}").json().get("eventos", [])
    assert any("Estado Mayor de ARB precisó su cometido" in e["descripcion"] for e in eventos)
    # el rol, el modo, otro componente y el tipo de operacion son de la Comandancia en Jefe
    assert cmdte.put(url, json={"plan": {"armada": {"rol": "principal"}}}).status_code == 403
    assert cmdte.put(url, json={"plan": {"armada": {"cometido": "x", "modo": "conjunto"}}}).status_code == 403
    assert cmdte.put(url, json={"plan": {"gnb": {"cometido": "x"}}}).status_code == 403
    assert cmdte.put(url, json={"tipo": "orden_interno"}).status_code == 403
    # el A-3 del aula no fija el cometido (lo precisan su Comandante o su JEM)
    assert api("arb.a3").put(url, json={"plan": {"armada": {"cometido": "y"}}}).status_code == 403
    # la doctrina del bando tambien es de la Comandancia en Jefe
    assert cmdte.put(f"/api/escenarios/{eid}/doctrina/azul", json={"armas_aire": "libre"}).status_code == 403
    assert api("alfa").put(url, json={"plan": {"armada": {"rol": "principal"}}}).status_code == 200
