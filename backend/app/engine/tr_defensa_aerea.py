"""Defensa aerea en tiempo real: baterias con sus armas (reaccion, lanzamiento, vuelo del misil y evaluacion), antiaerea generica, defensa de punto y antimisil de los buques, patrullas que interceptan y fuego de oportunidad de superficie.

Separado de engine/tiempo_real.py (el motor): usa sus funciones comunes como `motor.nombre`; tiempo_real vuelve a
exportar estos nombres, asi se los sigue encontrando alli."""

from __future__ import annotations

import hashlib
import random

from app.engine import aeronaves as aeronaves_mod
from app.engine import armas as armas_mod
from app.engine import balisticos as balisticos_mod
from app.engine import catalogo
from app.engine import contramedidas as contra_mod
from app.engine import defensa_aerea as da_mod
from app.engine import gastos as gastos_mod
from app.engine import geo
from app.engine import guerra_electronica as ge_mod
from app.engine import iff as iff_mod
from app.engine import misiles as misiles_mod
from app.engine import orders
from app.engine import relieve
from app.engine import sistemas as sistemas_mod
from app.engine import transporte as transporte_mod
from app.engine import vision
from app.models.unidad import Unidad
from app.engine import doctrina as doctrina_mod
from app.engine import tiempo_real as motor


def _defensa_de_punto(ctx: motor._Ctx, h: float) -> None:
    """Defensa de punto de los buques (cañones y misiles de corto alcance): cada canal tira a un misil enemigo en
    vuelo a su alcance por ciclo; una salva grande satura los canales (engine/misiles.py)."""
    misiles = [x for x in ctx.lista if x.estado == "activa" and x.tipo == "aerea" and catalogo.es_misil(x)
               and not balisticos_mod.es_balistico(x)]
    if not misiles:
        return
    for b in ctx.lista:
        dp = misiles_mod.defensa_punto(b)
        if dp is None or b.estado != "activa" or b.tipo != "naval":
            continue
        cerca = sorted((geo.distancia_km(b.lat, b.lon, x.lat, x.lon), x.id, x) for x in misiles
                       if x.bando != b.bando and x.estado == "activa" and geo.distancia_km(b.lat, b.lon, x.lat, x.lon) <= dp["km"])
        if not cerca:
            continue
        acumulado = ctx.mundo.punto_disparos.get(b.id, 0.0) + dp["canales"] * h / misiles_mod.CICLO_PUNTO_S
        disparos = int(acumulado)
        ctx.mundo.punto_disparos[b.id] = acumulado - disparos
        pk = dp["pk"] * sistemas_mod.factor(b, "armas")
        derribados = tirados = 0
        for _, _, x in cerca:
            if disparos <= 0:
                break
            while disparos > 0 and x.estado == "activa":
                disparos -= 1
                tirados += 1
                if ctx.esc.azar:
                    clave = f"{ctx.esc.semilla}:punto:{b.id}:{x.id}:{ctx.t:.0f}:{disparos}"
                    rng = random.Random(int.from_bytes(hashlib.sha256(clave.encode()).digest()[:8], "big"))
                    x.fuerza = 0.0 if rng.random() < pk else x.fuerza
                else:
                    x.fuerza = max(0.0, x.fuerza - pk * 100.0)
                if x.fuerza <= 0.5:
                    x.estado, x.fuerza = "destruida", 0.0
                    derribados += 1
        gastos_mod.anotar(ctx.db, ctx.esc, b, "Defensa de punto", "Disparo de defensa de punto", tirados, ctx.t)
        if derribados:
            ctx.evento("combate", b.bando, f"La defensa de punto de {b.nombre} derribó {derribados} misil(es) enemigo(s).",
                       b.lat, b.lon)
            ctx.informe.cambios = True


