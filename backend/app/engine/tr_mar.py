"""Operaciones navales en tiempo real: sonoboyas, sonar sumergible, minado, barrido y la vigilancia de los campos de minas.

Separado de engine/tiempo_real.py (el motor): usa sus funciones comunes como `motor.nombre`; tiempo_real vuelve a
exportar estos nombres, asi se los sigue encontrando alli."""

from __future__ import annotations

from app.engine import aeronaves as aeronaves_mod
from app.engine import asw as asw_mod
from app.engine import catalogo
from app.engine import gastos as gastos_mod
from app.engine import geo
from app.engine import mar as mar_mod
from app.engine import minas as minas_mod
from app.engine import transporte as transporte_mod
from app.models.orden import Orden
from app.models.unidad import Unidad
from app.engine import tiempo_real as motor


def _sembrar_boyas(ctx: motor._Ctx, u: Unidad, orden: Orden, h: float) -> None:
    """Orden «sonoboyas»: el avion de patrulla maritima vuela al punto y siembra un cuadro de 4 sonoboyas
    (engine/asw.py); despues queda en espera alli."""
    from app.models.sonoboya import Sonoboya

    punto = orden.waypoints[0]
    if geo.distancia_km(u.lat, u.lon, punto[0], punto[1]) > asw_mod.LLEGADA_KM:
        u.mision, u.mision_lat, u.mision_lon = "", None, None
        motor._avanzar(ctx, u, [list(punto)], h)
        return
    for lat, lon in asw_mod.cuadro_de_boyas(punto[0], punto[1]):
        ctx.db.add(Sonoboya(escenario_id=ctx.esc.id, bando=u.bando, unidad_id=u.id, lat=lat, lon=lon,
                            radio_km=asw_mod.BOYA_RADIO_KM * mar_mod.factor_boyas(u), desde_seg=ctx.t,
                            hasta_seg=ctx.t + asw_mod.BOYA_VIDA_S))
    gastos_mod.anotar(ctx.db, ctx.esc, u, "Sonoboyas", "Sonoboya", 4, ctx.t)
    ctx.db.flush()
    asw_mod.cargar_boyas(ctx.db, ctx.esc.id, ctx.t)
    hasta = motor.hora_del_dia(ctx.esc, ctx.t + asw_mod.BOYA_VIDA_S)
    ctx.terminar(orden, u, f"Sembró 4 sonoboyas sobre ({punto[0]:.3f}, {punto[1]:.3f}): escuchan submarinos a "
                           f"{asw_mod.BOYA_RADIO_KM * mar_mod.factor_boyas(u):.0f} km hasta las {hasta}.")
    ctx.evento("asw", u.bando, f"{u.nombre} sembró sonoboyas (escuchan hasta las {hasta}).", punto[0], punto[1])
    motor._esperar(u, punto[0], punto[1])


def _sonar_inmersion(ctx: motor._Ctx, u: Unidad, orden: Orden, h: float) -> None:
    """Orden «sonar»: el helicoptero antisubmarino va al punto, queda en vuelo estacionario y escucha con el sonar
    calado mientras mantenga la orden (engine/asw.py)."""
    punto = orden.waypoints[0]
    if geo.distancia_km(u.lat, u.lon, punto[0], punto[1]) > asw_mod.ESTACIONARIO_KM * 0.5:
        u.mision, u.mision_lat, u.mision_lon = "", None, None
        motor._avanzar(ctx, u, [list(punto)], h)
        return
    if u.mision != "sonar":
        u.mision, u.mision_lat, u.mision_lon = "sonar", punto[0], punto[1]
        orden.resultado = (f"[{motor.hora_del_dia(ctx.esc)}] Sonar calado en ({punto[0]:.3f}, {punto[1]:.3f}): escucha "
                           f"submarinos a {asw_mod.SONAR_INMERSION_KM:.0f} km.")
        ctx.informe.cambios = True
    motor._cambiar(ctx, u, "combustible", u.combustible - aeronaves_mod.combustible_loiter(u) * h / 3600.0, "sonar de inmersion")


