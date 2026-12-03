"""Tipos de operación de la FANB y reparto de responsabilidades entre sus componentes.

El mando es único: la Comandancia en Jefe fija la intención y asigna a cada componente un **cometido**. En cada
operación un componente puede actuar:

- `conjunto`: coordinado con otros componentes, en una misma maniobra (por ejemplo, el Ejército y la Aviación en un
  cerco, con apoyo aéreo cercano);
- `individual`: por su cuenta, en su propio ámbito y bajo su propia responsabilidad (por ejemplo, la Armada
  patrullando el litoral mientras el Ejército maniobra en tierra), sin esperar a los demás.

y con un **rol** en la operación: `principal` (esfuerzo principal), `apoyo` (apoya al principal) o `reserva`.

Cada tipo de operación trae un plan por defecto; el instructor, o el Comandante y el JEM del bando azul (la
Comandancia en Jefe), pueden cambiar el rol, el modo y el cometido de cada componente en el escenario
(`Escenario.plan_operacion_json`, solo lo que se cambia). Aplicar un tipo de operación fija además las reglas de
enfrentamiento de cada bando y las fases del calendario.

Los textos son orientaciones didácticas del ejercicio, no doctrina oficial."""

import json
from dataclasses import dataclass, field

from app.engine import calendario, componentes
from app.engine import doctrina as doctrina_mod

ROLES = ("principal", "apoyo", "reserva")
MODOS = ("conjunto", "individual")
NOMBRE_ROL = {"principal": "Esfuerzo principal", "apoyo": "Apoyo", "reserva": "Reserva"}
NOMBRE_MODO = {"conjunto": "En conjunto", "individual": "Individual"}
MANDO = "Comandancia en Jefe"
LARGO_COMETIDO = 300


@dataclass(frozen=True)
class Cometido:
    rol: str
    modo: str
    texto: str
    con: tuple = ()  # componentes con los que se coordina cuando actua en conjunto


@dataclass(frozen=True)
class Operacion:
    id: str
    nombre: str
    descripcion: str
    intencion: str  # intencion del comandante en jefe
    adversario: str  # que adversario se espera (siempre distinto de la FANB)
    componentes_adversarios: tuple  # ids de engine/componentes.py que lo forman
    plan: dict = field(default_factory=dict)  # componente de la FANB -> Cometido
    doctrina: dict = field(default_factory=dict)  # bando -> reglas de enfrentamiento (engine/doctrina.py)
    fases: tuple = ()  # (nombre, desde, hasta)
    reglas: tuple = ()  # criterios de empleo de la fuerza
    practica: bool = False  # ejercicio: el alumno maneja el reloj


def _c(rol, modo, texto, con=()):
    return Cometido(rol, modo, texto, tuple(con))


