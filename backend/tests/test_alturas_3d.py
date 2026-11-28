"""Alturas del terreno para la repeticion en 3D (GET /api/terreno/alturas)."""


def test_la_grilla_de_alturas_tiene_el_tamano_pedido_y_pide_sesion(api):
    assert api().get("/api/terreno/alturas?s=0&w=0&n=1&e=1&ancho=4&alto=3").status_code == 401
    r = api("prof").get("/api/terreno/alturas?s=0&w=0&n=1&e=1&ancho=4&alto=3")
    assert r.status_code == 200, r.text
    d = r.json()
    assert (d["ancho"], d["alto"], len(d["alturas"])) == (4, 3, 12)
    assert all(v >= 0 for v in d["alturas"])
    assert api("prof").get("/api/terreno/alturas?s=0&w=0&n=1&e=1&ancho=999").status_code == 422
