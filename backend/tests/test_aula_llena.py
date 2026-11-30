"""Lo encontrado en la clase simulada de las pruebas finales (un aula llena contra un servidor real): la vista que cada
rol recibe por WebSocket, el estado compartido entre los alumnos de un bando y los textos que no entran en su columna."""

import asyncio

from app import state
from app.models.aar import RegistroLogistico
from app.ws_manager import Conexion, ConnectionManager
from tests.test_orders import _escenario, _unidad


class _WsFalso:
    def __init__(self):
        self.recibido = []

    async def send_json(self, datos):
        self.recibido.append(datos)


def test_el_observador_no_recibe_la_copia_del_estado_armada_para_el_director(db_session, monkeypatch):
    esc = _escenario(db_session)
    _unidad(db_session, esc)
    db_session.commit()
    monkeypatch.setattr(state.asistente_mod, "sugerencias", lambda *a, **k: [{"texto": "solo para el director"}])
    m = ConnectionManager()
    director, observador = _WsFalso(), _WsFalso()
    m._conexiones[esc.id] = [Conexion(director, 1, "instructor"), Conexion(observador, 2, "observador")]
    asyncio.run(m.difundir_estado(db_session, esc))
    assert director.recibido[0]["asistente"] == [{"texto": "solo para el director"}]
    assert observador.recibido[0]["asistente"] == []
    for campo in state.CAMPOS_SOLO_INSTRUCTOR:
        assert campo not in observador.recibido[0]["escenario"]


def test_el_estado_se_reparte_entre_los_alumnos_del_bando_hasta_que_algo_cambia(db_session, monkeypatch):
    esc = _escenario(db_session)
    u = _unidad(db_session, esc, nombre="Original")
    db_session.commit()
    calculos = []
    original = state.estado_para
    monkeypatch.setattr(state, "estado_para", lambda *a, **k: calculos.append(a[2]) or original(*a, **k))
    primero = state.estado_compartido(db_session, esc, "azul")
    segundo = state.estado_compartido(db_session, esc, "azul")
    assert calculos == ["azul"]  # el segundo alumno recibe lo ya calculado
    assert segundo["unidades"] == primero["unidades"] and "ahora" in segundo
    state.estado_compartido(db_session, esc, "rojo")
    assert calculos == ["azul", "rojo"]  # cada bando tiene el suyo
    u.nombre = "Renombrada"
    db_session.commit()  # cualquier cambio guardado invalida lo compartido
    tercero = state.estado_compartido(db_session, esc, "azul")
    assert calculos == ["azul", "rojo", "azul"]
    assert [x["nombre"] for x in tercero["unidades"]] == ["Renombrada"]


def test_la_causa_logistica_mas_larga_entra_en_su_columna():
    largo = RegistroLogistico.__table__.c.causa.type.length
    for causa in ("reabastecimiento en vuelo", "reabastecimiento en el mar"):
        assert len(causa) <= largo


def test_duplicar_conserva_la_doctrina_el_trafico_y_los_aviones_en_su_base(api):
    """La copia del tutorial perdia la doctrina (armas antiaereas «restringidas» pasaban a «libres» y la defensa azul
    derribaba aviones comerciales), el trafico civil (quedaba como unidades quietas), la carga de la logistica y los
    aviones estacionados en su base."""
    prof = api("prof")
    esc = prof.post("/api/plantillas/tutorial_condor").json()
    base = f"/api/escenarios/{esc['id']}"
    prof.post(f"{base}/reloj", json={"estado": "activo", "velocidad": 1})
    prof.post(f"{base}/avanzar_turno?n=1")
    original = prof.get(base).json()
    copia = prof.post(f"{base}/duplicar").json()
    dup = prof.get(f"/api/escenarios/{copia['id']}").json()

    assert dup["doctrina"]["azul"]["valores"]["armas_aire"] == "restringido"
    def civil(u):
        return u["bando"] == "neutral"
    assert not [u for u in dup["unidades"] if civil(u)]  # el motor lo genera de nuevo con su configuracion
    from app.engine import catalogo
    propias = [u for u in dup["unidades"] if not civil(u)]
    assert all(catalogo.obtener(u["clase"], u["tipo"]).carga_max == u["carga"] for u in propias)
    en_base = lambda est: sorted(u["nombre"] for u in est["unidades"] if u.get("en_tierra"))  # noqa: E731
    assert en_base(dup) and set(en_base(dup)) <= {u["nombre"] for u in original["unidades"]}
    assert dup["escenario"]["turno_actual"] == 1 and dup["escenario"]["sim_segundos"] == 0


def test_la_documentacion_de_la_api_no_se_publica(api):
    """Sin sesion se podia leer el mapa completo de la API (/docs y /openapi.json)."""
    anonimo = api()
    for ruta in ("/docs", "/redoc", "/openapi.json"):
        assert anonimo.get(ruta).status_code == 404


