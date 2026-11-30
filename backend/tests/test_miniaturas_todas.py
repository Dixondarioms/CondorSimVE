"""Toda clase de unidad del catalogo tiene su miniatura en el mapa (frontend/static/js/miniaturas.js o un sprite de
modelo 3D en modelo3d.js): sin ella el mapa la dibuja con el simbolo plano."""

import re
from pathlib import Path

from app.engine import catalogo

JS = Path(__file__).resolve().parents[2] / "frontend" / "static" / "js"


def test_toda_clase_tiene_miniatura():
    texto = (JS / "miniaturas.js").read_text(encoding="utf-8") + (JS / "modelo3d.js").read_text(encoding="utf-8")
    registradas = set()
    for lista in re.findall(r"clases:\s*\[([^\]]*)\]", texto):
        registradas |= set(re.findall(r'"([a-z0-9_]+)"', lista))
    inicial = re.search(r"const POR_CLASE = \{([^}]*)\}", texto)  # las que ya trae modelo3d.js (caza generico)
    registradas |= set(re.findall(r"([a-z0-9_]+):", inicial.group(1))) if inicial else set()
    faltan = sorted(c.id for c in catalogo.CLASES.values() if c.id not in registradas)
    assert faltan == [], f"clases sin miniatura: {faltan}"
