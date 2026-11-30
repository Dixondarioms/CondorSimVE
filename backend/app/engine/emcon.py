"""Control de emisiones (EMCON) de los radares, segun la doctrina de cada unidad (engine/doctrina.py, campo "emcon").

- activo: el radar emite siempre (salvo que se lo apague a mano: Unidad.emitiendo).
- limitado: el radar queda en silencio hasta que su bando ve una aeronave enemiga en vuelo (o una desconocida) a menos
  de FACTOR_ALERTA veces su alcance de deteccion: la alerta temprana, otro radar o un vigia lo «despiertan». Sigue
  emitiendo hasta PERMANENCIA_S despues de la ultima alerta y despues vuelve al silencio.
- pasivo: el radar queda en silencio (solo se ve a ojo y por enlace de datos).

Un radar en silencio no emite: la escucha electronica enemiga no lo localiza y un misil antirradiacion no lo puede
buscar (engine/guerra_electronica.emite_radar), pero el mismo solo ve a ojo (engine/vision.radio_efectivo). Es la
decision clasica de la defensa aerea frente a la supresion de defensas (SEAD).

Se decide en cada ciclo de deteccion (tr_deteccion._detectar) con lo que el bando veia en el ciclo anterior: el radar
se enciende un ciclo despues de la alerta, como en la realidad. El resultado vive en memoria, con el resto del estado
del motor de cada escenario (tiempo_real.Mundo).
"""

from app.engine import catalogo, geo

FACTOR_ALERTA = 1.25  # se enciende si la amenaza esta a menos de esto x su alcance de deteccion
PERMANENCIA_S = 300.0  # encendido por una alerta, sigue emitiendo hasta 5 min simulados despues de la ultima

_MUNDOS = None


def _mundos() -> dict:
    global _MUNDOS
    if _MUNDOS is None:
        from app.engine.tiempo_real import MUNDOS  # importacion tardia: el motor importa este modulo

        _MUNDOS = MUNDOS
    return _MUNDOS


def silenciado(u) -> bool:
    """El radar de la unidad esta en silencio por su doctrina de emisiones."""
    m = _mundos().get(getattr(u, "escenario_id", None))
    return m is not None and getattr(u, "id", None) in m.emcon_silencio


def _amenaza(ctx, u, x) -> bool:
    """`x`, visto por el bando de `u`, cuenta como alerta: una aeronave enemiga en vuelo o una desconocida."""
    if x.tipo != "aerea" or x.estado != "activa" or getattr(x, "en_tierra", False):
        return False
    if x.bando not in ("neutral", u.bando):
        return True
    if x.bando == "neutral":  # un trafico civil sin clasificar tambien despierta al radar
        p = ctx.mundo.pistas.get((u.bando, x.id))
        return p is None or p.get("etapa") == "desconocido"
    return False


def calcular(ctx) -> set[int]:
    """Decide que radares quedan en silencio en este ciclo y lo registra para el escenario."""
    silencio: set[int] = set()
    despierto = ctx.mundo.emcon_despierto
    for u in ctx.lista:
        if u.estado != "activa" or not catalogo.obtener(u.clase, u.tipo).emisor:
            continue
        modo = ctx.doctrina(u).get("emcon", "activo")
        if modo == "activo":
            continue
        if modo == "pasivo":
            silencio.add(u.id)
            continue
        radio = max(1.0, (u.deteccion_km or 0.0) * FACTOR_ALERTA)
        vistos = ctx.mundo.visibles.get(u.bando, ())
        alerta = any(
            x is not None and _amenaza(ctx, u, x) and geo.distancia_km(u.lat, u.lon, x.lat, x.lon) <= radio
            for x in (ctx.unidades.get(i) for i in vistos))
        if alerta:
            despierto[u.id] = ctx.t
        elif ctx.t - despierto.get(u.id, -1e18) > PERMANENCIA_S:  # sin alerta reciente: vuelve al silencio
            silencio.add(u.id)
    ctx.mundo.emcon_silencio = silencio
    return silencio
