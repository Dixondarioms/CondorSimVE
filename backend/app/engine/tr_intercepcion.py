"""Interceptacion aerea y naval en tiempo real: la traza del blanco, las fases (vectoreo, contacto, identificacion, accion) y el fin de la interceptacion.

Separado de engine/tiempo_real.py (el motor): usa sus funciones comunes como `motor.nombre`; tiempo_real vuelve a
exportar estos nombres, asi se los sigue encontrando alli."""

from __future__ import annotations

import math

from app.engine import armas as armas_mod
from app.engine import catalogo
from app.engine import contactos_vivo
from app.engine import geo
from app.engine import guerra_electronica as ge_mod
from app.engine import interceptacion as intercep_mod
from app.engine import relieve
from app.engine import vision
from app.models.orden import Orden
from app.models.unidad import Unidad
from app.engine import doctrina as doctrina_mod
from app.engine import tiempo_real as motor


def _traza(ctx: motor._Ctx, orden: Orden, d: Unidad) -> dict:
    """Ultima traza del blanco que tiene el interceptor: posicion, hora y velocidad estimada con dos posiciones
    (como una pista de radar); sin dos posiciones todavia, la de su marcha (engine/interceptacion.py)."""
    tr = ctx.mundo.intercepciones.get(orden.id)
    if tr is None:
        ve, vn = intercep_mod.velocidad_de(d)
        tr = ctx.mundo.intercepciones[orden.id] = {"lat": d.lat, "lon": d.lon, "t": ctx.t, "ve": ve, "vn": vn,
                                                  "lat0": d.lat, "lon0": d.lon, "t0": ctx.t}
    return tr


def _actualizar_traza(ctx: motor._Ctx, tr: dict, d: Unidad) -> None:
    tr["lat"], tr["lon"], tr["t"] = d.lat, d.lon, ctx.t
    dt = ctx.t - tr["t0"]
    if dt >= intercep_mod.TRAZA_MIN_S:
        x, y = intercep_mod._km(tr["lat0"], tr["lon0"], d.lat, d.lon)
        tr["ve"], tr["vn"] = x / (dt / 3600.0), y / (dt / 3600.0)
        tr["lat0"], tr["lon0"], tr["t0"] = d.lat, d.lon, ctx.t


def _fase_intercepcion(ctx: motor._Ctx, a: Unidad, orden: Orden, datos: dict, fase: str, texto: str,
                       x: Unidad | None = None) -> None:
    """Cambio de fase: queda en la orden y se avisa al bando (vectoreo, contacto, identificacion, seguimiento...)."""
    if datos.get("fase") == fase:
        return
    datos["fase"] = fase
    extra = {k: v for k, v in datos.items() if k not in ("accion", "fase")}
    orden.detalle = intercep_mod.codificar(datos.get("accion", "neutralizar"), fase, **extra)
    nombre = intercep_mod.FASES.get(fase, fase)
    orden.resultado = f"[{motor.hora_del_dia(ctx.esc)}] {nombre[0].upper() + nombre[1:]}: {texto}"
    lat, lon = (x.lat, x.lon) if x is not None else (a.lat, a.lon)
    ctx.evento("intercepcion", a.bando, f"{a.nombre} ({nombre}): {texto}", lat, lon)
    ctx.alerta("intercepcion", a.bando, f"{a.nombre} ({nombre}): {texto}", lat, lon,
               "critica" if fase == "ataque" else "aviso")