def test_las_copias_se_numeran(api):
    from tests.test_api import _preparar
    prof, base, *_ = _preparar(api)
    nombres = [prof.post(f"{base}/duplicar").json()["nombre"] for _ in range(3)]
    raiz = prof.get(base).json()["escenario"]["nombre"]
    assert nombres == [f"{raiz} (copia)", f"{raiz} (copia 2)", f"{raiz} (copia 3)"]
    copia = prof.post(f"/api/escenarios/{prof.get('/api/escenarios').json()[0]['id']}/duplicar").json()
    assert copia["nombre"] == f"{raiz} (copia 4)"  # la copia de una copia no acumula "(copia) (copia)"


def test_duplicar_despues_de_jugar_copia_los_aviones_del_comienzo(api, db_engine):
    from sqlalchemy.orm import sessionmaker

    from app.models.unidad import Unidad
    from tests.test_api import _preparar
    prof, base, *_ = _preparar(api)
    caza = prof.post(f"{base}/unidades", json=dict(nombre="Halcon", bando="azul", modelo="f16", aeronaves=4, lat=0.2,
                                                   lon=0.2)).json()
    prof.post(f"{base}/avanzar_turno")  # queda la instantanea del comienzo
    with sessionmaker(bind=db_engine)() as db:  # perdio dos aviones durante la partida
        db.get(Unidad, caza["id"]).aeronaves = 2
        db.commit()
    copia = prof.post(f"{base}/duplicar").json()
    halcon = next(u for u in prof.get(f"/api/escenarios/{copia['id']}").json()["unidades"] if u["nombre"] == "Halcon")
    assert halcon["aeronaves"] == 4


def test_la_orden_de_un_alumno_llega_al_instante_a_su_bando_y_al_resto_con_el_reloj(db_session):
    """Recalcular la vista de todos con cada orden saturaba el servidor con un aula llena y un ejercicio grande: al
    instante va solo al bando que actuo; a los demas, con la proxima vuelta del reloj (menos de 2 s)."""
    from types import SimpleNamespace

    from app import reloj

    esc = _escenario(db_session)
    _unidad(db_session, esc)
    db_session.commit()
    m = ConnectionManager()
    azul, rojo, director = _WsFalso(), _WsFalso(), _WsFalso()
    m._conexiones[esc.id] = [Conexion(azul, 1, "azul"), Conexion(rojo, 2, "rojo"), Conexion(director, 3, "instructor")]
    reloj._pendiente.discard(esc.id)
    async def accion(rol):
        await m.difundir_tras_accion(db_session, esc, SimpleNamespace(rol=rol))

    asyncio.run(accion("azul"))
    assert len(azul.recibido) == 1 and rojo.recibido == [] and director.recibido == []
    assert esc.id in reloj._pendiente  # el reloj se lo manda a los demas
    asyncio.run(accion("instructor"))
    assert len(azul.recibido) == 2 and len(rojo.recibido) == 1 and len(director.recibido) == 1


def test_quien_solo_mira_recibe_el_ultimo_estado_hasta_que_alguien_escribe(db_session, monkeypatch):
    """Con un ejercicio grande el reloj guarda cada segundo y cada refresco recalculaba todo el mapa: quien solo mira
    recibe el ultimo estado armado (si es reciente) hasta que alguien escriba algo."""
    esc = _escenario(db_session)
    u = _unidad(db_session, esc, nombre="Original")
    db_session.commit()
    calculos = []
    original = state.estado_para
    monkeypatch.setattr(state, "estado_para", lambda *a, **k: calculos.append(1) or original(*a, **k))
    state.estado_compartido(db_session, esc, "azul", tolerancia_s=5)
    u.lat += 0.01
    db_session.commit()  # el reloj guardo (no es una escritura de un usuario)
    state.estado_compartido(db_session, esc, "azul", tolerancia_s=5)
    assert len(calculos) == 1  # se reuso
    state.estado_compartido(db_session, esc, "azul")  # sin tolerancia (el reenvio del reloj): se recalcula
    assert len(calculos) == 2
    u.lat += 0.01
    db_session.commit()
    state.hubo_escritura()  # una orden, un mensaje...
    state.estado_compartido(db_session, esc, "azul", tolerancia_s=5)
    assert len(calculos) == 3


def test_el_reenvio_del_estado_completo_se_espacia_si_armarlo_cuesta():
    from app import reloj

    reloj._costo_estado.pop(999, None)
    assert reloj.intervalo_estado(999) == reloj.ESTADO_MIN_S
    reloj._costo_estado[999] = 0.2  # barato: cada 2 s como siempre
    assert reloj.intervalo_estado(999) == reloj.ESTADO_MIN_S
    reloj._costo_estado[999] = 1.5  # caro (cientos de unidades): a lo sumo un cuarto del tiempo armando estados
    assert reloj.intervalo_estado(999) == 6.0
    reloj._costo_estado.pop(999)