def _defensa_antimisil(ctx: motor._Ctx, h: float) -> None:
    """Sistemas antimisil contra los misiles balisticos enemigos en fase terminal a su alcance (engine/balisticos.py)."""
    balisticos = [x for x in ctx.lista if x.estado == "activa" and balisticos_mod.es_balistico(x)
                  and balisticos_mod.fase(x) == "terminal"]
    if not balisticos:
        return
    for b in ctx.lista:
        am = balisticos_mod.antimisil(b)
        if am is None or b.estado != "activa":
            continue
        if catalogo.obtener(b.clase, b.tipo).emisor and not ge_mod.emite_radar(b):
            continue  # con el radar apagado no hay solucion de tiro
        cerca = sorted((geo.distancia_km(b.lat, b.lon, x.lat, x.lon), x.id, x) for x in balisticos
                       if x.bando != b.bando and x.estado == "activa" and geo.distancia_km(b.lat, b.lon, x.lat, x.lon) <= am["km"])
        if not cerca:
            continue
        acumulado = ctx.mundo.antimisil_disparos.get(b.id, 0.0) + am["canales"] * h / balisticos_mod.CICLO_ANTIMISIL_S
        disparos = int(acumulado)
        ctx.mundo.antimisil_disparos[b.id] = acumulado - disparos
        s = da_mod.sistema(b)
        listos = da_mod.cargas(b, s) if s is not None else None
        reserva = da_mod.reservas(b, s) if s is not None else None
        pk = am["pk"] * sistemas_mod.factor(b, "armas")
        derribados = tirados = 0
        for _, _, x in cerca:
            while disparos > 0 and x.estado == "activa":
                if listos is not None:  # gasta un misil del arma de mas alcance que tenga lista
                    arma = max((a for a in s.armas if listos[a.id] > 0), key=lambda a: a.alcance_max_km, default=None)
                    if arma is None:
                        disparos = 0
                        break
                    listos[arma.id] -= 1
                elif b.municion < balisticos_mod.MUNICION_POR_INTERCEPTOR:
                    disparos = 0
                    break
                else:
                    b.municion -= balisticos_mod.MUNICION_POR_INTERCEPTOR
                disparos -= 1
                tirados += 1
                if ctx.esc.azar:
                    clave = f"{ctx.esc.semilla}:antimisil:{b.id}:{x.id}:{ctx.t:.0f}:{disparos}"
                    rng = random.Random(int.from_bytes(hashlib.sha256(clave.encode()).digest()[:8], "big"))
                    x.fuerza = 0.0 if rng.random() < pk else x.fuerza
                else:
                    x.fuerza = max(0.0, x.fuerza - pk * 100.0)
                if x.fuerza <= 0.5:
                    x.estado, x.fuerza = "destruida", 0.0
                    derribados += 1
            if disparos <= 0:
                break
        if listos is not None and tirados:
            da_mod.guardar_cargas(b, listos, reserva)
        gastos_mod.anotar(ctx.db, ctx.esc, b, "Interceptores antimisil", "Interceptor antimisil", tirados, ctx.t)
        if tirados:
            ctx.evento("combate", b.bando, f"{b.nombre} lanzó {tirados} interceptor(es) antimisil: derribó {derribados} "
                                           "misil(es) balístico(s).", b.lat, b.lon)
            ctx.informe.cambios = True


def _en_vuelo_ahora(ctx: motor._Ctx) -> list:
    """Lo que esta en vuelo, en el orden de ctx.lista. Cada bateria y cada patrulla revisaba todo el ejercicio: con
    cientos de unidades eran millones de revisiones por hora simulada. Se arma una vez por paso (y de nuevo si aparece
    una unidad); quien la usa vuelve a mirar que siga en vuelo (pudo caer o aterrizar en este mismo paso)."""
    clave = (ctx.t, id(ctx.lista), len(ctx.lista))
    guardada = ctx.__dict__.get("_en_vuelo")
    if guardada is None or guardada[0] != clave:
        guardada = ctx._en_vuelo = (clave, [x for x in ctx.lista if aeronaves_mod.en_vuelo(x)])
    return guardada[1]


def _amenazas_aereas(ctx: motor._Ctx, u: Unidad, alcance_km: float, linea_de_vista: bool = False) -> list:
    lista = []
    for x in _en_vuelo_ahora(ctx):
        propia = x.bando == u.bando
        if (propia and not iff_mod.sin_iff(x)) or not aeronaves_mod.en_vuelo(x) or not (propia or ctx.ve(u, x)):
            continue
        if balisticos_mod.es_balistico(x):
            continue  # solo los sistemas antimisil pueden con un misil balistico (_defensa_antimisil)
        dist = geo.distancia_km(u.lat, u.lon, x.lat, x.lon)
        if dist > alcance_km:
            continue
        if linea_de_vista and not relieve.linea_de_vista(ctx.terreno, u, x):
            continue
        lista.append((dist, x))
    return [x for _, x in sorted(lista, key=lambda p: p[0])]


