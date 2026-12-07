"""Clases de abastecimiento (I a X), como en la doctrina logistica: que lleva cada unidad, que guarda cada base y que
pasa cuando falta. Lo conduce la reparticion A-4 (Logistica).

- Las unidades llevan, en %, las clases que consumen por si mismas: I (viveres y agua), II (vestuario y equipo
  individual), VI (articulos personales), VIII (material sanitario) y IX (repuestos). La III (combustible) y la V
  (municion) son las de siempre (`combustible` y `municion`, ver engine/logistica.py).
- Las bases y depositos guardan existencias (puntos: 100 llenan una unidad) de las diez clases: la III y la V en
  `stock_combustible` y `stock_municion`; las demas en `existencias_clases_json`.
- Los convoyes cargan las clases segun la mezcla que fija la A-4 (`mezcla_json`): por cada punto de carga llevan
  PUNTOS_POR_CARGA puntos de existencias repartidos segun la mezcla. Por defecto, 2 de III, 2 de V (como antes) y 2
  repartidos entre las demas.

Efectos de la falta (factor_combate, factor_bajas, factor_velocidad, factor_fallas, desgaste):
- I: con menos de 25 % la unidad combate peor; sin viveres pierde fuerza (hambre y deshidratacion).
- II y VI: la moral; con menos de 20 % la unidad combate un poco peor.
- VIII: sin material sanitario hay mas bajas en combate; las perdidas gastan esta clase.
- IX: sin repuestos los vehiculos se averian (menos velocidad) y las aeronaves fallan mas a menudo.
- IV: las bases la gastan al reparar la pista y las instalaciones con ingenieros; sin ella, solo la reparacion propia.
- VII: equipos mayores de reemplazo: una unidad de tierra a alcance de una base recupera fuerza gastando esta clase.
- X: material de apoyo a la poblacion (asuntos civiles): se planifica, se transporta y se entrega con los convoyes;
  no cambia el combate.
"""

import json
from dataclasses import dataclass

TODAS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
EN_UNIDAD = ("I", "II", "VI", "VIII", "IX")  # las que lleva cada unidad en % (ademas de III y V)
EN_COLUMNA = {"III": "combustible", "V": "municion"}  # las de siempre, en sus propias columnas


@dataclass(frozen=True)
class Clase:
    id: str
    nombre: str
    contenido: str
    efecto: str
    peso_deposito: float  # existencias maximas e iniciales de la base, como fraccion de las de combustible
    reposicion: float  # reposicion de un deposito por turno, como fraccion de la de combustible


CLASES: dict[str, Clase] = {c.id: c for c in [
    Clase("I", "Subsistencia", "Víveres, raciones y agua",
          "Con menos de 25 % la unidad combate peor; sin víveres pierde fuerza.", 1.0, 0.6),
    Clase("II", "Vestuario y equipo", "Vestuario, equipo individual, herramientas y material de campaña",
          "Con menos de 20 % baja la moral: combate un poco peor.", 0.4, 0.2),
    Clase("III", "Combustibles y lubricantes", "Combustible, aceites y grasas",
          "Sin combustible no se mueve ni despega.", 1.0, 1.0),
    Clase("IV", "Construcción y fortificación", "Materiales de construcción, fortificación y barreras",
          "Los ingenieros la gastan al reparar pistas e instalaciones; sin ella solo hay reparación propia.", 0.5, 0.3),
    Clase("V", "Munición", "Munición, misiles, bombas y explosivos",
          "Sin munición no combate.", 1.0, 1.0),
    Clase("VI", "Artículos personales", "Artículos de higiene, cantina y bienestar",
          "Con menos de 20 % baja la moral: combate un poco peor.", 0.3, 0.2),
    Clase("VII", "Equipos mayores", "Vehículos, armas y sistemas completos de reemplazo",
          "Una unidad de tierra junto a una base recupera fuerza (reemplazos) gastando esta clase.", 0.3, 0.1),
    Clase("VIII", "Sanidad", "Material médico y sanitario",
          "Sin material sanitario hay más bajas en combate.", 0.4, 0.3),
    Clase("IX", "Repuestos", "Repuestos y componentes para el mantenimiento",
          "Sin repuestos los vehículos se averían (menos velocidad) y las aeronaves fallan más.", 0.5, 0.3),
    Clase("X", "Asuntos civiles", "Material para apoyo a la población y programas no militares",
          "Se planifica y se entrega a la población; no cambia el combate.", 0.2, 0.1),
]}

