"""Las unidades de tierra no empiezan en un lago ni en el mar: Terreno.lugar_valido las lleva a la orilla mas cercana
(al crear un escenario desde una plantilla), y las plantillas del sistema no traen ninguna en el agua."""
import math

from app.engine import catalogo, plantillas
from app.models.unidad import Unidad
from app.terreno import get_terreno
from tests.conftest import TerrenoFalso


def lago(lat, lon):  # un lago redondo de 5 km de radio centrado en (10, -67)
    return "agua" if math.hypot((lat - 10) * 111.32, (lon + 67) * 111.32) < 5 else "llano"


def test_lugar_valido_saca_del_lago_a_la_orilla_mas_cercana():
    t = TerrenoFalso(lago)
    lat, lon = t.lugar_valido("terrestre", 10.0, -66.97)  # a 3,3 km del centro: la orilla este esta a 1,7 km
    assert t.clase(lat, lon) == "llano"
    assert lon > -66.97 and abs(lat - 10.0) < 0.01, "va hacia la orilla mas cercana (al este)"
    distancia = math.hypot((lat - 10) * 111.32, (lon + 67) * 111.32)
    assert 5.0 <= distancia <= 6.0, "queda en la orilla, con un margen y no mucho mas lejos"


def test_lugar_valido_no_mueve_lo_que_esta_bien():
    t = TerrenoFalso(lago)
    assert t.lugar_valido("terrestre", 10.2, -67.0) == (10.2, -67.0)  # en tierra
    assert t.lugar_valido("naval", 10.0, -67.0) == (10.0, -67.0)  # buque en el lago
    assert t.lugar_valido("aerea", 10.0, -67.0) == (10.0, -67.0)  # aeronave sobre el agua


def test_crear_desde_plantilla_pone_en_tierra_a_las_unidades_terrestres(db_session, monkeypatch):
    p = plantillas.Plantilla(
        id="prueba_lago", nombre="Lago", descripcion="", unidades=(
            plantillas.UnidadPlantilla("Convoy en el lago", "azul", "transporte", 10.0, -66.97),
            plantillas.UnidadPlantilla("Lancha", "azul", "patrullero", 10.0, -67.0),
        ))
    monkeypatch.setattr(plantillas, "obtener", lambda _id: p)
    monkeypatch.setattr(plantillas, "get_terreno", lambda: TerrenoFalso(lago))
    esc = plantillas.crear_desde_plantilla(db_session, "prueba_lago")
    por_nombre = {u.nombre: u for u in db_session.query(Unidad).filter(Unidad.escenario_id == esc.id)}
    convoy, lancha = por_nombre["Convoy en el lago"], por_nombre["Lancha"]
    assert lago(convoy.lat, convoy.lon) == "llano"
    assert (lancha.lat, lancha.lon) == (10.0, -67.0)


def test_ninguna_plantilla_del_sistema_tiene_unidades_de_tierra_en_el_agua():
    t = get_terreno()
    if not t.disponible:
        return
    en_agua = []
    for pid, p in plantillas.todas().items():
        for u in p.unidades:
            c = catalogo.CLASES[u.clase]
            if c.id != "puente" and not t.ubicacion_valida(c.tipo, u.lat, u.lon) and c.tipo in ("terrestre", "base"):
                en_agua.append(f"{pid}: {u.nombre} ({u.lat}, {u.lon})")
    assert not en_agua, en_agua
