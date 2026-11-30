"""Doctrina y reglas de enfrentamiento del Cóndor (como en los simuladores de mando modernos).

Cada bando tiene su doctrina y cada unidad puede tener la suya; lo que la unidad no fija, lo hereda de su bando:

- armas_aire / armas_superficie (estado de las armas contra aeronaves y contra unidades de superficie):
    libre        tira solo contra cualquier enemigo detectado a su alcance;
    restringido  tira solo contra enemigos identificados (engine/contactos_vivo.py);
    retenido     no tira por su cuenta: solo con una orden de ataque.
  Por defecto, aire libre y superficie retenido (como el SIETE: patrullas y antiaerea tiran solas; en tierra y en el
  mar, solo con orden). Con superficie libre o restringido, una unidad sin orden tira contra lo que tiene a su alcance.
- disparos_por_blanco: misiles por salva de la defensa aerea (0 = segun el arma: 1 de lejos, la salva completa de cerca).
- distancia_pct: a que fraccion de su alcance maximo abre fuego (100, 75 o 50 %): mas cerca, mas probable el impacto.
- combustible_regreso: % de combustible con el que una aeronave deja lo que hace y vuelve a la base (bingo).
- regreso_sin_armas: una aeronave que agoto su armamento vuelve sola a la base (winchester).
- emcon (control de emisiones de los radares, engine/emcon.py):
    activo    los radares emiten siempre;
    limitado  el radar se enciende solo cuando el bando ya ve una aeronave enemiga (o desconocida) cerca de su
              alcance (la alerta temprana u otro sensor le avisa); si no, queda en silencio;
    pasivo    radares apagados (solo se ve a ojo y por enlace de datos).
  Un radar en silencio no lo localiza la escucha enemiga ni lo puede buscar un misil antirradiacion.
- sin_enlace (drones que pierden el enlace de datos, engine/enlace_dron.py):
    regresar  vuelve a su base por su cuenta (lo habitual);
    esperar   queda orbitando donde lo perdio, a la espera de recuperarlo;
    continuar sigue con su tarea en forma autonoma.
- autorizacion por tipo de blanco aereo (CATEGORIAS: cazas y ataque, helicopteros, drones, misiles, apoyo):
    tiros_<tipo>  misiles por salva contra ese tipo (1, 2 o 4), "no" (no le tira por su cuenta: solo con orden) o
                  "doctrina" (lo general: disparos_por_blanco);
    dist_<tipo>   a que fraccion del alcance abre fuego contra ese tipo (50, 75, 100) o "doctrina" (distancia_pct).
"""

import json

from app.engine import catalogo

ESTADOS_ARMAS = ("libre", "restringido", "retenido")
MODOS_EMCON = ("activo", "limitado", "pasivo")
SIN_ENLACE = ("regresar", "esperar", "continuar")
# tipos de blanco aereo para la autorizacion de armas (como la «WRA» de los simuladores de mando)
CATEGORIAS = {
    "caza": "cazas y aviones de ataque",
    "helicoptero": "helicópteros",
    "dron": "drones y municiones merodeadoras",
    "misil": "misiles de crucero",
    "apoyo": "aviones de apoyo (alerta temprana, cisternas, transporte, guerra electrónica)",
}
_CLASES_CATEGORIA = {
    "caza": "caza", "ataque": "caza",
    "helicoptero": "helicoptero", "helicoptero_artillado": "helicoptero",
    "dron_reconocimiento": "dron", "dron_ataque": "dron", "municion_merodeadora": "dron",
    "misil_crucero": "misil", "misil_balistico": "misil",
    "avion_ge": "apoyo", "alerta_temprana": "apoyo", "avion_transporte": "apoyo", "cisterna": "apoyo",
}
TIROS = ("doctrina", "no", 1, 2, 4)
DISTANCIAS = ("doctrina", 50, 75, 100)
DEFECTO = {"armas_aire": "libre", "armas_superficie": "retenido", "disparos_por_blanco": 0, "distancia_pct": 100,
           "combustible_regreso": 25, "regreso_sin_armas": True, "emcon": "activo", "sin_enlace": "regresar",
           **{f"tiros_{c}": "doctrina" for c in CATEGORIAS}, **{f"dist_{c}": "doctrina" for c in CATEGORIAS}}
VALORES = {
    "armas_aire": ESTADOS_ARMAS,
    "armas_superficie": ESTADOS_ARMAS,
    "disparos_por_blanco": (0, 1, 2, 4),
    "distancia_pct": (50, 75, 100),
    "combustible_regreso": (20, 25, 30, 40, 50),
    "regreso_sin_armas": (True, False),
    "emcon": MODOS_EMCON,
    "sin_enlace": SIN_ENLACE,
    **{f"tiros_{c}": TIROS for c in CATEGORIAS},
    **{f"dist_{c}": DISTANCIAS for c in CATEGORIAS},
}
NOMBRES = {"libre": "libre", "restringido": "restringido (solo identificados)", "retenido": "retenido (solo con orden)"}
NOMBRES_SIN_ENLACE = {"regresar": "vuelven a su base", "esperar": "quedan en espera donde están",
                      "continuar": "siguen con su tarea por su cuenta"}
