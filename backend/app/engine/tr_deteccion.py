"""Deteccion en tiempo real: lo que cada bando ve, los contactos nuevos, los periodos de deteccion (Deteccion) y el ultimo contacto conocido de cada enemigo.

Separado de engine/tiempo_real.py (el motor): usa sus funciones comunes como `motor.nombre`; tiempo_real vuelve a
exportar estos nombres, asi se los sigue encontrando alli."""

from __future__ import annotations

from app.engine import aeronaves as aeronaves_mod
from app.engine import catalogo
from app.engine import contactos_vivo
from app.engine import emcon as emcon_mod
from app.engine import enlace as enlace_mod
from app.engine import vision
from app.models.aar import Deteccion
from app.models.contacto import Contacto
from app.models.unidad import Unidad
from app.engine import tiempo_real as motor


# ------------------------------------------------------------------------------------------- deteccion
def _detectar(ctx: motor._Ctx, avisar: bool = False) -> None:
    # control de emisiones (engine/emcon.py): con lo que el bando veia, que radares se encienden o quedan en silencio
    emcon_mod.calcular(ctx)
    anteriores = {b: set(v) for b, v in ctx.mundo.visibles.items()}
    if not ctx.mundo.detectado:  # recien arrancado el servidor: lo ya registrado como contacto no es nuevo
        for bando, uid in ctx.db.query(Contacto.bando, Contacto.unidad_id).filter(Contacto.escenario_id == ctx.esc.id):
            anteriores.setdefault(bando, set()).add(uid)
        # las detecciones que quedaron abiertas (el servidor se apago) se cierran aqui; las que siguen se reabren
        ctx.db.query(Deteccion).filter(Deteccion.escenario_id == ctx.esc.id, Deteccion.hasta.is_(None)) \
            .update({Deteccion.hasta: ctx.t}, synchronize_session=False)
    ctx.sin_enlace = set()
    for bando in ("azul", "rojo"):
        red = enlace_mod.para(ctx.esc, ctx.lista, bando, ctx.ge)  # imagen comun por enlace de datos
        if red is not None:
            ctx.sin_enlace |= {u.id for u in ctx.lista if u.bando == bando} - red
        quien: dict = {}
        vis = vision.unidades_visibles(ctx.lista, bando, ctx.terreno, ctx.clima, ctx.ge, red, quien)
        ids = {u.id for u in vis if u.bando != bando and u.estado == "activa"}
        ctx.mundo.visibles[bando] = ids
        ctx.mundo.detectores[bando] = {uid: quien.get(uid, (None, "sensor")) for uid in ids}
        _episodios(ctx, bando, ids)
        if ctx.esc.niebla:
            contactos_vivo.actualizar(ctx, bando, ids)
        nuevos = ids - anteriores.get(bando, set())
        if nuevos or anteriores.get(bando, set()) - ids:
            ctx.informe.cambios = True
        if avisar and nuevos:
            textos = []
            for uid in sorted(nuevos):
                visto = ctx.mundo.visto_en.get((bando, uid))
                if visto is None or ctx.t - visto > motor.AVISO_CONTACTO_S:
                    textos.append(_rotulo_contacto(ctx, bando, ctx.unidades[uid]))
            if textos:
                texto = f"Contacto nuevo: {', '.join(textos[:4])}" + (f" y {len(textos) - 4} más" if len(textos) > 4 else "") + "."
                ctx.evento("radar", bando, texto)
                primero = ctx.unidades[min(nuevos)]
                ctx.alerta("contacto", bando, texto, primero.lat, primero.lon, "critica")
        for uid in ids:
            ctx.mundo.visto_en[(bando, uid)] = ctx.t
    ctx.mundo.detectado = True


def _episodios(ctx: motor._Ctx, bando: str, ids: set) -> None:
    """Abre una Deteccion cuando el bando empieza a ver a una unidad enemiga y la cierra cuando la pierde (sin contar
    el trafico neutral)."""
    abiertos = {uid: did for (b, uid), did in ctx.mundo.episodios.items() if b == bando}
    for uid in ids - set(abiertos):
        x = ctx.unidades.get(uid)
        if x is None or x.bando == "neutral" or catalogo.es_misil(x):
            continue
        sensor, medio = ctx.mundo.detectores.get(bando, {}).get(uid, (None, "sensor"))
        d = Deteccion(escenario_id=ctx.esc.id, bando=bando, blanco_id=uid, sensor_id=sensor, medio=medio, desde=ctx.t,
                      lat=x.lat, lon=x.lon)
        ctx.db.add(d)
        ctx.db.flush()
        ctx.mundo.episodios[(bando, uid)] = d.id
    for uid, did in abiertos.items():
        if uid not in ids:
            ctx.db.query(Deteccion).filter(Deteccion.id == did).update({Deteccion.hasta: ctx.t}, synchronize_session=False)
            del ctx.mundo.episodios[(bando, uid)]


def _rotulo_contacto(ctx: motor._Ctx, bando: str, x: Unidad) -> str:
    """Como se nombra un contacto en los avisos: lo que el bando sabe de el (engine/contactos_vivo.py)."""
    p = ctx.mundo.pistas.get((bando, x.id)) if ctx.esc.niebla else None
    etapa = p["etapa"] if p is not None else "identificado"
    if etapa == "desconocido":
        return "aeronave desconocida" if x.tipo == "aerea" else "contacto de superficie desconocido"
    texto = catalogo.obtener(x.clase, x.tipo).nombre.lower() + (" en vuelo" if aeronaves_mod.en_vuelo(x) else "")
    return f"{x.nombre} ({texto})" if etapa == "identificado" and p is not None else texto


def _guardar_contactos(ctx: motor._Ctx, cada_s: float = 60.0) -> None:
    """Ultimo contacto conocido de cada enemigo visto (para cuando sale de la vista), a lo sumo cada minuto simulado."""
    if ctx.t - ctx.mundo.ultimo_contacto_guardado < cada_s:
        return
    ctx.mundo.ultimo_contacto_guardado = ctx.t
    existentes = {(c.bando, c.unidad_id): c for c in ctx.db.query(Contacto).filter(Contacto.escenario_id == ctx.esc.id)}
    for bando, ids in ctx.mundo.visibles.items():
        for uid in ids:
            u = ctx.unidades.get(uid)
            if u is None:
                continue
            c = existentes.get((bando, uid))
            if c is None:
                c = Contacto(escenario_id=ctx.esc.id, bando=bando, unidad_id=uid, lat=u.lat, lon=u.lon,
                             turno_visto=ctx.esc.turno_actual)
                ctx.db.add(c)
            else:
                c.lat, c.lon, c.turno_visto = u.lat, u.lon, ctx.esc.turno_actual
            p = ctx.mundo.pistas.get((bando, uid))
            if p is not None:
                c.etapa, c.puntos, c.incertidumbre_km = p["etapa"], round(p["puntos"], 2), p["inc"]
    for (_bando, uid), c in existentes.items():
        u = ctx.unidades.get(uid)
        if u is None or u.estado != "activa":
            ctx.db.delete(c)
