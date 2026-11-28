"""Informe posterior en Word con el formato DIDA (app/informe_docx.py, GET /aar.docx)."""

import io
import zipfile
from xml.dom import minidom

from tests.test_api import _preparar


def test_el_informe_en_word_tiene_el_formato_dida_y_xml_valido(api):
    prof, base, a, r1, _ = _preparar(api)
    r = prof.get(f"{base}/aar.docx")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.wordprocessingml")
    assert 'filename="Informe_DIDA_ejercicio_' in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    for parte in ("[Content_Types].xml", "word/document.xml", "word/header1.xml", "word/footer1.xml", "word/styles.xml"):
        minidom.parseString(z.read(parte))  # XML bien formado (Word no abre uno roto)
    doc = z.read("word/document.xml").decode("utf-8")
    enc = z.read("word/header1.xml").decode("utf-8")
    pie = z.read("word/footer1.xml").decode("utf-8")
    assert "INFORME POSTERIOR AL EJERCICIO" in doc and "RESUMEN POR BANDO" in doc and "Director del ejercicio" in doc
    assert "División de Ingeniería y Desarrollo Aeroespacial" in enc and "Aviación Militar Bolivariana" in enc
    assert "FORMA DIDA" in pie and "NUMPAGES" in pie and "EL INFINITO ES EL LÍMITE" in pie
    assert z.read("word/media/escudo.png")[:4] == b"\x89PNG"


def test_un_alumno_no_baja_el_informe_antes_de_terminar(api):
    _, base, *_ = _preparar(api)
    alumno = api("alfa")
    assert alumno.get(f"{base}/aar.docx").status_code == 403