def _interceptar(ctx: motor._Ctx) -> None:
    """Las patrullas sin otra orden combaten al avion enemigo detectado mas cercano a su alcance."""
    for u in ctx.lista:
        if u.mision != "patrulla" or not aeronaves_mod.en_vuelo(u) or u.orden_id and ctx.orden_de(u) and ctx.orden_de(u).tipo == "atacar":
            continue
        if u.municion <= 0 or (u.recarga_hasta and u.recarga_hasta > ctx.t):
            continue
        if catalogo.perfil(u).ataque_vs.get("aerea", 0.0) <= 0:
            continue
        doct = ctx.doctrina(u)  # la distancia de apertura de fuego, segun el tipo de blanco (engine/doctrina.py)
        amenazas = []
        for x in _amenazas_aereas(ctx, u, u.alcance_km):
            pct = doctrina_mod.distancia_para(doct, x) / 100.0
            dist = geo.distancia_km(u.lat, u.lon, x.lat, x.lon)
            if dist <= u.alcance_km * pct and ctx.autoriza(u, x, "aire") and dist <= armas_mod.alcance(u, x) * pct:
                amenazas.append(x)
        if amenazas:
            motor._pasada(ctx, u, amenazas[0], None, motor.RECARGA_AIRE_AIRE_S)


def _fuego_de_oportunidad(ctx: motor._Ctx, h: float) -> None:
    """Con las armas de superficie libres (o restringidas), una unidad de tierra o del mar sin orden tira contra el
    enemigo de superficie mas cercano que tiene a su alcance y su bando ve (o tiene identificado)."""
    for u in ctx.lista:
        if (u.estado != "activa" or u.tipo in ("base", "aerea") or u.orden_id is not None or u.ruta_json
                or transporte_mod.embarcada(u)
                or (ctx.doctrina(u)["armas_superficie"] == "retenido" and not ctx.zona_armada.get(u.bando))):
            continue
        clase = catalogo.perfil(u)
        if not any(clase.ataque_vs.get(t, 0.0) > 0 for t in ("terrestre", "naval")) or motor._puede_disparar(ctx, u):
            continue
        alcance = u.alcance_km * ctx.doctrina(u)["distancia_pct"] / 100.0
        candidatos = []
        for x in ctx.lista:
            if (x.bando == u.bando or x.estado != "activa" or aeronaves_mod.en_vuelo(x) or transporte_mod.embarcada(x)
                    or catalogo.es_misil(x)):
                continue
            if clase.ataque_vs.get(orders.tipo_efectivo(x), 0.0) <= 0 or not ctx.visible_para(x, u.bando):
                continue
            d = geo.distancia_km(u.lat, u.lon, x.lat, x.lon)
            if d <= alcance and ctx.autoriza(u, x, "superficie"):
                candidatos.append((d, x))
        if candidatos:
            motor._fuego_continuo(ctx, u, min(candidatos, key=lambda c: c[0])[1], None, h)


def _antiaerea_generica(ctx: motor._Ctx, h: float) -> None:
    """Antiaerea sin sistema de armas detallado: fuego continuo contra la aeronave mas cercana a su alcance."""
    for u in ctx.lista:
        clase = catalogo.obtener(u.clase, u.tipo)
        if not clase.defensa_aerea or da_mod.sistema(u) is not None or u.estado != "activa" or u.fuego_libre is False:
            continue
        orden = ctx.orden_de(u)
        if orden is not None and orden.tipo == "atacar":
            continue
        if motor._puede_disparar(ctx, u):
            continue
        if clase.emisor and not ge_mod.emite_radar(u):
            continue
        doct = ctx.doctrina(u)  # la distancia de apertura de fuego, segun el tipo de blanco (engine/doctrina.py)
        amenazas = [x for x in _amenazas_aereas(ctx, u, u.alcance_km, linea_de_vista=True)
                    if geo.distancia_km(u.lat, u.lon, x.lat, x.lon) <= u.alcance_km * doctrina_mod.distancia_para(doct, x) / 100.0
                    and not relieve.fuera_de_techo(u, x) and ctx.autoriza(u, x, "aire")]
        if amenazas:
            motor._fuego_continuo(ctx, u, amenazas[0], None, h)


