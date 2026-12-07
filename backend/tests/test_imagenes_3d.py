"""Imagenes de la ficha dibujadas desde los modelos 3D (tools/sprites3d/fichas.py y catalogo.aplicar_imagenes_3d)."""

import importlib.util
import json
from pathlib import Path

import pytest

from app.engine import catalogo

RAIZ = Path(__file__).resolve().parents[2]
FOTOS = RAIZ / "frontend" / "static" / "fotos"


@pytest.fixture
def herramienta():
    spec = importlib.util.spec_from_file_location("fichas3d", RAIZ / "tools" / "sprites3d" / "fichas.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture
def catalogo_limpio(monkeypatch):
    monkeypatch.setattr(catalogo, "MODELOS", dict(catalogo.MODELOS))
    return catalogo


def _entrada(foto, **extra):
    return {"foto": foto, "modelo3d": "mig29", "obra": "MiG-29", "autor": "Fulano", "licencia": "CC BY 4.0",
            "url_licencia": "https://creativecommons.org/licenses/by/4.0/",
            "pagina": "https://sketchfab.com/3d-models/abc", "plataforma": "Sketchfab", **extra}


def test_aplica_la_imagen_con_credito_de_modelo_3d_e_ignora_lo_invalido(tmp_path, catalogo_limpio):
    (tmp_path / "fotos").mkdir()
    (tmp_path / "fotos" / "3d_mig29.jpg").write_bytes(b"jpg")
    manifiesto = tmp_path / "imagenes3d.json"
    manifiesto.write_text(json.dumps({"modelos": {
        "mig29": _entrada("/static/fotos/3d_mig29.jpg"),
        "su25": _entrada("/static/fotos/3d_no_existe.jpg"),
        "mig99": _entrada("/static/fotos/3d_mig29.jpg"),
        "a10": {"foto": "/static/fotos/3d_mig29.jpg"},
    }}), encoding="utf-8")
    antes = catalogo.MODELOS["su25"].foto
    velocidad = catalogo.MODELOS["mig29"].velocidad_kmh

    assert catalogo.aplicar_imagenes_3d(manifiesto, tmp_path) == ["mig29"]
    mig = catalogo.MODELOS["mig29"]
    assert mig.foto == "/static/fotos/3d_mig29.jpg" and mig.velocidad_kmh == velocidad
    assert mig.credito["tipo"] == "modelo3d" and mig.credito["plataforma"] == "Sketchfab"
    assert mig.credito["autor"] == "Fulano" and mig.credito["licencia"] == "CC BY 4.0"
    assert catalogo.MODELOS["su25"].foto == antes


def test_sin_manifiesto_no_cambia_nada(tmp_path, catalogo_limpio):
    assert catalogo.aplicar_imagenes_3d(tmp_path / "no.json", tmp_path) == []


def test_el_manifiesto_del_repositorio_es_valido_y_sin_fotos_huerfanas(herramienta):
    """Cada imagen existe y se aplica; el modelo ya no tiene foto de Wikimedia (ni archivo ni entrada) y todas las
    imagenes 3D de la carpeta estan en uso."""
    ruta = catalogo.RUTA_IMAGENES_3D
    if not ruta.is_file():
        pytest.skip("todavia no hay imagenes de los modelos 3D")
    entradas = json.loads(ruta.read_text(encoding="utf-8"))["modelos"]
    modelos3d = herramienta.leer_modelos()
    todas = json.loads(catalogo.RUTA_REFERENCIAS.read_text(encoding="utf-8"))
    referencias = todas["modelos"]
    # una foto de Wikimedia que sigue usando otra entrada (p. ej. la de una clase) se queda
    compartidas = {Path(e["foto"]).name for sec in todas.values() if isinstance(sec, dict)
                   for e in sec.values() if isinstance(e, dict) and "foto" in e}
    for id_, e in entradas.items():
        assert catalogo._referencia_valida(e, id_, catalogo.RUTA_FOTOS), id_
        assert catalogo.MODELOS[id_].foto == e["foto"] and catalogo.MODELOS[id_].credito["tipo"] == "modelo3d", id_
        m = modelos3d[e["modelo3d"]]
        assert (e["autor"], e["licencia"]) == (m["autor"], m["licencia"]) and e["pagina"] in m["origen"], id_
        assert e["plataforma"] in ("Sketchfab", "Thingiverse"), id_
        assert id_ not in referencias, f"{id_}: sigue con foto de Wikimedia"
        assert f"ref_{id_}.jpg" in compartidas or not (FOTOS / f"ref_{id_}.jpg").exists(), f"{id_}: quedo su foto"
    en_uso = {Path(e["foto"]).name for e in entradas.values()}
    assert {p.name for p in FOTOS.glob("3d_*.jpg")} == en_uso
    creditos = (FOTOS / "CREDITOS.md").read_text(encoding="utf-8")
    assert all(f"`{nombre}`" in creditos for nombre in en_uso)
    assert not (FOTOS / "f16.jpg").exists() and not (FOTOS / "su30.jpg").exists()


def test_modelos_del_catalogo_y_los_parecidos_conservan_su_foto(herramienta):
    dest = herramienta.destinos(herramienta.leer_modelos(), catalogo)
    ids = {i for lista in dest.values() for i in lista}
    assert ids <= set(catalogo.MODELOS)
    # aeronaves, buques, vehiculos y misiles con su propio modelo 3D
    tipos = {catalogo.CLASES[catalogo.MODELOS[i].clase].tipo for i in ids}
    assert {"aerea", "naval", "terrestre"} <= tipos
    assert dest["kuznetsov"] == ["kuznetsov"] and dest["t90a"] == ["t90a"] and dest["brahmos"] == ["brahmos"]
    # los modelos de impresion 3D sin pintura (y los que no son un modelo del catalogo) quedan con su foto
    assert not {"bmp3", "ural4320", "nimitz", "ddg51", "ffg7", "2s19"} & set(dest)
    assert not {"buk_m2e", "tiuna", "contenedores_feeder", "petrolero_aframax", "atunero"} & ids
    # los modelos 3D sin modelo del catalogo con su id van al modelo que es ese mismo avion
    assert dest["c130"] == ["c130h"] and dest["harop"] == ["merodeadora"]
    # los de la familia que solo se parecen conservan su foto
    assert not {"su35", "su27", "fa18ef", "caza_embarcado", "f35b", "c130j"} & ids
    for id3d, lista in herramienta.MISMO_AVION.items():
        assert all(i in catalogo.MODELOS for i in lista), id3d
    assert not set(herramienta.SIN_IMAGEN) & set(dest)


def test_credito_y_origen_del_modelo(herramienta):
    c = herramienta.credito({"modelo": "C130", "autor": "X", "licencia": "CC BY 4.0",
                             "origen": "https://sketchfab.com/3d-models/abc (descarga: otro sitio)"})
    assert c == {"obra": "C130", "autor": "X", "licencia": "CC BY 4.0",
                 "url_licencia": "https://creativecommons.org/licenses/by/4.0/",
                 "pagina": "https://sketchfab.com/3d-models/abc", "plataforma": "Sketchfab"}
    c = herramienta.credito({"modelo": "K8", "autor": "Y", "licencia": "CC0",
                             "origen": "https://www.thingiverse.com/thing:1 (copia: https://archive.org/x)"})
    assert c["plataforma"] == "Thingiverse" and c["url_licencia"].endswith("/zero/1.0/")


def test_no_se_borra_una_foto_que_otra_entrada_sigue_usando(herramienta, tmp_path):
    """La foto de un modelo que pasa a la imagen 3D se queda si una clase la usa (zu23_2 y su clase)."""
    import types
    fotos = types.SimpleNamespace(FOTOS=tmp_path / "f", ORIGINALES=tmp_path / "o")
    for d in (fotos.FOTOS, fotos.ORIGINALES):
        d.mkdir()
        (d / "ref_a.jpg").write_bytes(b"x")
        (d / "ref_b.jpg").write_bytes(b"x")
    m = {"modelos": {"a": {"foto": "/static/fotos/ref_a.jpg"}, "b": {"foto": "/static/fotos/ref_b.jpg"}},
         "clases": {"c": {"foto": "/static/fotos/ref_a.jpg"}}}
    guardado = {}
    fotos.leer_manifiesto = lambda: m
    fotos.escribir_manifiesto = lambda x: guardado.update(x)
    fotos.escribir_creditos = lambda x: None
    assert sorted(herramienta.quitar_fotos_reemplazadas({"a": {}, "b": {}}, fotos)) == ["a", "b"]
    assert (fotos.FOTOS / "ref_a.jpg").exists() and (fotos.ORIGINALES / "ref_a.jpg").exists()
    assert not (fotos.FOTOS / "ref_b.jpg").exists() and not (fotos.ORIGINALES / "ref_b.jpg").exists()
    assert guardado["modelos"] == {} and "c" in guardado["clases"]


def test_partes_del_modelo_prefieren_la_copia_libre(herramienta, tmp_path):
    (tmp_path / "f16").mkdir()
    (tmp_path / "f16" / "0_viejo.glb").write_bytes(b"")
    (tmp_path / "f16_cc").mkdir()
    (tmp_path / "f16_cc" / "0_libre.glb").write_bytes(b"")
    (tmp_path / "mq9").mkdir()
    for n in ("1_ala.stl", "0_fuselaje.stl", "nota.txt"):
        (tmp_path / "mq9" / n).write_bytes(b"")
    assert [p.name for p in herramienta.partes_del_modelo("f16", tmp_path)] == ["0_libre.glb"]
    assert [p.name for p in herramienta.partes_del_modelo("mq9", tmp_path)] == ["0_fuselaje.stl", "1_ala.stl"]
    assert herramienta.partes_del_modelo("nada", tmp_path) == []
