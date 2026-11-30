"""Ataques en tiempo real: misil por misil en el aire (aire-aire) y arma por arma contra las unidades de tierra (bombas, misiles, cohetes; el antirradiacion contra el radar).

Separado de engine/tiempo_real.py (el motor): usa sus funciones comunes como `motor.nombre`; tiempo_real vuelve a
exportar estos nombres, asi se los sigue encontrando alli."""

from __future__ import annotations

import hashlib
import random

from app.engine import apresto as apresto_mod
from app.engine import armas as armas_mod
from app.engine import bases as bases_mod
from app.engine import catalogo
from app.engine import clima as clima_mod
from app.engine import contramedidas as contra_mod
from app.engine import defensa_aerea as da_mod
from app.engine import gastos as gastos_mod
from app.engine import geo
from app.engine import ota as ota_mod
from app.engine import relieve
from app.engine import sistemas as sistemas_mod
from app.engine import zonas as zonas_mod
from app.models.orden import Orden
from app.models.unidad import Unidad
from app.terreno import FACTOR_DEFENSA
from app.engine import tiempo_real as motor


# ------------------------------------------------------------------------------------ ataque a unidades de tierra
# Una unidad de tierra son sus elementos (vehiculos, piezas, lanzadores, grupos de combate): cada impacto de una bomba,
# un misil o un cohete destruye mas o menos uno. Asi el daño de un ataque aereo o de un misil depende de cuantas armas
# pegan, no de una hora entera de la tabla de combate (que hacia perder 15 a 20 % por pasada).
ELEMENTOS_POR_ESCALON = {"equipo": 2, "escuadra": 3, "seccion": 4, "peloton": 4, "compania": 12, "batallon": 40,
                         "regimiento": 80, "brigada": 120, "division": 300}


ELEMENTOS_POR_CLASE = {"radar": 3, "guerra_electronica": 6, "lanzador_misiles": 6, "lanzador_balistico": 4,
                       "antiaerea_portatil": 2}


ELEMENTOS_POR_MISIL = 1.5  # un misil de crucero o balistico (cabeza grande) destruye un poco mas que una bomba


def blanco_por_elementos(d) -> bool:
    """Unidad de tierra (no una base ni una instalacion: esas tienen sus partes y la tabla)."""
    return d.tipo == "terrestre" and not catalogo.obtener(d.clase, d.tipo).infraestructura


def elementos(d) -> int:
    """Cuantos elementos tiene la unidad: los vehiculos de su sistema de defensa aerea, o segun su escalon."""
    s = da_mod.sistema(d)
    if s is not None and s.total_vehiculos:  # propiedad: los vehiculos de la bateria
        return int(s.total_vehiculos)
    if (d.clase or "") in ELEMENTOS_POR_CLASE:
        return ELEMENTOS_POR_CLASE[d.clase]
    escalon = d.echelon or catalogo.obtener(d.clase, d.tipo).escalon
    return ELEMENTOS_POR_ESCALON.get(escalon, 6)