# consumo por hora (% de lo que lleva la unidad) segun su tipo: autonomia de unos 3 dias de viveres, 10 de vestuario,
# 7 de articulos personales; los repuestos se gastan sobre todo al moverse (o volar)
CONSUMO_H = {
    "terrestre": {"I": 100 / 72, "II": 100 / 240, "VI": 100 / 168, "VIII": 100 / 480, "IX": 100 / 240},
    "naval": {"I": 100 / 168, "II": 100 / 480, "VI": 100 / 336, "VIII": 100 / 720, "IX": 100 / 360},
    "aerea": {"I": 0.0, "II": 0.0, "VI": 0.0, "VIII": 0.0, "IX": 100 / 120},
}
IX_EXTRA_EN_MARCHA_H = 100 / 96  # repuestos de mas por hora que la unidad pasa en marcha o en vuelo
VIII_POR_PUNTO_DE_FUERZA = 1.5  # % de material sanitario por cada punto de fuerza perdido en combate
HAMBRE_H = 1.0  # puntos de fuerza por hora que pierde una unidad sin viveres
REABASTECIMIENTO_H = 50.0  # % por hora que una base o un convoy entregan de cada clase (como combustible y municion)
REEMPLAZO_H = 3.0  # puntos de fuerza por hora que recupera una unidad de tierra junto a una base con clase VII
VII_POR_PUNTO = 4.0  # existencias de clase VII por punto de fuerza recuperado
IV_POR_PUNTO_REPARADO = 2.0  # existencias de clase IV por % de pista o instalacion reparado con ingenieros

PUNTOS_POR_CARGA = 6.0  # puntos de existencias que mueve cada punto de carga de un convoy
MEZCLA_POR_DEFECTO = {"III": 2.0, "V": 2.0, "I": 0.8, "VIII": 0.3, "IX": 0.4, "II": 0.2, "VI": 0.1, "IV": 0.1,
                      "VII": 0.1, "X": 0.0}


# ---------------------------------------------------------------------------------------------------- unidades
def lleva_clases(u) -> bool:
    """Las unidades de tierra, navales y aereas llevan clases; las bases guardan existencias."""
    return u.tipo in ("terrestre", "naval", "aerea")


def niveles(u) -> dict:
    """% de cada clase que lleva la unidad (las que faltan en el JSON, llenas)."""
    try:
        d = json.loads(u.clases_json) if getattr(u, "clases_json", None) else {}
    except (TypeError, ValueError):
        d = {}
    return {c: max(0.0, min(100.0, float(d.get(c, 100.0)))) for c in EN_UNIDAD}


def nivel(u, c: str) -> float:
    if c in EN_COLUMNA:
        return float(getattr(u, EN_COLUMNA[c]))
    return niveles(u)[c]


def poner_niveles(u, valores: dict) -> None:
    u.clases_json = json.dumps({c: round(max(0.0, min(100.0, v)), 2) for c, v in valores.items() if c in EN_UNIDAD})


def factor_combate(u) -> float:
    """Multiplicador del ataque segun viveres y moral (II y VI)."""
    if not lleva_clases(u) or u.tipo == "aerea":
        return 1.0
    n = niveles(u)
    f = 1.0
    if n["I"] <= 0:
        f *= 0.6
    elif n["I"] < 25:
        f *= 0.8
    for c in ("II", "VI"):
        if n[c] < 20:
            f *= 0.95
    return f


def factor_bajas(u) -> float:
    """Multiplicador de las perdidas propias: sin material sanitario mas heridos no se recuperan."""
    if not lleva_clases(u) or u.tipo == "aerea":
        return 1.0
    v = niveles(u)["VIII"]
    return 1.2 if v <= 0 else 1.1 if v < 20 else 1.0


def factor_velocidad(u) -> float:
    """Multiplicador de la velocidad de un vehiculo o buque segun sus repuestos (las aeronaves fallan, ver abajo)."""
    if not lleva_clases(u) or u.tipo == "aerea":
        return 1.0
    v = niveles(u)["IX"]
    return 0.6 if v <= 0 else 0.85 if v < 20 else 1.0


def factor_fallas(u) -> float:
    """Multiplicador de la probabilidad de falla en vuelo de una aeronave segun sus repuestos."""
    if not lleva_clases(u):
        return 1.0
    v = niveles(u)["IX"]
    return 2.0 if v <= 0 else 1.5 if v < 20 else 1.0


