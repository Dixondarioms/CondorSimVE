"""Perfil de la instalacion: el Cóndor de siempre o CondorVeOperaciones (app/perfil.py)."""

from pathlib import Path

from app import perfil

INDEX = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


def test_sin_perfil_es_el_condor_de_siempre(monkeypatch, api):
    monkeypatch.delenv("CONDOR_PERFIL", raising=False)
    monkeypatch.delenv("CONDOR_NOMBRE", raising=False)
    assert not perfil.operaciones() and perfil.nombre() == "Cóndor"
    html = INDEX.read_text(encoding="utf-8")
    assert perfil.pagina_inicio(html) == html
    assert api().get("/api/perfil").json()["perfil"] == "entrenamiento"


def test_el_perfil_de_operaciones_cambia_nombre_y_oculta_lo_de_aula(monkeypatch, api):
    monkeypatch.setenv("CONDOR_PERFIL", "operaciones")
    monkeypatch.delenv("CONDOR_NOMBRE", raising=False)
    html = INDEX.read_text(encoding="utf-8")
    for viejo, _ in perfil.reemplazos():
        assert viejo in html, f"index.html ya no tiene: {viejo}"  # si cambia la pagina, actualizar perfil.reemplazos
    nuevo = perfil.pagina_inicio(html)
    assert '<html lang="es" class="perfil-operaciones">' in nuevo
    assert "<title>CondorVeOperaciones · Planificación y prueba de planes de operaciones</title>" in nuevo
    assert "Alumno" not in nuevo.split("<body>")[1].split("<script")[0].replace("solo-alumno", "")
    c = api()
    assert c.get("/api/perfil").json() == {"perfil": "operaciones", "nombre": "CondorVeOperaciones",
                                           "descripcion": "Planificación y prueba de planes de operaciones"}
    inicio = c.get("/")
    assert "perfil-operaciones" in inicio.text
    # se revalida igual que la pagina del Cóndor: no-cache + ETag, y 304 si no cambio
    assert inicio.headers["cache-control"] == "no-cache" and inicio.headers.get("etag")
    assert c.get("/", headers={"If-None-Match": inicio.headers["etag"]}).status_code == 304
    # lo de aula queda marcado para ocultarlo
    for id_ in ("btn-banco", "btn-primeros-pasos", "sec-evaluacion", "rp-rubrica", "rp-diapositivas"):
        etiqueta = html.split(f'id="{id_}"')[0].rsplit("<", 1)[1] + html.split(f'id="{id_}"')[1].split(">")[0]
        assert "solo-aula" in etiqueta, id_