OPERACIONES: dict[str, Operacion] = {o.id: o for o in [
    Operacion(
        "defensa_integral", "Defensa integral (operación conjunta convencional)",
        "Defensa del territorio contra una fuerza convencional que ataca por aire, mar y tierra a la vez.",
        "Negar al adversario la superioridad aérea y el desembarco, y destruir su fuerza antes de que consolide una "
        "cabeza de playa o de puente.",
        "Fuerza convencional (real o imaginaria) con componente terrestre, naval y aéreo.",
        ("adv_terrestre", "adv_naval", "adv_aereo"),
        plan={
            "codai": _c("principal", "conjunto", "Conducir la defensa aeroespacial: vigilancia radar, antiaérea por "
                        "capas e interceptores asignados.", ("aviacion", "armada", "ejercito")),
            "aviacion": _c("principal", "conjunto", "Ataque a la fuerza naval y de desembarco; cede interceptores al "
                           "CODAI.", ("armada", "codai")),
            "armada": _c("principal", "conjunto", "Destruir la fuerza naval y anfibia antes de la playa; defensa de "
                         "costa y de los puertos.", ("aviacion",)),
            "ejercito": _c("apoyo", "conjunto", "Defender el valle y contener a la fuerza que logre desembarcar.",
                           ("aviacion", "gnb")),
            "gnb": _c("apoyo", "individual", "Resguardar la infraestructura crítica y las vías de comunicación."),
            "milicia": _c("reserva", "individual", "Guarnecer las ciudades y liberar a las unidades regulares."),
        },
        fases=(("Alistamiento y defensa aérea", 1, 2), ("Choque con la fuerza de ataque", 3, 6),
               ("Contraataque y consolidación", 7, None)),
        reglas=("Las armas contra aeronaves están libres; en tierra y mar, solo con orden.",),
    ),
    Operacion(
        "orden_interno", "Orden interno y control del orden público",
        "Restablecer el orden en una zona urbana: bloqueos de vías, tomas de instalaciones y bandas armadas.",
        "Restablecer la circulación y la seguridad con el mínimo de fuerza, protegiendo la infraestructura crítica y a "
        "la población.",
        "Delincuencia organizada y grupos que bloquean vías o toman instalaciones; se mezclan con la población.",
        ("crimen",),
        plan={
            "gnb": _c("principal", "conjunto", "Despejar bloqueos, controlar vías y puntos críticos y resguardar la "
                      "infraestructura.", ("ejercito", "milicia")),
            "ejercito": _c("apoyo", "conjunto", "Reforzar a la Guardia Nacional con unidades de reconocimiento y "
                           "reserva móvil.", ("gnb",)),
            "milicia": _c("apoyo", "individual", "Vigilancia y guarnición de las localidades de su jurisdicción."),
            "aviacion": _c("apoyo", "individual", "Vigilancia aérea con drones y transporte de refuerzos; sin "
                           "empleo de armas."),
            "armada": _c("reserva", "individual", "Seguridad del puerto y su zona de influencia."),
            "codai": _c("reserva", "individual", "Vigilancia radar del espacio aéreo; sin empleo de armas."),
        },
        doctrina={"azul": {"armas_aire": "retenido", "armas_superficie": "restringido", "distancia_pct": 50}},
        fases=(("Alistamiento y despliegue", 1, 2), ("Control de vías y puntos críticos", 3, 5),
               ("Restablecimiento del orden", 6, 8), ("Consolidación y retorno", 9, None)),
        reglas=("Fuego restringido: solo contra elementos identificados que ataquen a la fuerza pública.",
                "Escalada gradual: primero presencia y disuasión, el empleo de la fuerza es el último recurso.",
                "Se evita el daño colateral a la población civil."),
    ),
    Operacion(
        "antiguerrilla", "Operación antiguerrilla",
        "Búsqueda, fijación y destrucción de fuerzas irregulares y de su logística en terreno cerrado.",
        "Aislar la zona, cortar el abastecimiento de las columnas irregulares y destruirlas, ocupando el terreno "
        "con la fuerza territorial.",
        "Fuerzas irregulares (guerrilla) con columnas, campamentos y células; evitan el combate abierto.",
        ("irregular",),
        plan={
            "ejercito": _c("principal", "conjunto", "Búsqueda y destrucción de las columnas; ocupar y controlar el "
                           "terreno.", ("aviacion", "gnb", "armada")),
            "aviacion": _c("apoyo", "conjunto", "Reconocimiento con drones, transporte de tropas en helicóptero y "
                           "apoyo de fuego cercano.", ("ejercito",)),
            "gnb": _c("apoyo", "individual", "Control de carreteras, puentes y pasos; seguridad de la retaguardia."),
            "armada": _c("apoyo", "individual", "Control de los ríos con infantería de marina fluvial y corte del "
                         "abastecimiento por agua."),
            "milicia": _c("apoyo", "individual", "Vigilancia y alerta local, y guarnición de poblaciones y puntos "
                          "críticos."),
            "codai": _c("apoyo", "individual", "Vigilancia radar de la frontera y control de las aeronaves ilícitas "
                        "que crucen el espacio aéreo."),
        },
        doctrina={"azul": {"armas_aire": "restringido", "armas_superficie": "restringido"},
                  "rojo": {"armas_superficie": "libre"}},
        fases=(("Inteligencia y aislamiento", 1, 3), ("Cerco y presión", 4, 8),
               ("Búsqueda y destrucción", 9, 14), ("Consolidación y control del territorio", 15, None)),
        reglas=("Fuego restringido: la población y los combatientes se mezclan; se identifica antes de tirar.",
                "Cortar la logística (campamentos y lanchas) pesa tanto como destruir las columnas."),
    ),
    Operacion(
        "ejercicio_conjunto", "Ejercicio conjunto (fuerza de oposición)",
        "Adiestramiento de los cinco componentes bajo un mando único contra una fuerza de oposición imaginaria.",
        "Integrar la acción de los componentes, ensayar la coordinación y evaluar el empleo conjunto.",
        "Fuerza de oposición imaginaria (OPFOR) con organización propia, distinta de la FANB.",
        ("adv_terrestre", "adv_naval", "adv_aereo"),
        plan={
            "aviacion": _c("apoyo", "conjunto", "Superioridad aérea y apoyo aéreo a la maniobra.", ("ejercito", "armada")),
            "ejercito": _c("principal", "conjunto", "Maniobra terrestre para derrotar a la fuerza de oposición en tierra.",
                           ("aviacion", "armada")),
            "armada": _c("apoyo", "conjunto", "Control del litoral y apoyo de fuego naval.", ("ejercito", "aviacion")),
            "gnb": _c("apoyo", "individual", "Seguridad de la infraestructura y de las líneas de comunicación."),
            "milicia": _c("reserva", "individual", "Guarnición de las localidades y relevo de las unidades regulares."),
            "codai": _c("apoyo", "conjunto", "Defensa aeroespacial del ejercicio y cobertura antiaérea de la maniobra.",
                        ("aviacion", "ejercito", "armada")),
        },
        fases=(("Alistamiento", 1, 1), ("Ejecución", 2, 8), ("Evaluación", 9, None)),
        reglas=("Ejercicio: el alumno maneja el reloj y se evalúa la coordinación entre componentes.",),
        practica=True,
    ),
    Operacion(
        "defensa_aeroespacial", "Defensa aeroespacial",
        "Defensa del espacio aéreo y de las instalaciones críticas contra un ataque aeronaval.",
        "Mantener la soberanía del espacio aéreo y proteger la base, los radares y la infraestructura de la región.",
        "Fuerza aeronaval convencional con portaaviones, cazas embarcados, guerra electrónica y drones.",
        ("adv_naval", "adv_aereo"),
        plan={
            "codai": _c("principal", "conjunto", "Conducir la defensa aeroespacial integral: alerta temprana, "
                        "intercepción y antiaérea por capas.", ("aviacion", "armada")),
            "aviacion": _c("apoyo", "conjunto", "Interceptores y ataque al grupo aeronaval; opera la base bajo el "
                           "control operacional del CODAI.", ("codai",)),
            "armada": _c("apoyo", "conjunto", "Detectar y atacar al grupo naval enemigo.", ("codai", "aviacion")),
            "ejercito": _c("apoyo", "individual", "Protección de las instalaciones y maniobra terrestre si hay "
                           "desembarco."),
            "gnb": _c("apoyo", "individual", "Resguardo de la infraestructura energética y de combustible."),
            "milicia": _c("reserva", "individual", "Guarnición y vigilancia de las localidades."),
        },
        reglas=("Las armas contra aeronaves están libres para la defensa aérea.",),
    ),
    Operacion(
        "defensa_litoral", "Defensa del litoral y operaciones anfibias",
        "Defensa de la costa contra una fuerza anfibia que se aproxima con escolta naval y helicópteros.",
        "Destruir a la fuerza anfibia antes del desembarco y defender la playa y las instalaciones del litoral.",
        "Fuerza anfibia con buques de desembarco, fragatas de escolta y helicópteros de ataque.",
        ("adv_naval", "adv_aereo"),
        plan={
            "armada": _c("principal", "conjunto", "Defensa de costa, ataque a la fuerza naval y defensa de la playa "
                         "con infantería de marina.", ("aviacion", "ejercito")),
            "aviacion": _c("apoyo", "conjunto", "Ataque a los buques de desembarco y a los helicópteros.", ("armada",)),
            "ejercito": _c("apoyo", "conjunto", "Reserva móvil para contener cualquier cabeza de playa.", ("armada",)),
            "gnb": _c("apoyo", "individual", "Resguardo de la refinería y de las vías de acceso a la costa."),
            "milicia": _c("reserva", "individual", "Guarnición de las poblaciones costeras."),
            "codai": _c("apoyo", "conjunto", "Cobertura antiaérea del litoral y vigilancia del espacio aéreo.",
                        ("armada",)),
        },
    ),
    Operacion(
        "interdiccion", "Interdicción y control del territorio",
        "Detener una columna mecanizada y cortar su logística antes de que alcance una ciudad.",
        "Aislar a la columna de sus convoyes y destruirla con fuego aéreo y de campaña antes de que ocupe el objetivo.",
        "Columna mecanizada convencional con convoyes de abastecimiento.",
        ("adv_terrestre",),
        plan={
            "ejercito": _c("principal", "conjunto", "Detener a la columna con la maniobra de brigadas y el fuego de "
                           "campaña.", ("aviacion",)),
            "aviacion": _c("apoyo", "conjunto", "Interdicción de los convoyes y apoyo aéreo cercano.", ("ejercito",)),
            "gnb": _c("apoyo", "individual", "Control de puentes y carreteras en la retaguardia."),
            "milicia": _c("reserva", "individual", "Guarnición de la ciudad amenazada."),
            "armada": _c("reserva", "individual", "Seguridad de sus instalaciones; sin tarea en esta operación."),
            "codai": _c("apoyo", "individual", "Vigilancia del espacio aéreo y cobertura antiaérea de las fuerzas "
                        "propias."),
        },
    ),
]}

