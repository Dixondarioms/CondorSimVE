"""Alturas del terreno para la repeticion en 3D (GET /api/terreno/alturas)."""


def test_la_grilla_de_alturas_tiene_el_tamano_pedido_y_pide_sesion(api):
    assert api().get("/api/terreno/alturas?s=0&w=0&n=1&e=1&ancho=4&alto=3").status_code == 401
    r = api("prof").get("/api/terreno/alturas?s=0&w=0&n=1&e=1&ancho=4&alto=3")
    assert r.status_code == 200, r.text
    d = r.json()
    assert (d["ancho"], d["alto"], len(d["alturas"])) == (4, 3, 12)
    assert all(v >= 0 for v in d["alturas"])
    assert api("prof").get("/api/terreno/alturas?s=0&w=0&n=1&e=1&ancho=999").status_code == 422


def test_la_altura_suave_interpola_entre_los_centros_de_las_celdas():
    import math
    from array import array

    from app.terreno import Grilla

    z, x0, y0 = 8, 100, 120
    n = 2 ** z * 256

    def punto(x, y):  # pixeles de la grilla (desde su esquina) -> (lat, lon)
        lon = (x + x0 * 256) / n * 360 - 180
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + y0 * 256) / n))))
        return lat, lon

    meta = {"z": z, "x0": x0, "y0": y0, "ancho": 2, "alto": 2, "elev_paso": 1}
    g = Grilla(meta, b"\0" * 4, memoryview(array("h", [0, 100, 200, 300])))
    assert abs(g.altura_suave(*punto(0.5, 0.5)) - 0) < 1e-6      # centro de la primera celda: su valor
    assert abs(g.altura_suave(*punto(1.0, 1.0)) - 150) < 1e-6    # entre las cuatro: el promedio
    assert abs(g.altura_suave(*punto(1.5, 0.75)) - 150) < 1e-6   # 100 + (300 - 100) / 4
    assert g.altura(*punto(1.0, 1.0)) == 300                     # la de siempre: la celda (escalones)
    assert g.altura_suave(*punto(3, 1)) is None                  # fuera de la region