def consumir(u, horas: float, en_marcha: bool) -> dict:
    """Consumo de `horas` de las clases que lleva la unidad. Devuelve las clases que se acabaron en este paso."""
    if not lleva_clases(u) or horas <= 0 or u.estado != "activa":
        return {}
    tasas = CONSUMO_H.get(u.tipo, {})
    n = niveles(u)
    acabadas = {}
    for c in EN_UNIDAD:
        gasto = tasas.get(c, 0.0) * horas + (IX_EXTRA_EN_MARCHA_H * horas if c == "IX" and en_marcha else 0.0)
        if gasto <= 0:
            continue
        antes = n[c]
        n[c] = max(0.0, antes - gasto)
        if antes > 0 and n[c] <= 0:
            acabadas[c] = True
    poner_niveles(u, n)
    return acabadas


def gastar_por_perdidas(u, puntos: float) -> None:
    """Las perdidas en combate gastan material sanitario (los heridos)."""
    if not lleva_clases(u) or u.tipo == "aerea" or puntos <= 0:
        return
    n = niveles(u)
    n["VIII"] = max(0.0, n["VIII"] - puntos * VIII_POR_PUNTO_DE_FUERZA)
    poner_niveles(u, n)


def desgaste(u, horas: float) -> float:
    """Fuerza que pierde la unidad en `horas` por falta de viveres (0 si tiene)."""
    if not lleva_clases(u) or u.tipo == "aerea" or u.estado != "activa":
        return 0.0
    return HAMBRE_H * horas if niveles(u)["I"] <= 0 else 0.0


def faltantes(u) -> list[str]:
    """Clases que la unidad tiene por debajo de 25 % (para el estado y los avisos)."""
    if not lleva_clases(u):
        return []
    n = niveles(u)
    return [c for c in EN_UNIDAD if n[c] < 25 and not (u.tipo == "aerea" and c != "IX")]


# ---------------------------------------------------------------------------------------------------- bases
def _stock_de(b):
    from app.engine import logistica  # importacion tardia: logistica usa este modulo

    return logistica


def maximo(b, c: str) -> float:
    lg = _stock_de(b)
    return lg.maximo(b) * CLASES[c].peso_deposito


def existencias(b) -> dict:
    """Existencias de las diez clases de una base (las que no tiene registradas: las iniciales)."""
    from app.engine import catalogo

    lg = _stock_de(b)
    try:
        d = json.loads(b.existencias_clases_json) if getattr(b, "existencias_clases_json", None) else {}
    except (TypeError, ValueError):
        d = {}
    out = {}
    for c in TODAS:
        if c in EN_COLUMNA:
            out[c] = lg.stock(b, EN_COLUMNA[c])
        else:
            inicial = min(lg.STOCK_INICIAL, catalogo.obtener(b.clase, b.tipo).stock_max or lg.STOCK_INICIAL) * CLASES[c].peso_deposito
            out[c] = max(0.0, float(d.get(c, inicial)))
    return out


def cambiar(b, c: str, delta: float) -> float:
    """Suma `delta` a las existencias de la clase `c` (entre 0 y el maximo). Devuelve lo que cambio de verdad."""
    lg = _stock_de(b)
    if c in EN_COLUMNA:
        antes = lg.stock(b, EN_COLUMNA[c])
        lg.cambiar_stock(b, EN_COLUMNA[c], delta)
        return lg.stock(b, EN_COLUMNA[c]) - antes
    ex = existencias(b)
    antes = ex[c]
    ex[c] = max(0.0, min(maximo(b, c), antes + delta))
    b.existencias_clases_json = json.dumps({k: round(v, 2) for k, v in ex.items() if k not in EN_COLUMNA})
    return ex[c] - antes


def reponer(b, fraccion: float = 1.0) -> None:
    """Reposicion de un deposito de las clases que no son III ni V (esas las repone engine/logistica.reponer)."""
    from app.engine import catalogo

    r = catalogo.obtener(b.clase, b.tipo).reposicion_turno * fraccion
    if r:
        for c in TODAS:
            if c not in EN_COLUMNA:
                cambiar(b, c, r * CLASES[c].reposicion)


def reabastecer_unidad(u, b, fraccion: float) -> dict:
    """Una base (o portaaviones) da a la unidad las clases que le faltan. Devuelve {clase: % entregado}."""
    if not lleva_clases(u):
        return {}
    n = niveles(u)
    dado = {}
    for c in EN_UNIDAD:
        quiere = min(REABASTECIMIENTO_H * fraccion, 100.0 - n[c])
        if quiere <= 0.05:
            continue
        dar = min(quiere, existencias(b)[c])
        if dar > 0.05:
            cambiar(b, c, -dar)
            n[c] += dar
            dado[c] = dar
    if dado:
        poner_niveles(u, n)
    return dado