def _pasada_superficie(ctx: motor._Ctx, a: Unidad, d: Unidad, orden: Orden | None, arma: str, recarga_s: float) -> str:
    """Pasada de ataque contra una unidad de tierra, arma por arma: cada bomba, misil o cohete tiene su probabilidad
    de impacto (armas.PK, en combate la mitad: defensa_aerea.FACTOR_COMBATE), que baja con la cobertura del terreno
    (bosque, ciudad, montaña) y, para las armas no guiadas, con el mal tiempo; cada impacto destruye un elemento de la
    unidad (1/elementos de su fuerza). La aeronave no pierde fuerza por atacar: la defensa del blanco es su antiaerea."""
    tiradas = armas_mod.gastar(a, arma)
    if tiradas <= 0:
        return ""
    terreno = ctx.terreno.clase(d.lat, d.lon)
    guiada = bool((ota_mod.ARMAMENTO.get(arma) or (None, None, False))[2]) or armas_mod.tipo(arma) in ("as", "ar")
    pk = armas_mod.pk(arma) * da_mod.FACTOR_COMBATE / FACTOR_DEFENSA.get(terreno, 1.0)
    efectos = []
    if FACTOR_DEFENSA.get(terreno, 1.0) > 1.0:
        efectos.append(f"terreno {terreno} cubre x{1 / FACTOR_DEFENSA[terreno]:.2f}")
    if not guiada:
        clima = clima_mod.factor_ataque_aereo(ctx.clima, d.lat, d.lon)
        if clima < 1.0:
            pk *= clima
            efectos.append(f"mal tiempo x{clima:.2f}")
    gps = armas_mod.guia_gps(arma)  # el blanco dentro de una zona de interferencia de GPS (engine/zonas.py)
    if gps and zonas_mod.interfiere_gps(ctx.zonas, ctx.unidades, a, d.lat, d.lon) is not None:
        pk *= armas_mod.FACTOR_GPS[gps]
        efectos.append(f"GPS interferido x{armas_mod.FACTOR_GPS[gps]:.2f}")
    pk *= sistemas_mod.factor(a, "armas") * apresto_mod.factor_adiestramiento(ctx.esc, a.bando)
    pk = max(0.0, min(0.95, pk))
    if ctx.esc.azar:
        clave = f"{ctx.esc.semilla}:sup:{a.id}:{d.id}:{ctx.t:.0f}"
        rng = random.Random(int.from_bytes(hashlib.sha256(clave.encode()).digest()[:8], "big"))
        golpes = float(sum(1 for _ in range(tiradas) if rng.random() < pk))
    else:
        golpes = tiradas * pk
    n = elementos(d)
    if armas_mod.tipo(arma) == "ar":  # el antirradiacion va al radar: a lo sumo un elemento (el resto, radar ciego)
        golpes = min(golpes, 1.0)
    perd_d = min(d.fuerza, golpes * 100.0 / n)
    motor._perder(ctx, d, perd_d)
    if catalogo.opera_aeronaves(d) and perd_d > 0:
        bases_mod.aplicar_dano(d, perd_d, None)
    gastos_mod.arma_aerea(ctx.db, ctx.esc, a, arma, tiradas, ctx.t)
    motor._cambiar(ctx, a, "municion", armas_mod.municion_pct(a), "combate")
    nombre_arma = ota_mod.ARMAMENTO[arma][0]
    con = f" con {tiradas} {nombre_arma}"
    radar = _golpe_al_radar(ctx, a, d, arma, tiradas) if armas_mod.tipo(arma) == "ar" else ""
    a.recarga_hasta = ctx.t + recarga_s
    motor._registrar_combate(ctx, a, d, orden.id if orden is not None else None, 0.0, perd_d, pk,
                       f"{tiradas} {nombre_arma}, probabilidad por arma {pk:.0%}, {golpes:.1f} impacto(s) sobre "
                       f"{n} elementos" + (f"; {'; '.join(efectos)}" if efectos else "") + radar)
    texto = f"{a.nombre} atacó a {d.nombre}{con}: " + (f"−{perd_d:.0f} puntos de fuerza." if perd_d >= 0.5 else "sin daño apreciable.")
    motor._colateral(ctx, a, d, perd_d)
    ctx.evento("combate", a.bando, texto, d.lat, d.lon)
    if d.bando != a.bando:
        recibido = (f"{d.nombre} fue atacado desde el aire" + (f" por {a.nombre}" if ctx.visible_para(a, d.bando) else "")
                    + f": perdió {perd_d:.0f} puntos de fuerza.")
        ctx.evento("combate", d.bando, recibido, d.lat, d.lon)
        ctx.alerta("ataque", d.bando, recibido, d.lat, d.lon, "critica")
    return texto