POR_PLANTILLA = {
    "defensa_aerea_central": "defensa_aeroespacial", "interdiccion_llanos": "interdiccion",
    "defensa_costa_oriental": "defensa_litoral",
}


def _plan_defecto(op: Operacion) -> dict:
    return {cid: {"rol": c.rol, "modo": c.modo, "cometido": c.texto, "con": list(c.con)} for cid, c in op.plan.items()}


def publico() -> list[dict]:
    """Catálogo de operaciones para la interfaz (GET /api/operaciones)."""
    return [{
        "id": o.id, "nombre": o.nombre, "descripcion": o.descripcion, "intencion": o.intencion,
        "adversario": o.adversario, "componentes_adversarios": list(o.componentes_adversarios),
        "plan": _plan_defecto(o), "doctrina": o.doctrina, "reglas": list(o.reglas), "practica": o.practica,
        "fases": [{"nombre": n, "desde": d, "hasta": h} for n, d, h in o.fases],
    } for o in OPERACIONES.values()]


def _cambios(esc) -> dict:
    try:
        datos = json.loads(getattr(esc, "plan_operacion_json", None) or "{}")
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def plan_de(esc) -> dict:
    """Plan efectivo del escenario: el del tipo de operación con los cambios de la Comandancia en Jefe."""
    op = OPERACIONES.get(getattr(esc, "tipo_operacion", "") or "")
    plan = _plan_defecto(op) if op else {}
    for cid, c in _cambios(esc).items():
        if cid in componentes.FANB:
            plan.setdefault(cid, {"rol": "apoyo", "modo": "conjunto", "cometido": "", "con": []}).update(c)
    return plan