def reemplazos(u, b, fraccion: float) -> float:
    """Equipos mayores (VII): una unidad de tierra dañada junto a la base recupera fuerza. Devuelve los puntos."""
    if u.tipo != "terrestre" or u.fuerza >= 100 or u.estado != "activa":
        return 0.0
    puntos = min(REEMPLAZO_H * fraccion, 100.0 - u.fuerza, existencias(b)["VII"] / VII_POR_PUNTO)
    if puntos <= 0.05:
        return 0.0
    cambiar(b, "VII", -puntos * VII_POR_PUNTO)
    return puntos


def gastar_construccion(b, porcentaje: float) -> float:
    """Clase IV que gasta una reparacion con ingenieros de `porcentaje` %. Devuelve la fraccion que se pudo pagar."""
    if porcentaje <= 0:
        return 1.0
    necesita = porcentaje * IV_POR_PUNTO_REPARADO
    hay = existencias(b)["IV"]
    pagado = min(necesita, hay)
    cambiar(b, "IV", -pagado)
    return pagado / necesita


# ---------------------------------------------------------------------------------------------------- convoyes
def mezcla(conv) -> dict:
    """Puntos de existencias de cada clase por punto de carga del convoy (fijados por la A-4; suman PUNTOS_POR_CARGA)."""
    try:
        d = json.loads(conv.mezcla_json) if getattr(conv, "mezcla_json", None) else None
    except (TypeError, ValueError):
        d = None
    if not d:
        return dict(MEZCLA_POR_DEFECTO)
    return normalizar_mezcla(d)


def normalizar_mezcla(d: dict) -> dict:
    """Mezcla en proporciones cualesquiera (p. ej. %) -> puntos por carga que suman PUNTOS_POR_CARGA."""
    limpia = {c: max(0.0, float(d.get(c, 0) or 0)) for c in TODAS}
    total = sum(limpia.values())
    if total <= 0:
        return dict(MEZCLA_POR_DEFECTO)
    return {c: PUNTOS_POR_CARGA * v / total for c, v in limpia.items()}


def porcentajes(m: dict) -> dict:
    total = sum(m.values()) or 1.0
    return {c: round(100 * m.get(c, 0.0) / total, 1) for c in TODAS}


def carga_disponible(b, carga: float, m: dict) -> float:
    """Cuanta carga puede llevarse el convoy: la limitan las clases principales de la mezcla (las que pesan 1 punto o
    mas por carga); de las menores se lleva lo que haya."""
    ex = existencias(b)
    lim = carga
    for c, p in m.items():
        if p >= 1.0:
            lim = min(lim, ex[c] / p)
    return max(0.0, lim)


def retirar_carga(b, carga: float, m: dict) -> None:
    for c, p in m.items():
        if p > 0:
            cambiar(b, c, -carga * p)


def carga_que_admite(b, carga: float, m: dict) -> float:
    ex = existencias(b)
    lim = carga
    for c, p in m.items():
        if p >= 1.0:
            lim = min(lim, (maximo(b, c) - ex[c]) / p)
    return max(0.0, lim)


def depositar_carga(b, carga: float, m: dict) -> None:
    for c, p in m.items():
        if p > 0:
            cambiar(b, c, carga * p)


def entregar_en_marcha(conv, r, fraccion: float, porcentaje_h: float) -> None:
    """Un convoy junto a una unidad le da las clases que lleva en su mezcla (ademas del combustible y la municion)."""
    if not lleva_clases(r):
        return
    m = mezcla(conv)
    n = niveles(r)
    for c in EN_UNIDAD:
        if m.get(c, 0) > 0:
            n[c] = min(100.0, n[c] + porcentaje_h * fraccion)
    poner_niveles(r, n)


# ---------------------------------------------------------------------------------------------------- publico
def publico_unidad(u) -> dict | None:
    return {c: round(v, 1) for c, v in niveles(u).items()} if lleva_clases(u) else None


def publico_base(b) -> dict:
    ex = existencias(b)
    return {c: {"existencias": round(ex[c]), "maximo": round(maximo(b, c) if c not in EN_COLUMNA else _stock_de(b).maximo(b))}
            for c in TODAS}


def catalogo_publico() -> list[dict]:
    return [{"id": c.id, "nombre": c.nombre, "contenido": c.contenido, "efecto": c.efecto,
             "en_unidad": c.id in EN_UNIDAD or c.id in EN_COLUMNA} for c in CLASES.values()]
