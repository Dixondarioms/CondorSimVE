"""Ciberdefensa (Cóndor): ciberataques de la C-E contra la red de radares o las comunicaciones del enemigo, postura
de ciberdefensa reforzada y restauración de los sistemas afectados.

- Un bando ataca si tiene una célula ciber: una unidad de guerra electrónica o un centro de comunicaciones activo.
  Entre un ataque y el siguiente espera ESPERA_ATAQUE_S.
- «radares»: los sensores de los radares y de la defensa aérea del bando atacado rinden el 40 % durante 45 min.
  «comunicaciones»: sus unidades quedan sin comunicaciones 30 min (salen del enlace de datos y sus órdenes se
  demoran, engine/sistemas.py).
- El ataque tiene EXITO de probabilidad; con la postura «reforzada» del defensor, EXITO_REFORZADA. El defensor se
  entera de un ataque que le hizo efecto y, si estaba reforzado, también del que rechazó.
- Con la postura reforzada la célula está ocupada defendiendo: el bando no puede atacar.
- «Restaurar» acorta a la mitad lo que le falta a un efecto sufrido (una vez cada ESPERA_RESTAURAR_S).

Los efectos se aplican en sistemas.factor (sensores y comunicaciones) a través de un registro por escenario que
se fija en cada paso del motor y al armar el estado (fijar). Cifras didácticas, ajustables.
"""

from __future__ import annotations

import hashlib
import json
import random

TIPOS = {
    "radares": {"nombre": "Red de radares", "sistema": "sensores", "factor": 0.4, "duracion_s": 45 * 60.0,
                "clases": ("radar", "antiaerea", "artilleria_antiaerea", "antiaerea_portatil", "alerta_temprana")},
    "comunicaciones": {"nombre": "Comunicaciones", "sistema": "comunicaciones", "factor": 0.0, "duracion_s": 30 * 60.0,
                       "clases": None},  # None: todas las unidades del bando
}
CELULA = ("guerra_electronica", "centro_comunicaciones")
EXITO = 0.6
EXITO_REFORZADA = 0.3
ESPERA_ATAQUE_S = 30 * 60.0
ESPERA_RESTAURAR_S = 30 * 60.0
POSTURAS = ("normal", "reforzada")
BANDOS = ("azul", "rojo")

# (escenario_id) -> {(bando, sistema): [(clases|None, factor)]}: lo consulta sistemas.factor
_ACTIVOS: dict[int, dict] = {}


def _otro(bando: str) -> str:
    return "rojo" if bando == "azul" else "azul"


def datos(esc) -> dict:
    try:
        d = json.loads(getattr(esc, "ciber_json", None) or "{}")
    except ValueError:
        d = {}
    d = d if isinstance(d, dict) else {}
    d.setdefault("postura", {b: "normal" for b in BANDOS})
    d.setdefault("efectos", [])
    d.setdefault("ataques", [])
    d.setdefault("proximo", {b: 0.0 for b in BANDOS})
    d.setdefault("restaurar", {b: 0.0 for b in BANDOS})
    return d


def _guardar(esc, d: dict) -> None:
    esc.ciber_json = json.dumps(d, ensure_ascii=False)


def _ahora(esc) -> float:
    return float(getattr(esc, "sim_segundos", 0.0) or 0.0)


def activos(esc) -> list[dict]:
    t = _ahora(esc)
    return [e for e in datos(esc)["efectos"] if e["hasta"] > t]


def fijar(esc) -> None:
    """Registro de los efectos vigentes del escenario (lo consulta sistemas.factor)."""
    reg: dict = {}
    for e in activos(esc):
        tipo = TIPOS[e["tipo"]]
        reg.setdefault((e["objetivo"], tipo["sistema"]), []).append((tipo["clases"], tipo["factor"]))
    if reg:
        _ACTIVOS[esc.id] = reg
    else:
        _ACTIVOS.pop(esc.id, None)


def factor(u, sistema: str) -> float:
    """Lo que conserva el `sistema` de `u` por los ciberataques vigentes contra su bando (1 = nada)."""
    reg = _ACTIVOS.get(getattr(u, "escenario_id", None))
    if not reg:
        return 1.0
    f = 1.0
    for clases, k in reg.get((getattr(u, "bando", ""), sistema), ()):
        if clases is None or getattr(u, "clase", "") in clases:
            f = min(f, k)
    return f


def tiene_celula(unidades, bando: str) -> bool:
    return any(u.bando == bando and u.estado == "activa" and u.clase in CELULA for u in unidades)


def error_de_ataque(esc, unidades, bando: str, tipo: str) -> str | None:
    if tipo not in TIPOS:
        return "Elija la red de radares o las comunicaciones del enemigo."
    if not tiene_celula(unidades, bando):
        return "El bando no tiene célula ciber: hace falta una unidad de guerra electrónica o un centro de comunicaciones activo."
    d = datos(esc)
    if d["postura"].get(bando) == "reforzada":
        return "Con la ciberdefensa reforzada la célula está ocupada defendiendo: vuelva a la postura normal para atacar."
    falta = d["proximo"].get(bando, 0.0) - _ahora(esc)
    if falta > 0:
        return f"La célula ciber todavía prepara el próximo ataque: faltan {round(falta / 60)} min."
    return None


