"""Regiones Estratégicas de Defensa Integral (REDI) de la FANB, para ubicar el despliegue de cada componente.

La FANB divide el territorio en 8 REDI (Capital, Central, Occidental, Los Andes, Los Llanos, Oriental, Guayana y
Marítima e Insular), subdivididas en zonas de defensa integral (ZODI) por estado. Aquí solo se usan las REDI, y de forma
aproximada: cada unidad se asigna a la REDI de centro más cercano. Es una ayuda didáctica para el planeamiento (quién
está desplegado dónde), no los límites oficiales; no se modelan las ZODI ni las áreas de defensa integral (ADI)."""

import math

REDIS = (
    {"id": "capital", "nombre": "REDI Capital", "lat": 10.50, "lon": -66.90},
    {"id": "central", "nombre": "REDI Central", "lat": 10.20, "lon": -67.90},
    {"id": "occidental", "nombre": "REDI Occidental", "lat": 10.40, "lon": -71.60},
    {"id": "andes", "nombre": "REDI Los Andes", "lat": 8.50, "lon": -71.60},
    {"id": "llanos", "nombre": "REDI Los Llanos", "lat": 7.60, "lon": -69.60},
    {"id": "oriental", "nombre": "REDI Oriental", "lat": 9.90, "lon": -64.20},
    {"id": "guayana", "nombre": "REDI Guayana", "lat": 6.30, "lon": -63.00},
    {"id": "maritima", "nombre": "REDI Marítima e Insular", "lat": 12.00, "lon": -67.00},
)


def _distancia(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia aproximada en grados, con la longitud corregida por la latitud (basta para elegir la más cercana)."""
    return math.hypot(lat1 - lat2, (lon1 - lon2) * math.cos(math.radians((lat1 + lat2) / 2)))


def redi_de(lat: float, lon: float) -> str:
    """Id de la REDI de centro más cercano a una posición."""
    return min(REDIS, key=lambda r: _distancia(lat, lon, r["lat"], r["lon"]))["id"]


def publico() -> list[dict]:
    return [dict(r) for r in REDIS]