def errores_plan(cambios) -> list[str]:
    """Problemas de un cambio de plan {componente: {rol, modo, cometido}}."""
    if not isinstance(cambios, dict):
        return ["El plan debe ser un objeto {componente: {rol, modo, cometido}}"]
    salida = []
    for cid, c in cambios.items():
        if cid not in componentes.FANB:
            salida.append(f"Componente desconocido: {cid}")
            continue
        if not isinstance(c, dict):
            salida.append(f"Plan mal formado para {cid}")
            continue
        for k, v in c.items():
            if k == "rol" and v not in ROLES:
                salida.append(f"Rol no válido para {cid}: {v!r}")
            elif k == "modo" and v not in MODOS:
                salida.append(f"Modo no válido para {cid}: {v!r}")
            elif k == "cometido" and (not isinstance(v, str) or len(v) > LARGO_COMETIDO):
                salida.append(f"El cometido de {cid} debe ser un texto de hasta {LARGO_COMETIDO} caracteres")
            elif k not in ("rol", "modo", "cometido"):
                salida.append(f"Campo desconocido para {cid}: {k}")
    return salida


def fijar_plan(esc, cambios: dict) -> dict:
    """Guarda los cambios de la Comandancia en Jefe sobre el plan (se suman a los anteriores)."""
    todo = _cambios(esc)
    for cid, c in cambios.items():
        todo.setdefault(cid, {}).update({k: v.strip() if isinstance(v, str) else v for k, v in c.items()})
    esc.plan_operacion_json = json.dumps(todo, ensure_ascii=False, sort_keys=True)
    return plan_de(esc)


def aplicar(esc, tipo: str, doctrina: bool = True, fases: bool = True) -> Operacion:
    """Pone el tipo de operación en el escenario: restablece el plan, y fija las reglas de enfrentamiento y las fases.
    Lanza KeyError si el tipo no existe."""
    op = OPERACIONES[tipo]
    esc.tipo_operacion = op.id
    esc.plan_operacion_json = None
    if doctrina:
        for bando, reglas in op.doctrina.items():
            doctrina_mod.fijar_bando(esc, bando, reglas)
    if fases and op.fases:
        esc.fases_json = json.dumps(calendario.validar_fases(
            [{"nombre": n, "desde": d, "hasta": h} for n, d, h in op.fases]), ensure_ascii=False)
    if op.practica:
        esc.practica = True
    return op