def atacar(esc, bando: str, tipo: str, rng: random.Random | None = None) -> tuple[bool, list[tuple[str, str]]]:
    """Lanza el ataque (ya validado). Devuelve (exito, [(bando, texto)] para los eventos)."""
    d = datos(esc)
    t = _ahora(esc)
    objetivo = _otro(bando)
    reforzada = d["postura"].get(objetivo) == "reforzada"
    if rng is None:
        h = hashlib.sha256(f"{getattr(esc, 'semilla', 0)}:ciber:{bando}:{tipo}:{round(t)}".encode()).digest()
        rng = random.Random(int.from_bytes(h[:8], "big"))
    exito = rng.random() < (EXITO_REFORZADA if reforzada else EXITO)
    info = TIPOS[tipo]
    d["proximo"][bando] = t + ESPERA_ATAQUE_S
    d["ataques"].append({"bando": bando, "tipo": tipo, "t": t, "exito": exito})
    textos = []
    minutos = round(info["duracion_s"] / 60)
    if exito:
        d["efectos"].append({"id": len(d["ataques"]), "tipo": tipo, "objetivo": objetivo, "autor": bando,
                             "desde": t, "hasta": t + info["duracion_s"]})
        textos.append((bando, f"Ciberataque contra {info['nombre'].lower()} del enemigo: exitoso, efecto por {minutos} min."))
        textos.append((objetivo, f"Ciberataque enemigo: {info['nombre'].lower()} afectada por unos {minutos} min. "
                                 "La C-E puede restaurarla."))
    else:
        textos.append((bando, f"Ciberataque contra {info['nombre'].lower()} del enemigo: fracasó."))
        if reforzada:
            textos.append((objetivo, f"La ciberdefensa rechazó un ataque enemigo contra {info['nombre'].lower()}."))
    d["efectos"] = [e for e in d["efectos"] if e["hasta"] > t]  # los vencidos ya no hacen falta
    _guardar(esc, d)
    fijar(esc)
    return exito, textos


def poner_postura(esc, bando: str, postura: str) -> str:
    if postura not in POSTURAS:
        raise ValueError(postura)
    d = datos(esc)
    d["postura"][bando] = postura
    _guardar(esc, d)
    return ("Ciberdefensa reforzada: los ataques enemigos tienen la mitad de éxito, pero la célula no puede atacar."
            if postura == "reforzada" else "Ciberdefensa en postura normal: la célula puede volver a atacar.")


def error_de_restaurar(esc, bando: str, efecto_id: int) -> str | None:
    d = datos(esc)
    e = next((x for x in activos(esc) if x["id"] == efecto_id and x["objetivo"] == bando), None)
    if e is None:
        return "Ese efecto ya terminó o no es de su bando."
    falta = d["restaurar"].get(bando, 0.0) - _ahora(esc)
    if falta > 0:
        return f"Los técnicos todavía trabajan en la última restauración: faltan {round(falta / 60)} min."
    return None


def restaurar(esc, bando: str, efecto_id: int) -> str:
    d = datos(esc)
    t = _ahora(esc)
    for e in d["efectos"]:
        if e["id"] == efecto_id and e["objetivo"] == bando and e["hasta"] > t:
            e["hasta"] = t + (e["hasta"] - t) / 2.0
            d["restaurar"][bando] = t + ESPERA_RESTAURAR_S
            _guardar(esc, d)
            fijar(esc)
            return f"Restauración en curso: {TIPOS[e['tipo']]['nombre'].lower()} vuelve en {round((e['hasta'] - t) / 60)} min."
    return "Ese efecto ya terminó."


def publico(esc, unidades, rol: str) -> dict:
    """Lo que ve cada bando (y el director, los dos)."""
    d = datos(esc)
    t = _ahora(esc)
    bandos = [rol] if rol in BANDOS else list(BANDOS)
    out = {}
    for b in bandos:
        out[b] = {
            "postura": d["postura"].get(b, "normal"),
            "celula": tiene_celula(unidades, b),
            "ataque_en_min": max(0, round((d["proximo"].get(b, 0.0) - t) / 60)),
            "restaurar_en_min": max(0, round((d["restaurar"].get(b, 0.0) - t) / 60)),
            "sufridos": [{"id": e["id"], "tipo": e["tipo"], "nombre": TIPOS[e["tipo"]]["nombre"],
                          "resta_min": max(1, round((e["hasta"] - t) / 60))} for e in activos(esc) if e["objetivo"] == b],
            "lanzados": [{"tipo": a["tipo"], "nombre": TIPOS[a["tipo"]]["nombre"], "exito": a["exito"],
                          "hace_min": round((t - a["t"]) / 60)} for a in d["ataques"] if a["bando"] == b][-5:],
        }
    return out
