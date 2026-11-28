"""Informe posterior al ejercicio en Word (.docx) con el formato institucional de la DIDA.

Membrete (escudo de la DIDA; Fuerza Armada Nacional Bolivariana, Gobierno Bolivariano de Venezuela, Aviación Militar
Bolivariana, División de Ingeniería y Desarrollo Aeroespacial), Arial 12 justificada, títulos numerados, tablas con
cabecera sombreada y pie «FORMA DIDA · Página X de Y» con la dirección de la División y el lema. Para el legajo del
alumno: datos del ejercicio, resumen por bando, objetivos, pérdidas y gastos, esfuerzo aéreo y mantenimiento,
evaluación por bando y por alumno, daño colateral, fuego amigo, hechos principales por hora y firmas.

Se arma a mano (WordprocessingML dentro de un ZIP): no hace falta ninguna biblioteca. Word lo abre y lo guarda como PDF.
"""

from __future__ import annotations

import io
import zipfile
from datetime import datetime
from pathlib import Path

ESCUDO = Path(__file__).resolve().parents[2] / "frontend" / "static" / "img" / "dida_logo_redondo.png"
MEMBRETE = ("Fuerza Armada Nacional Bolivariana", "Gobierno Bolivariano de Venezuela", "Aviación Militar Bolivariana",
            "División de Ingeniería y Desarrollo Aeroespacial")
PIE = ("División de Ingeniería y Desarrollo Aeroespacial (DIDA). Base Aérea Escuela «Mariscal Sucre». "
       "Municipio Girardot, Boca de Río, Edo. Aragua.")
LEMA = "EL INFINITO ES EL LÍMITE"
SOMBRA = "D9E2F3"
BANDO = {"azul": "Azul", "rojo": "Rojo"}
TIPOS_HECHO = ("combate", "lanzamiento", "colateral", "fuego_amigo", "direccion", "perdida")
MAX_HECHOS_HORA = 10

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
DML = ('xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
       'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
       'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')


