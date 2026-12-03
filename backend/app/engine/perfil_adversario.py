"""Perfil del adversario (bando rojo) en las operaciones conjuntas: quién es y cómo lo conduce la IA.

El bando rojo lo conduce el adversario automático (app/adversario.py) y el director elige qué representa:

  - estado_real: un país real de América (engine/naciones.py). Es una identidad de nombre y color: el catálogo no
    modela el orden de batalla real de ningún país, así que las unidades rojas siguen siendo las del escenario.
  - imaginario: un país inventado para el ejercicio, con el nombre que elija el director (mapa y nación ficticia).
  - no_estatal: un actor sin Estado (grupo armado irregular, banda delictiva...), con su nombre.

La IA conduce cada componente del adversario con su propia conducta (CONDUCTA): las fuerzas convencionales con el
nivel elegido por el director (prudente, normal o agresiva); las irregulares, con emboscada y repliegue; la
delincuencia organizada, evadiendo a las fuerzas de seguridad. Son conductas didácticas, no doctrina de nadie."""

from dataclasses import dataclass, field

from app.engine import naciones

PERFILES = {
    "estado_real": "Estado real",
    "imaginario": "País imaginario",
    "no_estatal": "Actor no estatal",
}
NACION_IMAGINARIA = "ostrania"  # nación ficticia del mapa ficticio (engine/naciones.py)
NOMBRE_POR_DEFECTO = {"imaginario": "País Rojo (ficticio)", "no_estatal": "Grupo armado irregular"}
MAX_NOMBRE = 80


@dataclass(frozen=True)
class Conducta:
    id: str
    nombre: str
    descripcion: str
    # se suman a los del nivel del director (adversario.NIVELES): relacion minima para atacar (se toma el mayor),
    # persecucion maxima (se toma el menor); repliegue_km: radio en que una amenaza superior lo hace replegarse
    ajustes: dict = field(default_factory=dict)


CONDUCTAS = {c.id: c for c in [
    Conducta("convencional", "Convencional",
             "Maniobra con el nivel de riesgo que fija el director: ataca con relación favorable, persigue, se "
             "reabastece y cumple sus objetivos."),
    Conducta("guerrilla", "Emboscada y repliegue",
             "Solo ataca con clara superioridad local (emboscada) y a corta distancia; ante una fuerza superior se "
             "repliega a su campamento o se aleja, y vuelve a golpear después.",
             {"relacion": 1.3, "persecucion_km": 15, "repliegue_km": 15}),
    Conducta("evasion", "Evasión",
             "Evita el combate con las fuerzas de seguridad: se aleja de toda fuerza que pueda batirlo y solo "
             "responde con una superioridad abrumadora; sigue con sus objetivos (rutas, zonas, instalaciones).",
             {"relacion": 2.0, "persecucion_km": 5, "repliegue_km": 25}),
]}

# conducta de cada componente del adversario (engine/componentes.py: ADVERSARIO)
CONDUCTA_DE = {"adv_terrestre": "convencional", "adv_naval": "convencional", "adv_aereo": "convencional",
               "irregular": "guerrilla", "crimen": "evasion"}


def conducta(componente: str) -> Conducta:
    return CONDUCTAS[CONDUCTA_DE.get(componente or "", "convencional")]


def ajustar_nivel(nivel: dict, componente: str) -> dict:
    """Parámetros de la IA para una unidad: los del nivel del director endurecidos por la conducta de su componente."""
    aj = conducta(componente).ajustes
    if not aj:
        return nivel
    n = dict(nivel)
    if "relacion" in aj:
        n["relacion"] = max(n["relacion"], aj["relacion"])
    if "persecucion_km" in aj:
        n["persecucion_km"] = min(n["persecucion_km"], aj["persecucion_km"])
    n["repliegue_km"] = aj.get("repliegue_km", 0)
    return n


def perfil_de(esc) -> str:
    """Perfil guardado o, en escenarios previos, el que se deduce de la nación del bando rojo."""
    p = getattr(esc, "perfil_rojo", "") or ""
    if p in PERFILES:
        return p
    nacion = getattr(esc, "nacion_rojo", "") or ""
    if nacion == NACION_IMAGINARIA:
        return "imaginario"
    return "estado_real" if naciones.obtener(nacion) else ""


def nombre(esc) -> str:
    """Nombre del adversario: el del país real, o el que puso el director al imaginario o al actor no estatal."""
    p = perfil_de(esc)
    if p == "estado_real":
        n = naciones.obtener(getattr(esc, "nacion_rojo", ""))
        return n.nombre if n else ""
    return (getattr(esc, "nombre_rojo", "") or "").strip() or NOMBRE_POR_DEFECTO.get(p, "")


def naciones_reales(excluir: str = "") -> list:
    """Países reales que pueden ser el adversario (sin las naciones ficticias ni la del bando azul)."""
    ficticias = {"valdoria", NACION_IMAGINARIA}
    return [n for n in naciones.NACIONES.values() if n.id not in ficticias and n.id != excluir]


def errores(perfil: str, nacion: str, nombre_: str, nacion_azul: str = "") -> list[str]:
    if perfil not in PERFILES:
        return [f"Perfil desconocido: elija {', '.join(PERFILES)}"]
    if len(nombre_ or "") > MAX_NOMBRE:
        return [f"El nombre admite hasta {MAX_NOMBRE} caracteres"]
    if perfil == "estado_real":
        if not naciones.obtener(nacion) or nacion in ("valdoria", NACION_IMAGINARIA):
            return ["Elija un país real para el adversario"]
        if nacion == nacion_azul:
            return ["El adversario no puede ser el mismo país que el bando azul"]
    return []


def fijar(esc, perfil: str, nacion: str = "", nombre_: str = "") -> None:
    """Guarda el perfil (validado con `errores`): la nación del bando rojo se ajusta al perfil."""
    esc.perfil_rojo = perfil
    if perfil == "estado_real":
        esc.nacion_rojo, esc.nombre_rojo = nacion, ""
    elif perfil == "imaginario":
        esc.nacion_rojo, esc.nombre_rojo = NACION_IMAGINARIA, (nombre_ or "").strip()
    else:
        esc.nacion_rojo, esc.nombre_rojo = "", (nombre_ or "").strip()


def publico() -> dict:
    return {
        "perfiles": PERFILES,
        "conductas": {c.id: {"nombre": c.nombre, "descripcion": c.descripcion} for c in CONDUCTAS.values()},
        "conducta_de": CONDUCTA_DE,
        "naciones_reales": [naciones.nacion_dict(n) for n in naciones_reales()],
        "nombre_por_defecto": NOMBRE_POR_DEFECTO,
    }
