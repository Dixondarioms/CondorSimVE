from types import SimpleNamespace

from fastapi import APIRouter, Depends, Query

from app import auth
from app.models.usuario import Usuario
from app.terreno import NOMBRES_VIA, get_terreno

router = APIRouter(prefix="/api/terreno", tags=["terreno"])


@router.get("/clase")
def clase_de_terreno(
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
    _: Usuario = Depends(auth.usuario_actual),
):
    t = get_terreno()
    via = t.via(lat, lon)
    return {"clase": t.clase(lat, lon), "via": via, "via_nombre": NOMBRES_VIA.get(via, "")}


# lo que se mira desde un punto: un avion a cota media, uno rasante y lo que esta en tierra (engine/relieve.py)
BLANCOS_VISIBILIDAD = (("medio", "Avión a cota media (1 500 m)", 1500.0), ("rasante", "Avión rasante (60 m)", 60.0),
                       ("tierra", "Vehículo o tropa en tierra", 3.0))


@router.get("/visibilidad")
def visibilidad_desde(
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
    alcance_km: float = Query(default=150.0, ge=5, le=400),
    altura_m: float = Query(default=25.0, ge=1, le=3000),
    _: Usuario = Depends(auth.usuario_actual),
):
    """¿Que se ve desde aqui? Para un observador o un radar a `altura_m` sobre el suelo en (lat, lon), hasta donde ve
    segun el relieve y la curvatura de la tierra: un avion a cota media, uno rasante y lo que esta en tierra. Sirve
    para planear donde poner un radar o por donde entrar sin ser visto. Sin grilla de alturas: disponible = False."""
    from app.engine import relieve  # importacion tardia

    t = get_terreno()
    if not t.tiene_elevacion:
        return {"disponible": False, "poligonos": []}
    punto = SimpleNamespace(lat=lat, lon=lon, tipo="terrestre", clase="")
    return {
        "disponible": True, "altura_suelo_m": round(relieve.altura_suelo(t, lat, lon)), "altura_m": altura_m,
        "poligonos": [{"id": i, "nombre": n, "altura_blanco_m": h,
                       "poligono": relieve.cobertura(t, punto, alcance_km, h, altura_sensor_m=altura_m)}
                      for i, n, h in BLANCOS_VISIBILIDAD],
    }


@router.get("/mapas", name="mapas")
def listar_mapas(_: Usuario = Depends(auth.usuario_actual)):
    """Regiones del mapa generadas (tools/preparar_terreno.py), de la mas detallada a la mas general: el frontend
    dibuja las teselas de cada una (/static/tiles/<id>/) y sus limites, y encaja la vista en la principal."""
    return {"mapas": get_terreno().regiones()}


MAX_CELDAS_ALTURAS = 256  # por lado: la vista 3D de la repeticion pide unas 200 x 200


@router.get("/alturas")
def alturas(
    s: float = Query(ge=-90, le=90), w: float = Query(ge=-180, le=180),
    n: float = Query(ge=-90, le=90), e: float = Query(ge=-180, le=180),
    ancho: int = Query(default=200, ge=2, le=MAX_CELDAS_ALTURAS), alto: int = Query(default=200, ge=2, le=MAX_CELDAS_ALTURAS),
    _: Usuario = Depends(auth.usuario_actual),
):
    """Grilla de alturas (m sobre el nivel del mar) del rectangulo, de norte a sur y de oeste a este, para el relieve de
    la repeticion en 3D (frontend/static/js/replay3d.js). El agua y lo que no tiene datos quedan en 0."""
    if n <= s or e <= w:
        return {"error": "Rectángulo vacío"}
    t = get_terreno()
    # interpolada: de cerca la vista 3D pide mas puntos que celdas tiene la grilla de alturas (sin escalones)
    altura = getattr(t, "altura_suave", t.altura)
    valores = []
    for j in range(alto):
        lat = n - (n - s) * j / (alto - 1)
        for i in range(ancho):
            lon = w + (e - w) * i / (ancho - 1)
            h = altura(lat, lon)
            valores.append(0.0 if h is None or h < 0 or t.clase(lat, lon) == "agua" else round(float(h), 1))
    return {"s": s, "w": w, "n": n, "e": e, "ancho": ancho, "alto": alto, "alturas": valores,
            "max": max(valores) if valores else 0.0}