def pk_aire_aire(ctx: motor._Ctx, a: Unidad, d: Unidad, arma: str) -> tuple[float, list[str]]:
    """Probabilidad de impacto de cada misil aire-aire contra `d` y lo que la afecto: el misil (armas.PK), el rendimiento
    en combate (defensa_aerea.FACTOR_COMBATE), el tipo de blanco (aviones grandes y drones, mas faciles; a muy baja
    altura, mas dificil), la distancia (lejos del tiro seguro el blanco puede virar y
    escapar: a todo el alcance, la mitad), la maniobra evasiva de una aeronave tripulada, la firma radar (furtivos), los
    daños de las armas del que tira y su adiestramiento."""
    # el tipo de blanco como para la defensa aerea, salvo los helicopteros: para el misil de un caza, que tira desde
    # arriba, un helicoptero a baja altura se pierde en el eco del terreno (abajo, FACTOR_COTA_BAJA_RADAR)
    factor_blanco = 1.0 if (d.clase or "").startswith("helicoptero") else da_mod.FACTOR_BLANCO.get(d.clase or "", 1.0)
    pk = armas_mod.pk(arma) * factor_blanco * da_mod.FACTOR_COMBATE
    efectos: list[str] = []
    if relieve.altura_sobre_terreno(d) < 100.0:
        pk *= da_mod.FACTOR_COTA_BAJA_RADAR
        efectos.append(f"blanco a muy baja altura x{da_mod.FACTOR_COTA_BAJA_RADAR:.2f}")
    alcance = armas_mod.alcance_arma(arma)
    if alcance > 0:
        fr = min(1.0, geo.distancia_km(a.lat, a.lon, d.lat, d.lon) / alcance)
        if fr > motor.TIRO_SEGURO:
            f = 1.0 - (fr - motor.TIRO_SEGURO)
            pk *= f
            efectos.append(f"tiro a gran distancia x{f:.2f}")
    cx = catalogo.obtener(d.clase, d.tipo)
    if not (cx.dron or cx.misil or cx.se_consume):
        pk *= da_mod.FACTOR_EVASION["misil_radar"]
        efectos.append("maniobra evasiva")
    firma = catalogo.firma(d)
    if firma < 1.0:
        pk *= 0.5 + 0.5 * firma
        efectos.append(f"firma radar reducida x{0.5 + 0.5 * firma:.2f}")
    pk *= sistemas_mod.factor(a, "armas") * apresto_mod.factor_adiestramiento(ctx.esc, a.bando)
    return max(0.0, min(0.95, pk)), efectos


