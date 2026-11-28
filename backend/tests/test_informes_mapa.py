"""Informes del mapa: solo los que tienen vencimiento (inyectados por el director, evaluaciones de daño, rescates).
Los avisos del motor en tiempo real llevan posicion pero no son informes y no se amontonan en el mapa."""

from sqlalchemy.orm import sessionmaker

from app.models.evento import Evento
from tests.test_api import _preparar


def test_el_mapa_muestra_los_informes_inyectados_y_no_los_avisos_del_motor(api):
    prof, base, *_ = _preparar(api)
    esc_id = int(base.rsplit("/", 1)[1])
    r = prof.post(f"{base}/eventos", json={"tipo": "inteligencia", "descripcion": "Columna blindada vista",
                                           "bando_destino": "azul", "lat": 0.1, "lon": 0.1, "fuente": "Patrulla"})
    assert r.status_code == 200, r.text
    with sessionmaker(bind=api.engine)() as db:  # un aviso de combate del motor: con lugar, sin vencimiento
        db.add(Evento(escenario_id=esc_id, turno=1, tipo="combate", bando_destino="azul", lat=0.2, lon=0.2,
                      descripcion="[08:00] Caza azul atacó a Caza rojo."))
        db.commit()
    informes = api("alfa").get(base).json()["informes"]
    assert [i["fuente"] for i in informes] == ["Patrulla"]