def _defensa_aerea(ctx: motor._Ctx) -> None:
    """Baterias con armas propias: cada canal de tiro sigue el ciclo reaccion -> lanzamiento -> vuelo del misil ->
    evaluacion, con sus misiles listos, su reserva y sus recargas."""
    for bat in ctx.lista:
        s = da_mod.sistema(bat)
        if s is None or bat.estado != "activa":
            continue
        enf = ctx.mundo.da.setdefault(bat.id, [])
        listos, reserva = da_mod.cargas(bat, s), da_mod.reservas(bat, s)
        cambio = False
        clase = catalogo.obtener(bat.clase, bat.tipo)
        sensores = sistemas_mod.factor(bat, "sensores")  # radar dañado (antirradiacion, impactos): alcanza menos
        radar_ok = (not clase.emisor or ge_mod.emite_radar(bat)) and sensores > 1.0 - sistemas_mod.FUERA_DE_SERVICIO / 100.0
        interferida = ctx.ge.interferido(bat)
        radio_radar = s.radar_tiro_km * (da_mod.FACTOR_INTERFERENCIA_ALCANCE if interferida else 1.0) * sensores
        noche = getattr(ctx.clima, "periodo", "dia") == "noche"
        # 1) los enfrentamientos en curso avanzan
        for e in list(enf):
            if e["hasta"] > ctx.t:
                continue
            arma = s.arma(e["arma"])
            d = ctx.unidades.get(e.get("blanco"))
            if e["fase"] == "recarga":
                n = min(arma.cargados - listos[arma.id], reserva[arma.id])
                listos[arma.id] += n
                reserva[arma.id] -= n
                cambio = True
                enf.remove(e)
            elif e["fase"] == "reaccion":
                if d is None or not aeronaves_mod.en_vuelo(d):
                    enf.remove(e)
                    continue
                dist = geo.distancia_km(bat.lat, bat.lon, d.lat, d.lon)
                if not da_mod.puede_batir(arma, dist, relieve.altura_sobre_terreno(d)) or listos[arma.id] < e["por_salva"]:
                    enf.remove(e)
                    continue
                listos[arma.id] -= e["por_salva"]
                gastos_mod.anotar(ctx.db, ctx.esc, bat, "Cañones antiaéreos" if arma.tipo == "canon" else "Misiles antiaéreos",
                                  arma.nombre, e["por_salva"], ctx.t)
                cambio = True
                e["fase"], e["hasta"] = "vuelo", ctx.t + dist * 1000.0 / arma.velocidad_ms
                ctx.evento("combate", bat.bando, f"{bat.nombre} lanzó {e['por_salva']} {arma.nombre} contra {d.nombre}.")
                if e["tripulada"]:
                    ctx.evento("combate", d.bando, f"{d.nombre}: misil enemigo en vuelo, maniobra evasiva.")
                    if arma.tipo != "canon" and contra_mod.usar(d):
                        e["p"] *= contra_mod.FACTOR
                        e["efectos"] = list(e["efectos"]) + ["bengalas y chaff"]
                        gastos_mod.anotar(ctx.db, ctx.esc, d, "Contramedidas", contra_mod.nombre(d), 1, ctx.t)
                ctx.alerta("ataque", d.bando, f"{d.nombre}: misil antiaéreo enemigo en vuelo.", d.lat, d.lon, "critica")
            elif e["fase"] == "vuelo":
                e["fase"], e["hasta"] = "evaluacion", ctx.t + da_mod.EVALUACION_S
                if d is None or not aeronaves_mod.en_vuelo(d):
                    continue
                total = max(1, int(getattr(d, "aeronaves", 1) or 1))
                if ctx.esc.azar:
                    clave = f"{ctx.esc.semilla}:{bat.id}:{d.id}:{ctx.t:.0f}"
                    rng = random.Random(int.from_bytes(hashlib.sha256(clave.encode()).digest()[:8], "big"))
                    derribos = 1.0 if rng.random() < e["p"] else 0.0
                else:
                    derribos = e["p"]
                perdida = min(d.fuerza, derribos / total * 100.0)
                motor._perder(ctx, d, perdida)
                motor._colateral(ctx, bat, d, perdida)
                motor._registrar_combate(ctx, bat, d, None, 0.0, perdida, e["p"],
                                   f"{arma.nombre}: {e['por_salva']} misil(es), {e['aspecto']}; " + "; ".join(e["efectos"]))
                if derribos >= 1.0 or perdida >= d.fuerza - 0.05:
                    texto = f"{arma.nombre} de {bat.nombre} derribó a {d.nombre}" if perdida >= d.fuerza - 0.05 \
                        else f"{arma.nombre} de {bat.nombre} derribó una aeronave de {d.nombre}"
                elif derribos > 0:
                    texto = f"{arma.nombre} de {bat.nombre} alcanzó a {d.nombre} (−{perdida:.0f} puntos de fuerza)"
                else:
                    texto = f"{arma.nombre} de {bat.nombre} falló contra {d.nombre}"
                ctx.evento("combate", bat.bando, texto + ".", d.lat, d.lon)
                if perdida > 0:
                    ctx.evento("combate", d.bando, f"{d.nombre} fue alcanzado por la defensa aérea enemiga (−{perdida:.0f} puntos).")
            else:  # evaluacion terminada: el canal queda libre
                enf.remove(e)
        # 2) recargar lanzadores vacios desde la reserva (ocupa un canal)
        for a in s.armas:
            if (listos[a.id] < a.por_blanco and reserva[a.id] > 0 and listos[a.id] < a.cargados
                    and not any(e["fase"] == "recarga" and e["arma"] == a.id for e in enf) and len(enf) < max(1, s.canales)):
                enf.append({"fase": "recarga", "arma": a.id, "hasta": ctx.t + a.recarga_min * 60.0})
                ctx.evento("combate", bat.bando, f"{bat.nombre} recarga {a.nombre} desde su reserva ({a.recarga_min:.0f} min).")
        # 3) nuevos blancos con canales libres
        libres = max(1, s.canales) - len(enf)
        orden = ctx.orden_de(bat)
        doct = ctx.doctrina(bat)
        automatico = ctx.esc.fuego_automatico and bat.fuego_libre is not False and (
            doct["armas_aire"] != "retenido" or bool(ctx.zona_armada.get(bat.bando)))
        if libres > 0 and (automatico or (orden is not None and orden.tipo == "atacar")):
            quieta = ctx.t - ctx.mundo.movio_en.get(bat.id, -1e9)
            if quieta >= (s.repliegue_min + s.despliegue_min) * 60.0:
                ocupados = {e.get("blanco") for e in enf}
                blancos = _amenazas_aereas(ctx, bat, max(a.alcance_max_km for a in s.armas), linea_de_vista=True)
                ordenado = orden.objetivo_unidad_id if orden is not None and orden.tipo == "atacar" else None
                # por su cuenta, solo contra lo que la doctrina autoriza (el blanco ordenado, siempre)
                blancos = [x for x in blancos if x.id == ordenado or (automatico and ctx.autoriza(bat, x, "aire"))]
                if ordenado is not None:
                    blancos.sort(key=lambda x: x.id != ordenado)
                forzada = da_mod.arma_elegida(bat, s)
                for d in blancos:
                    if libres <= 0:
                        break
                    if d.id in ocupados:
                        continue
                    dist = geo.distancia_km(bat.lat, bat.lon, d.lat, d.lon)
                    altura = relieve.altura_sobre_terreno(d)
                    arma, _ = da_mod.elegir_arma(s, forzada, dist, altura, radar_ok, radio_radar, listos, {k: 0 for k in reserva})
                    if arma is None:
                        continue
                    f_asp, aspecto = da_mod.factor_aspecto(bat, ctx.mundo.pos_previa.get(d.id), (d.lat, d.lon))
                    if dist > arma.alcance_max_km * f_asp * doctrina_mod.distancia_para(doct, d) / 100.0:
                        continue
                    cx = catalogo.obtener(d.clase, d.tipo)
                    tripulada = not (cx.dron or cx.misil or cx.se_consume)
                    pk, efectos, _ = da_mod.pk_efectivo(arma, d, interferida=interferida, noche=noche, tripulada=tripulada,
                                                        firma=catalogo.firma(d), altura_m=altura)
                    pk *= sistemas_mod.factor(bat, "armas")  # armas dañadas (engine/sistemas.py)
                    cercano = dist <= arma.alcance_max_km * da_mod.ZONA_CERCANA
                    por_salva = min(listos[arma.id], arma.por_blanco if cercano or arma.tipo == "canon" else 1)
                    tiros = doctrina_mod.tiros_para(doct, d)  # por tipo de blanco, o lo general (engine/doctrina.py)
                    if tiros and arma.tipo != "canon":  # la doctrina fija los misiles por salva
                        por_salva = min(listos[arma.id], tiros)
                    if por_salva <= 0:
                        continue
                    traza_propia = vision.detecta(bat, d, ctx.terreno, ctx.clima, ctx.ge)
                    enf.append({"fase": "reaccion", "arma": arma.id, "blanco": d.id, "por_salva": por_salva,
                                "p": 1.0 - (1.0 - pk) ** por_salva, "efectos": efectos, "aspecto": aspecto,
                                "tripulada": tripulada,
                                "hasta": ctx.t + s.reaccion_s + (0.0 if traza_propia else da_mod.REACCION_CUE_S)})
                    libres -= 1
        if cambio:
            da_mod.guardar_cargas(bat, listos, reserva)
            usados = sum(a.cargados + a.reserva for a in s.armas) - sum(listos.values()) - sum(reserva.values())
            total = sum(a.cargados + a.reserva for a in s.armas)
            if total:
                bat.municion = max(0.0, 100.0 * (1 - usados / total))