NOMBRES_EMCON = {"activo": "activos (emiten siempre)", "limitado": "limitados (se encienden con la alerta)",
                 "pasivo": "en silencio"}


def categoria(x) -> str | None:
    """Tipo de blanco aereo de `x` para la autorizacion de armas (None si no es una aeronave o un misil)."""
    if getattr(x, "tipo", None) != "aerea":
        return None
    return _CLASES_CATEGORIA.get(catalogo.obtener(x.clase, x.tipo).id)


def tiros_para(d: dict, x) -> int | None:
    """Misiles por salva contra `x` segun la doctrina: n, 0 (segun el arma) o None (no le tira por su cuenta)."""
    c = categoria(x)
    v = d.get(f"tiros_{c}", "doctrina") if c else "doctrina"
    if v == "no":
        return None
    return d["disparos_por_blanco"] if v == "doctrina" else int(v)


def distancia_para(d: dict, x) -> int:
    """A que % del alcance abre fuego contra `x` (lo de su tipo de blanco, o lo general)."""
    c = categoria(x)
    v = d.get(f"dist_{c}", "doctrina") if c else "doctrina"
    return d["distancia_pct"] if v == "doctrina" else int(v)


def _cargar(texto) -> dict:
    try:
        d = json.loads(texto or "{}")
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def errores(cambios: dict, admite_nulos: bool = False) -> list[str]:
    """Problemas de un cambio de doctrina (claves o valores desconocidos); con `admite_nulos`, None = heredar."""
    salida = []
    for k, v in cambios.items():
        if k not in VALORES:
            salida.append(f"Campo de doctrina desconocido: {k}")
        elif v is None and admite_nulos:
            continue
        elif v not in VALORES[k] or (isinstance(v, bool) != isinstance(VALORES[k][0], bool)):
            salida.append(f"Valor no válido para {k}: {v!r}")
    return salida


def de_bando(esc, bando: str) -> dict:
    d = dict(DEFECTO)
    d.update({k: v for k, v in _cargar(getattr(esc, "doctrina_json", None)).get(bando, {}).items() if k in DEFECTO})
    return d


def propia(u) -> dict:
    """Lo que fija la unidad (sin lo heredado)."""
    return {k: v for k, v in _cargar(getattr(u, "doctrina_json", None)).items() if k in DEFECTO and v is not None}


def de_unidad(esc, u) -> dict:
    d = de_bando(esc, u.bando)
    d.update(propia(u))
    return d


def fijar_bando(esc, bando: str, cambios: dict) -> dict:
    todo = _cargar(getattr(esc, "doctrina_json", None))
    actual = {k: v for k, v in todo.get(bando, {}).items() if k in DEFECTO}
    actual.update(cambios)
    todo[bando] = actual
    esc.doctrina_json = json.dumps(todo, sort_keys=True)
    return de_bando(esc, bando)


def fijar_unidad(u, cambios: dict) -> dict:
    """Cambia la doctrina propia de la unidad; un valor None vuelve a heredar el del bando."""
    actual = propia(u)
    for k, v in cambios.items():
        if v is None:
            actual.pop(k, None)
        else:
            actual[k] = v
    u.doctrina_json = json.dumps(actual, sort_keys=True) if actual else None
    return actual


def texto(d: dict) -> str:
    """Resumen legible de una doctrina."""
    disparos = "según el arma" if not d["disparos_por_blanco"] else f"{d['disparos_por_blanco']} por blanco"
    t = (f"Contra aeronaves: {NOMBRES[d['armas_aire']]}; contra superficie: {NOMBRES[d['armas_superficie']]}; "
         f"misiles: {disparos}; abre fuego al {d['distancia_pct']} % del alcance; regresa con "
         f"{d['combustible_regreso']} % de combustible" + ("; vuelve sin armamento" if d["regreso_sin_armas"] else ""))
    if d.get("emcon", "activo") != "activo":
        t += f"; radares {NOMBRES_EMCON[d['emcon']]}"
    if d.get("sin_enlace", "regresar") != "regresar":
        t += f"; drones sin enlace: {NOMBRES_SIN_ENLACE[d['sin_enlace']]}"
    tipos = []
    for c, nombre in CATEGORIAS.items():
        tiros, dist = d.get(f"tiros_{c}", "doctrina"), d.get(f"dist_{c}", "doctrina")
        if tiros == "no":
            tipos.append(f"a {nombre.split(' (')[0]}: solo con orden")
        elif tiros != "doctrina" or dist != "doctrina":
            partes = ([f"{tiros} misil{'es' if tiros != 1 else ''}"] if tiros != "doctrina" else []) + (
                [f"al {dist} %"] if dist != "doctrina" else [])
            tipos.append(f"a {nombre.split(' (')[0]}: " + ", ".join(partes))
    if tipos:
        t += "; " + "; ".join(tipos)
    return t + "."