def _minar(ctx: motor._Ctx, u: Unidad, orden: Orden, h: float) -> None:
    """Orden «minar»: va al punto y siembra un campo de minas (el buque tarda; la aeronave, una pasada)."""
    from app.models.mina import CampoMinas

    punto = orden.waypoints[0]
    if geo.distancia_km(u.lat, u.lon, punto[0], punto[1]) > minas_mod.LLEGADA_KM:
        u.mision, u.mision_lat, u.mision_lon = "", None, None
        mov = motor._avanzar(ctx, u, [list(punto)], h)
        if mov.km_reales <= 0 and mov.nota:
            ctx.terminar(orden, u, f"No puede llegar al punto: {mov.nota}", "cancelada")
        return
    if u.tipo == "naval":
        desde = ctx.mundo.minado_desde.setdefault(orden.id, ctx.t)
        if ctx.t - desde < minas_mod.SIEMBRA_BUQUE_S:
            listo = motor.hora_del_dia(ctx.esc, desde + minas_mod.SIEMBRA_BUQUE_S)
            orden.resultado = f"[{motor.hora_del_dia(ctx.esc)}] Sembrando minas: termina a las {listo}."
            return
    campo = CampoMinas(escenario_id=ctx.esc.id, bando=u.bando, unidad_id=u.id, lat=punto[0], lon=punto[1],
                       radio_km=minas_mod.RADIO_KM, densidad=1.0, conocido_por="[]", creado_seg=ctx.t)
    ctx.db.add(campo)
    ctx.db.flush()
    ctx.campos_minas.append(campo)
    gastos_mod.anotar(ctx.db, ctx.esc, u, "Minas navales", "Mina", minas_mod.MINAS_POR_CAMPO, ctx.t)
    motor._cambiar(ctx, u, "municion", u.municion - minas_mod.MUNICION_POR_CAMPO, "minado")
    ctx.mundo.minado_desde.pop(orden.id, None)
    ctx.terminar(orden, u, f"Sembró un campo de {minas_mod.MINAS_POR_CAMPO} minas en ({punto[0]:.3f}, {punto[1]:.3f}), "
                           f"radio {minas_mod.RADIO_KM:.0f} km.")
    ctx.evento("minas", u.bando, f"{u.nombre} sembró un campo de minas.", punto[0], punto[1])
    if u.tipo == "aerea":
        motor._esperar(u)


def _barrer(ctx: motor._Ctx, u: Unidad, orden: Orden, h: float) -> None:
    """Orden «barrer»: el cazaminas va al punto y limpia el campo de minas que encuentra alli."""
    punto = orden.waypoints[0]
    campos = [c for c in ctx.campos_minas if c.densidad > 0 and minas_mod.dentro(c, punto[0], punto[1])]
    if geo.distancia_km(u.lat, u.lon, punto[0], punto[1]) > minas_mod.LLEGADA_KM:
        mov = motor._avanzar(ctx, u, [list(punto)], h)
        if mov.km_reales <= 0 and mov.nota:
            ctx.terminar(orden, u, f"No puede llegar al punto: {mov.nota}", "cancelada")
        return
    if not campos:
        ctx.terminar(orden, u, "No hay minas en ese punto: el barrido terminó.")
        return
    c = campos[0]
    minas_mod.revelar(c, u.bando)
    c.densidad = max(0.0, c.densidad - minas_mod.BARRIDO_POR_HORA * h / 3600.0)
    quedan = round(c.densidad * minas_mod.MINAS_POR_CAMPO)
    orden.resultado = f"[{motor.hora_del_dia(ctx.esc)}] Barriendo el campo de minas: quedan unas {quedan}."
    if c.densidad <= 0.02:
        c.densidad = 0.0
        ctx.terminar(orden, u, "Campo de minas barrido: el paso quedó libre.")
        ctx.evento("minas", u.bando, f"{u.nombre} terminó de barrer un campo de minas.", c.lat, c.lon)
    ctx.informe.cambios = True


def _vigilar_minas(ctx: motor._Ctx) -> None:
    """Los buques que navegan dentro de un campo arriesgan chocar una mina; los cazaminas descubren los campos."""
    campos = [c for c in ctx.campos_minas if c.densidad > 0]
    if not campos:
        return
    for u in ctx.lista:
        if u.estado != "activa" or u.tipo != "naval" or catalogo.es_misil(u) or transporte_mod.embarcada(u):
            continue
        previa = ctx.mundo.pos_previa.get(u.id)
        for c in campos:
            if minas_mod.barre(u) and geo.distancia_km(u.lat, u.lon, c.lat, c.lon) <= c.radio_km + minas_mod.DETECCION_CAZAMINAS_KM:
                if minas_mod.revelar(c, u.bando):
                    texto = f"{u.nombre} detectó un campo de minas."
                    ctx.evento("minas", u.bando, texto, c.lat, c.lon)
                    ctx.alerta("contacto", u.bando, texto, c.lat, c.lon)
            if previa is None:
                continue
            km = minas_mod.km_dentro(c, previa, (u.lat, u.lon))
            p = minas_mod.riesgo(u, km, c)
            dano = minas_mod.choque(ctx.esc.semilla or 0, u, c, ctx.t, p, bool(ctx.esc.azar))
            if dano <= 0:
                continue
            motor._perder(ctx, u, dano)
            minas_mod.gastar_mina(c, 1.0 if ctx.esc.azar else p)
            nuevo = minas_mod.revelar(c, u.bando)
            if ctx.esc.azar or nuevo:
                texto = f"{u.nombre} chocó una mina (−{dano:.0f} puntos de fuerza)." if ctx.esc.azar \
                    else f"{u.nombre} entró a un campo de minas: sufre daños."
                ctx.evento("minas", u.bando, texto, u.lat, u.lon)
                ctx.alerta("ataque", u.bando, texto, u.lat, u.lon, "critica")
            ctx.informe.cambios = True