def _x(t) -> str:
    return (str(t if t is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _run(t, b=False, i=False, sz=24, color=None) -> str:
    rpr = ('<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>' + ("<w:b/><w:bCs/>" if b else "")
           + ("<w:i/><w:iCs/>" if i else "") + (f'<w:color w:val="{color}"/>' if color else "")
           + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
    return f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{_x(t)}</w:t></w:r>'


def _p(contenido: str, jc="both", antes=0, despues=120, sangria=False, juntos=False, salto=False) -> str:
    ppr = (("<w:keepNext/>" if juntos else "") + ("<w:pageBreakBefore/>" if salto else "")
           + f'<w:spacing w:before="{antes}" w:after="{despues}" w:line="276" w:lineRule="auto"/>'
           + ('<w:ind w:firstLine="567"/>' if sangria else "") + f'<w:jc w:val="{jc}"/>')
    return f"<w:p><w:pPr>{ppr}</w:pPr>{contenido}</w:p>"


def parrafo(texto: str, **kw) -> str:
    return _p(_run(texto), sangria=True, **kw)


def titulo(num: str, texto: str) -> str:
    return _p(_run(f"{num}.  {texto.upper()}", b=True), jc="left", antes=240, despues=120, juntos=True)


def subtitulo(texto: str) -> str:
    return _p(_run(texto, b=True), jc="left", antes=120, despues=80, juntos=True)


def tabla(cabecera: list[str], filas: list[list], anchos: list[int] | None = None, num: tuple[int, ...] = ()) -> str:
    """Tabla con bordes, cabecera sombreada que se repite en cada pagina y filas que no se parten."""
    n = len(cabecera)
    anchos = anchos or [9360 // n] * n
    grilla = "".join(f'<w:gridCol w:w="{a}"/>' for a in anchos)

    def celda(t, a, cab=False, derecha=False) -> str:
        tcpr = f'<w:tcW w:w="{a}" w:type="dxa"/>' + (f'<w:shd w:val="clear" w:color="auto" w:fill="{SOMBRA}"/>' if cab else "")
        jc = "center" if cab else ("right" if derecha else "left")
        return (f"<w:tc><w:tcPr>{tcpr}</w:tcPr>"
                + _p(_run(t, b=cab, sz=18), jc=jc, despues=0) + "</w:tc>")

    filas_xml = ['<w:tr><w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>'
                 + "".join(celda(c, a, cab=True) for c, a in zip(cabecera, anchos)) + "</w:tr>"]
    for f in filas:
        filas_xml.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>"
                         + "".join(celda(c, a, derecha=i in num) for i, (c, a) in enumerate(zip(f, anchos))) + "</w:tr>")
    borde = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
    bordes = "".join(borde.format(x) for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
    tblpr = (f'<w:tblW w:w="{sum(anchos)}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{bordes}</w:tblBorders>'
             '<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>')
    return f"<w:tbl><w:tblPr>{tblpr}</w:tblPr><w:tblGrid>{grilla}</w:tblGrid>{''.join(filas_xml)}</w:tbl>" + _p("", despues=60)


def _imagen(rid: str, cx: int, cy: int, nombre="Escudo DIDA") -> str:
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="1" name="{nombre}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="1" name="{nombre}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>")


def _encabezado() -> str:
    """Membrete: escudo a la izquierda y los cuatro niveles institucionales a la derecha."""
    lado = 640080  # 1,78 cm
    textos = "".join(_p(_run(t, b=True, sz=16, color="1F3864"), jc="left", despues=0) for t in MEMBRETE)
    sin_bordes = "".join(f'<w:{x} w:val="nil"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
    fila = (f'<w:tr><w:tc><w:tcPr><w:tcW w:w="1300" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
            f'{_p(_imagen("rIdEscudo", lado, lado), jc="left", despues=0)}</w:tc>'
            f'<w:tc><w:tcPr><w:tcW w:w="8060" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>{textos}</w:tc></w:tr>')
    linea = ('<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="1" w:color="C9A227"/></w:pBdr>'
             '<w:spacing w:before="0" w:after="0"/></w:pPr></w:p>')
    return (f'<w:hdr {W} {R} {DML}><w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblBorders>{sin_bordes}</w:tblBorders>'
            f'</w:tblPr><w:tblGrid><w:gridCol w:w="1300"/><w:gridCol w:w="8060"/></w:tblGrid>{fila}</w:tbl>{linea}</w:hdr>')


def _campo(codigo: str) -> str:
    """Campo de Word (PAGE, NUMPAGES) con la letra del pie: el formato va en todas sus partes."""
    rpr = '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>'
    return (f'<w:r>{rpr}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rpr}<w:instrText xml:space="preserve"> {codigo} </w:instrText></w:r>'
            f'<w:r>{rpr}<w:fldChar w:fldCharType="separate"/></w:r>' + _run("1", sz=16) + f'<w:r>{rpr}<w:fldChar w:fldCharType="end"/></w:r>')


def _escudo_png() -> bytes:
    """El escudo achicado (el original pesa ~1 MB; en el membrete mide 1,8 cm)."""
    from PIL import Image

    im = Image.open(ESCUDO).convert("RGBA")
    im.thumbnail((300, 300), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _pie() -> str:
    primera = ('<w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="8" w:space="1" w:color="C9A227"/></w:pBdr>'
               '<w:tabs><w:tab w:val="right" w:pos="9360"/></w:tabs><w:spacing w:before="0" w:after="0"/></w:pPr>'
               + _run("FORMA DIDA", b=True, sz=16) + '<w:r><w:tab/></w:r>' + _run("Página ", sz=16) + _campo("PAGE")
               + _run(" de ", sz=16) + _campo("NUMPAGES") + "</w:p>")
    return (f'<w:ftr {W} {R}>{primera}{_p(_run(PIE, sz=14), jc="center", despues=0)}'
            f'{_p(_run(LEMA, b=True, sz=14, color="1F3864"), jc="center", despues=0)}</w:ftr>')


# ------------------------------------------------------------------------------------------- contenido
def _hora(segundos: float | None, inicio_min: int = 0) -> str:
    m = int(inicio_min + (segundos or 0) / 60.0)
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"


def _cuerpo(informe: dict, rubrica: dict | None, esfuerzo: dict | None, extra: dict) -> str:
    esc = informe["escenario"]
    partes = [
        _p(_run("INFORME POSTERIOR AL EJERCICIO", b=True, sz=28), jc="center", antes=120, despues=60),
        _p(_run(esc["nombre"], b=True, sz=24), jc="center", despues=60),
        _p(_run(f"Simulador Cóndor · {extra.get('fecha', '')}", i=True, sz=20), jc="center", despues=240),
    ]
    n = 0

    def sec(texto):
        nonlocal n
        n += 1
        partes.append(titulo(str(n), texto))

    # 1. datos del ejercicio
    sec("Datos del ejercicio")
    horas = max(0, (esc.get("turno_actual") or 1) - 1)
    datos = [
        ["Ejercicio", esc["nombre"]],
        ["Estado", {"finalizado": "Finalizado", "activo": "En marcha", "pausado": "Detenido"}.get(esc["estado"], esc["estado"])],
        ["Horas simuladas cumplidas", str(horas)],
        ["Bando Azul", extra.get("azul", "Azul")], ["Bando Rojo", extra.get("rojo", "Rojo")],
        ["Clima al cierre", esc.get("clima") or "-"],
        ["Fecha del informe", extra.get("fecha", "")],
    ]
    partes.append(tabla(["Dato", "Valor"], datos, [3000, 6360]))

    # 2. resumen por bando
    sec("Resumen por bando")
    res = informe["resumen"]
    partes.append(tabla(
        ["Bando", "Unidades", "Destruidas", "Combates inic.", "Combates recib.", "Fuerza perdida", "Daño infligido",
         "Órdenes", "Rechazadas"],
        [[BANDO.get(b, b), r["unidades"], r["destruidas"], r["combates_iniciados"], r["combates_recibidos"],
          f'{r["fuerza_perdida"]:.1f}', f'{r["dano_infligido"]:.1f}', r["ordenes_emitidas"], r["ordenes_rechazadas"]]
         for b, r in res.items()],
        [1000, 960, 1040, 1040, 1040, 1100, 1100, 1040, 1040], num=(1, 2, 3, 4, 5, 6, 7, 8)))
    partes.append(parrafo("La fuerza perdida y el daño infligido se expresan en puntos de fuerza (100 = una unidad "
                          "completa)."))

    # 3. objetivos y puntaje
    objetivos = informe.get("objetivos") or []
    marcador = informe.get("marcador") or {}
    if objetivos or marcador:
        sec("Objetivos y puntaje")
        if marcador:
            partes.append(tabla(["Bando", "Puntaje", "Por objetivos", "Por bajas"],
                                [[BANDO.get(b, b), m.get("total", 0), m.get("objetivos", 0), m.get("bajas", 0)]
                                 for b, m in marcador.items()], [2340, 2340, 2340, 2340], num=(1, 2, 3)))
        if objetivos:
            estados = {"cumplido": "Cumplido", "fallido": "Fallido", "pendiente": "Pendiente", "en_curso": "En curso"}
            partes.append(tabla(["Objetivo", "Bando", "Estado", "Puntos"],
                                [[o["nombre"], BANDO.get(o["bando"], o["bando"]), estados.get(o["estado"], o["estado"]),
                                  o["puntos"]] for o in objetivos], [5160, 1400, 1600, 1200], num=(3,)))

    # 4. perdidas y gastos
    pg = informe.get("perdidas_gastos") or {}
    if pg:
        sec("Pérdidas y gastos")
        partes.append(tabla(["Bando", "Aeronaves", "Buques", "Unidades de tierra", "Instalaciones", "Combustible (tanques)"],
                            [[BANDO.get(b, b), x["perdidas"]["Aeronaves"], x["perdidas"]["Buques"],
                              x["perdidas"]["Unidades de tierra"], x["perdidas"]["Instalaciones"],
                              f'{x["combustible_tanques"]:.1f}'] for b, x in pg.items()],
                            [1300, 1500, 1400, 1800, 1500, 1860], num=(1, 2, 3, 4, 5)))
        gastos = [[BANDO.get(b, b), g["tipo"], g["arma"], g["cantidad"]] for b, x in pg.items() for g in x["gastos"]]
        if gastos:
            partes.append(subtitulo("Armas empleadas"))
            partes.append(tabla(["Bando", "Tipo", "Arma", "Cantidad"], gastos, [1300, 2800, 3860, 1400], num=(3,)))

    # 5. esfuerzo aereo y mantenimiento
    if esfuerzo:
        sec("Esfuerzo aéreo y mantenimiento")
        partes.append(tabla(
            ["Bando", "Salidas", "Horas de vuelo", "Pérdidas en vuelo", "Abortos por falla", "No listas al despegar",
             "Atrición (%)"],
            [[BANDO.get(b, b), e["salidas"], e["horas"], e["perdidas"], e["abortos"], e["no_disponibles"], e["atricion_pct"]]
             for b, e in esfuerzo.items()],
            [1200, 1200, 1400, 1400, 1400, 1560, 1200], num=(1, 2, 3, 4, 5, 6)))
        if any(e.get("fallas") for e in esfuerzo.values()):
            partes.append(parrafo("El ejercicio simuló la disponibilidad, las fallas y el mantenimiento de las aeronaves: "
                                  "inspecciones por horas de vuelo y taller de las bases con equipos limitados."))

    # 6. evaluacion por bando (rubrica)
    if rubrica:
        sec("Evaluación de la conducción por bando")
        bandos = rubrica.get("bandos") or {}
        filas = []
        for etiqueta, f in (
            ("Órdenes emitidas / resueltas / rechazadas",
             lambda x: f'{x["ordenes"]["emitidas"]} / {x["ordenes"]["resueltas"]} / {x["ordenes"]["rechazadas"]}'),
            ("Horas sin órdenes", lambda x: str(x["turnos_pasivos"]["cantidad"])),
            ("Reabastecimientos", lambda x: str(x["logistica"]["reabastecimientos"])),
            ("Pérdidas infligidas / sufridas (pts)",
             lambda x: f'{x["perdidas"]["infligidas"]:.1f} / {x["perdidas"]["sufridas"]:.1f}'),
            ("Unidades destruidas propias / enemigas",
             lambda x: f'{x["perdidas"]["unidades_destruidas"]} / {x["perdidas"]["enemigas_destruidas"]}'),
            ("Objetivos cumplidos / fallidos / pendientes",
             lambda x: f'{x["objetivos"]["cumplidos"]} / {x["objetivos"]["fallidos"]} / {x["objetivos"]["pendientes"]}'),
            ("Misiones cumplidas / abortadas / fallidas",
             lambda x: f'{x["misiones"]["cumplidas"]} / {x["misiones"]["abortadas"]} / {x["misiones"]["fallidas"]}'),
        ):
            try:
                filas.append([etiqueta] + [f(bandos[b]) for b in bandos])
            except (KeyError, TypeError):
                continue
        if filas:
            ancho = (9360 - 3800) // max(1, len(bandos))
            partes.append(tabla(["Indicador"] + [BANDO.get(b, b) for b in bandos], filas, [3800] + [ancho] * len(bandos)))
        for b, x in bandos.items():
            obs = [o for o in (x.get("observaciones") or []) if o]
            if obs:
                partes.append(subtitulo(f"Observaciones · Bando {BANDO.get(b, b)}"))
                partes.extend(parrafo(o) for o in obs)

    # 7. evaluacion por alumno
    alumnos = (rubrica or {}).get("alumnos") or []
    if alumnos:
        sec("Evaluación por alumno")
        partes.append(tabla(
            ["Usuario", "Bando", "Repartición", "Órdenes (emit./resuel./rech.)", "Misiones", "Observaciones"],
            [[a["username"], BANDO.get(a["bando"], a["bando"]), f'{a["sigla"]} · {a["puesto_nombre"]}',
              f'{a["ordenes"]["emitidas"]} / {a["ordenes"]["resueltas"]} / {a["ordenes"]["rechazadas"]}',
              a["misiones"]["planificadas"], " ".join(a.get("observaciones") or []) or "-"] for a in alumnos],
            [1400, 900, 1700, 1500, 900, 2960], num=(4,)))

    # 8. dano colateral y fuego amigo
    colateral, fa = informe.get("colateral") or [], informe.get("fuego_amigo") or []
    if colateral or fa:
        sec("Daño colateral y fuego amigo")
        for c in colateral:
            partes.append(parrafo(f'Daño colateral · Bando {BANDO.get(c["bando"], c["bando"])}: {c["descripcion"]}'))
        for c in fa:
            partes.append(parrafo(f'Fuego amigo · Bando {BANDO.get(c["bando"], c["bando"])}: {c["descripcion"]}'))

    # 9. hechos principales por hora
    sec("Hechos principales por hora")
    hubo = False
    for t in informe.get("turnos") or []:
        hechos = [ev for ev in t.get("eventos") or [] if ev.get("tipo") in TIPOS_HECHO]
        if not hechos and not t.get("combates"):
            continue
        hubo = True
        partes.append(subtitulo(f'Hora {t["turno"]}' + (" (en curso)" if t.get("en_curso") else "")
                                + (f' · {len(t["combates"])} combate(s)' if t.get("combates") else "")))
        for ev in hechos[:MAX_HECHOS_HORA]:
            partes.append(_p(_run("• " + ev["descripcion"], sz=20), jc="left", despues=40))
        if len(hechos) > MAX_HECHOS_HORA:
            partes.append(_p(_run(f"… y {len(hechos) - MAX_HECHOS_HORA} hecho(s) más (ver el informe del simulador).",
                                  i=True, sz=20), jc="left", despues=40))
    if not hubo:
        partes.append(parrafo("Aún no se cumplió ninguna hora del ejercicio con hechos de combate."))

    # firmas
    partes.append(_p("", antes=480))
    firmas = ('<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:jc w:val="center"/></w:tblPr>'
              '<w:tblGrid><w:gridCol w:w="4680"/><w:gridCol w:w="4680"/></w:tblGrid><w:tr>')
    for rol in ("Director del ejercicio", "Jefe de la evaluación"):
        firmas += ('<w:tc><w:tcPr><w:tcW w:w="4680" w:type="dxa"/></w:tcPr>'
                   + _p(_run("______________________________"), jc="center", despues=0)
                   + _p(_run(rol, b=True, sz=20), jc="center", despues=0) + "</w:tc>")
    partes.append(firmas + "</w:tr></w:tbl>")
    return "".join(partes)


def construir(informe: dict, rubrica: dict | None = None, esfuerzo: dict | None = None, extra: dict | None = None) -> bytes:
    """El .docx completo (bytes)."""
    extra = {"fecha": datetime.now().strftime("%d/%m/%Y"), **(extra or {})}
    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rIdEnc"/><w:footerReference w:type="default" r:id="rIdPie"/>'
            '<w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="2268" w:right="1418" w:bottom="1701" w:left="1418" '
            'w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')
    documento = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W} {R} {DML}><w:body>'
                 f"{_cuerpo(informe, rubrica, esfuerzo, extra)}{sect}</w:body></w:document>")
    estilos = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
               '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial" w:eastAsia="Arial"/><w:sz w:val="24"/><w:szCs w:val="24"/>'
               '<w:lang w:val="es-VE"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120"/></w:pPr></w:pPrDefault>'
               '</w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
               '</w:styles>')
    tipos = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
             '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
             '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
             '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
             '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
             '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
             '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
             "</Types>")
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            "</Relationships>")
    rels_doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdEstilos" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '<Relationship Id="rIdAjustes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
                '<Relationship Id="rIdEnc" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>'
                '<Relationship Id="rIdPie" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
                "</Relationships>")
    rels_enc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdEscudo" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/escudo.png"/>'
                "</Relationships>")
    ajustes = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings {W}><w:updateFields w:val="true"/>'
               '<w:defaultTabStop w:val="708"/></w:settings>')
    titulo_doc = _x(f"Informe posterior al ejercicio - {informe['escenario']['nombre']}")
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties '
            'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f"<dc:title>{titulo_doc}</dc:title><dc:creator>Simulador Cóndor - DIDA</dc:creator></cp:coreProperties>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", tipos)
        z.writestr("_rels/.rels", rels)
        z.writestr("docProps/core.xml", core)
        z.writestr("word/document.xml", documento)
        z.writestr("word/styles.xml", estilos)
        z.writestr("word/settings.xml", ajustes)
        z.writestr("word/_rels/document.xml.rels", rels_doc)
        z.writestr("word/header1.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + _encabezado())
        z.writestr("word/footer1.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + _pie())
        z.writestr("word/_rels/header1.xml.rels", rels_enc)
        z.writestr("word/media/escudo.png", _escudo_png())
    return buf.getvalue()