def _intercepcion(ctx: motor._Ctx, a: Unidad, orden: Orden, h: float) -> None:
    """Orden de interceptacion: curso con punteria adelantada hacia el punto de encuentro, fases con avisos y, segun la
    accion elegida, seguimiento a distancia o ataque (engine/interceptacion.py)."""
    datos = intercep_mod.decodificar(orden.detalle)
    accion = datos.get("accion", "neutralizar")
    d = ctx.unidades.get(orden.objetivo_unidad_id)

    def fin(texto: str, estado: str = "resuelta") -> None:
        ctx.terminar(orden, a, texto, estado)
        ctx.mundo.intercepciones.pop(orden.id, None)
        if a.tipo == "aerea" and a.estado == "activa":
            motor._esperar(a)
        ctx.alerta("intercepcion", a.bando, f"{a.nombre}: {texto}", a.lat, a.lon)

    if d is None or d.estado != "activa":
        fin(f"{d.nombre if d is not None else 'El blanco'} quedó fuera de combate: interceptación terminada.")
        return
    if not intercep_mod.tipo_blanco(d):
        fin(f"{d.nombre} aterrizó: interceptación terminada.")
        return
    if ge_mod.enlace_perdido(a, ctx.ge):
        fin(ge_mod.MOTIVO_SIN_ENLACE, "cancelada")
        return
    if datos.get("despega") and ctx.t < datos["despega"]:  # alerta en tierra: carreteo y despegue
        return
    if datos.get("fase") == "alerta":
        _fase_intercepcion(ctx, a, orden, datos, "vectoreo", f"despegó y vectorea hacia {d.nombre}.", d)
    tr = _traza(ctx, orden, d)
    visto = ctx.visible_para(d, a.bando)
    if visto:
        _actualizar_traza(ctx, tr, d)
    sin_ver = ctx.t - tr["t"]
    if sin_ver > intercep_mod.ESTIMA_S + intercep_mod.BUSQUEDA_S:
        fin(f"Se perdió el contacto con {d.nombre}: tras buscar sobre el último punto conocido, la interceptación "
            "se abortó.", "cancelada")
        return
    if not visto and sin_ver > intercep_mod.ESTIMA_S:  # busqueda: orbita sobre el ultimo punto estimado
        lat, lon = intercep_mod.estimada(tr["lat"], tr["lon"], tr["ve"], tr["vn"], intercep_mod.ESTIMA_S)
        _fase_intercepcion(ctx, a, orden, datos, "busqueda",
                           f"sin contacto con {d.nombre}: busca sobre el último punto estimado.")
        if a.tipo == "aerea":
            mision = a.mision
            a.mision, a.mision_lat, a.mision_lon = "espera", lat, lon
            motor._orbitar(ctx, a, h)
            a.mision = mision
        else:
            motor._avanzar(ctx, a, [[lat, lon]], h)
        return
    if visto:
        tlat, tlon = d.lat, d.lon
    else:
        tlat, tlon = intercep_mod.estimada(tr["lat"], tr["lon"], tr["ve"], tr["vn"], sin_ver)
        _fase_intercepcion(ctx, a, orden, datos, "estima",
                           f"se perdió el contacto con {d.nombre}: sigue la estima de su rumbo y velocidad.")
    dist = geo.distancia_km(a.lat, a.lon, tlat, tlon)
    estado_armas = ctx.doctrina(a)[intercep_mod.dominio(d)]
    hace_falta_id = ctx.esc.niebla and intercep_mod.necesita_identificar(accion, estado_armas)
    identificado = visto and ctx.identificado(a.bando, d)
    if visto and datos.get("fase") in ("vectoreo", "estima", "busqueda") \
            and vision.detecta(a, d, ctx.terreno, ctx.clima, ctx.ge):
        _fase_intercepcion(ctx, a, orden, datos, "contacto",
                           f"tiene a {motor._rotulo_contacto(ctx, a.bando, d)} en sus sensores, a {dist:.0f} km.", d)
    lista_para_actuar = visto and (identificado or not hace_falta_id)
    if visto and not lista_para_actuar and datos.get("fase") == "contacto" \
            and dist <= 3 * contactos_vivo.IDENTIFICACION_VISUAL_KM:
        _fase_intercepcion(ctx, a, orden, datos, "identificacion", "se acerca para identificarlo a la vista.", d)
    # el curso: punto de encuentro con punteria adelantada (o detras del blanco, a distancia, al seguirlo)
    seguir = accion == "seguir" and lista_para_actuar
    if seguir:
        km_seg = intercep_mod.DISTANCIA_SEGUIMIENTO_KM["aerea" if d.tipo == "aerea" else "naval"]
        if math.hypot(tr["ve"], tr["vn"]) > 1.0:
            rumbo_b = math.degrees(math.atan2(tr["ve"], tr["vn"])) % 360.0
        else:
            rumbo_b = motor.rumbo(a.lat, a.lon, tlat, tlon)
        objetivo = list(geo.destino(tlat, tlon, (rumbo_b + 180.0) % 360.0, km_seg))
        if datos.get("fase") != "seguimiento":
            _fase_intercepcion(ctx, a, orden, datos, "seguimiento",
                               f"identificó a {d.nombre} y lo sigue a {km_seg:.0f} km, a la vista del bando.", d)
    else:
        plat, plon, _ = intercep_mod.punto_de_mira(a.lat, a.lon, a.velocidad_kmh, tlat, tlon, tr["ve"], tr["vn"])
        objetivo = [plat, plon]
    if accion != "seguir" and armas_mod.tiene_carga(a) and not armas_mod.utiles(a, d):
        fin(f"No le quedan armas que sirvan contra {d.nombre}: la interceptación terminó.")
        return
    alcance = armas_mod.alcance(a, d) * doctrina_mod.distancia_para(ctx.doctrina(a), d) / 100.0  # segun el tipo de blanco
    al_alcance = visto and dist <= alcance and not relieve.fuera_de_techo(a, d)
    # un buque al alcance se queda a tirar; los demas siguen el curso (en posicion de seguimiento, no se mueve)
    quieto = (a.tipo == "naval" and al_alcance and lista_para_actuar and not seguir) or (seguir and geo.distancia_km(a.lat, a.lon, *objetivo) < 1.0)
    if not quieto:
        mov = motor._avanzar(ctx, a, [objetivo], h)
        if mov.km_reales <= 0 and mov.nota:
            fin(f"No puede acercarse a {d.nombre}: {mov.nota}", "cancelada")
            return
    if seguir or not lista_para_actuar or not al_alcance:
        return
    if datos.get("fase") != "ataque":
        _fase_intercepcion(ctx, a, orden, datos, "ataque", f"ataca a {d.nombre}.", d)
    if a.municion <= 0:
        fin("Sin munición: la interceptación terminó.")
        return
    if a.tipo == "aerea":
        if a.recarga_hasta and a.recarga_hasta > ctx.t:
            return
        motor._pasada(ctx, a, d, orden, motor.RECARGA_AIRE_AIRE_S if d.tipo == "aerea" else motor.RECARGA_PASADA_S)
        if catalogo.obtener(a.clase, a.tipo).se_consume:
            a.estado, a.fuerza = "destruida", 0.0
            ctx.terminar(orden, a, f"Impactó contra {d.nombre} (munición merodeadora).")
        return
    if not motor._puede_disparar(ctx, a):
        motor._fuego_continuo(ctx, a, d, orden, h)