def _pasada_aire_aire(ctx: motor._Ctx, a: Unidad, d: Unidad, orden: Orden | None, arma: str, recarga_s: float) -> str:
    """Enfrentamiento aire-aire con misiles (como la defensa aerea): tiran las aeronaves que quedan en el grupo, a lo
    sumo armas.MISILES_POR_BLANCO por aeronave enemiga; cada misil tiene su probabilidad de impacto (pk_aire_aire, y
    las bengalas y el chaff del blanco la bajan) y cada aeronave derribada resta su parte de la fuerza del grupo. Quien
    tira no pierde fuerza por tirar: si el otro responde, es su propio enfrentamiento."""
    blancos = armas_mod.aeronaves_vivas(d)
    tiradores = armas_mod.aeronaves_vivas(a)
    if blancos <= 0 or tiradores <= 0:
        return ""
    tiradas = armas_mod.gastar(a, arma, maximo=min(tiradores, armas_mod.MISILES_POR_BLANCO * blancos))
    if tiradas <= 0:
        return ""
    pk, efectos = pk_aire_aire(ctx, a, d, arma)
    if contra_mod.usar(d):  # la aeronave atacada suelta bengalas y chaff
        pk *= contra_mod.FACTOR
        efectos.append(f"{d.nombre} soltó bengalas y chaff")
        gastos_mod.anotar(ctx.db, ctx.esc, d, "Contramedidas", contra_mod.nombre(d), 1, ctx.t)
    sorteo = None
    if ctx.esc.azar:
        clave = f"{ctx.esc.semilla}:{a.id}:{d.id}:{ctx.t:.0f}"
        sorteo = random.Random(int.from_bytes(hashlib.sha256(clave.encode()).digest()[:8], "big")).random
    derribos = armas_mod.derribos_aire_aire(pk, tiradas, blancos, sorteo)
    total = max(1, int(d.aeronaves or 1))
    perd_d = min(d.fuerza, derribos / total * 100.0)
    motor._perder(ctx, d, perd_d)
    gastos_mod.arma_aerea(ctx.db, ctx.esc, a, arma, tiradas, ctx.t)
    motor._cambiar(ctx, a, "municion", armas_mod.municion_pct(a), "combate")
    a.recarga_hasta = ctx.t + recarga_s
    nombre_arma = ota_mod.ARMAMENTO[arma][0]
    motor._registrar_combate(ctx, a, d, orden.id if orden is not None else None, 0.0, perd_d, pk,
                       f"{tiradas} {nombre_arma}, probabilidad por misil {pk:.0%}" + (f"; {'; '.join(efectos)}" if efectos else ""))
    if perd_d >= d.fuerza - 0.05:
        resultado = f"derribó a {d.nombre}"
    elif derribos >= 0.95:
        n = round(derribos)
        resultado = f"derribó {n} aeronave{'s' if n != 1 else ''} de {d.nombre}"
    elif perd_d >= 0.5:
        resultado = f"alcanzó a {d.nombre} (−{perd_d:.0f} puntos de fuerza)"
    else:
        resultado = f"falló contra {d.nombre}"
    texto = f"{a.nombre} tiró {tiradas} {nombre_arma} y {resultado}."
    motor._colateral(ctx, a, d, perd_d)
    ctx.evento("combate", a.bando, texto, d.lat, d.lon)
    if d.bando != a.bando:
        recibido = (f"{d.nombre} fue atacado con misiles" + (f" por {a.nombre}" if ctx.visible_para(a, d.bando) else "")
                    + (f": perdió {perd_d:.0f} puntos de fuerza." if perd_d >= 0.5 else ": los esquivó."))
        ctx.evento("combate", d.bando, recibido, d.lat, d.lon)
        ctx.alerta("ataque", d.bando, recibido, d.lat, d.lon, "critica")
    return texto


DANO_RADAR_ANTIRRADIACION = 80.0  # % de daño al radar de cada misil antirradiacion que le pega


def _golpe_al_radar(ctx: motor._Ctx, a: Unidad, d: Unidad, arma: str, tiradas: int) -> str:
    """Los misiles antirradiacion van al radar que emite: cada uno que pega (probabilidad de combate del arma) le hace
    DANO_RADAR_ANTIRRADIACION % a los sensores del blanco. Sin radar, una bateria no guia sus misiles por radar.
    Devuelve el texto para el registro del combate."""
    p = armas_mod.pk(arma) * da_mod.FACTOR_COMBATE
    if ctx.esc.azar:
        clave = f"{ctx.esc.semilla}:ar:{a.id}:{d.id}:{ctx.t:.0f}"
        rng = random.Random(int.from_bytes(hashlib.sha256(clave.encode()).digest()[:8], "big"))
        dano = DANO_RADAR_ANTIRRADIACION * sum(1 for _ in range(tiradas) if rng.random() < p)
    else:
        dano = DANO_RADAR_ANTIRRADIACION * (1.0 - (1.0 - p) ** tiradas)
    if dano <= 0.5:
        return "; los antirradiación no pegaron en el radar"
    if sistemas_mod.golpear(d, "sensores", dano):
        texto = f"{d.nombre}: radar fuera de servicio (misiles antirradiación de {a.nombre})."
        ctx.evento("combate", d.bando, texto, d.lat, d.lon)
        ctx.alerta("ataque", d.bando, texto, d.lat, d.lon, "critica")
        ctx.evento("combate", a.bando, f"{d.nombre} enemigo: radar fuera de servicio.", d.lat, d.lon)
        return "; radar fuera de servicio"
    return f"; radar dañado (+{min(dano, 100.0):.0f} %)"
