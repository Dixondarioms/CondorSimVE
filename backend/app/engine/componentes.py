"""Componentes de la FANB y organización del adversario para las operaciones conjuntas del Cóndor.

El bando azul es la FANB, con cinco componentes: Ejército, Armada, Aviación, Guardia Nacional y Milicia Bolivariana,
bajo un solo mando (la Comandancia en Jefe). El bando rojo es el adversario, que puede ser imaginario o real y NO
tiene la misma organización: sus componentes son otros (fuerzas terrestres, navales y aéreas adversarias, fuerzas
irregulares y delincuencia organizada) y ciertas clases de unidad son exclusivas de un bando (`Clase.solo_bando`):
la Milicia y la Guardia Nacional solo existen en la FANB, y las columnas guerrilleras, bandas y bloqueos solo en el
adversario.

Un componente no cambia cómo combate la unidad (eso lo fija su clase en `catalogo.py`): sirve para agrupar el orden
de batalla, para las pestañas de la interfaz y para repartir las responsabilidades de la operación (ver
`operaciones.py`). `Unidad.componente` guarda el componente cuando el escenario lo fija a mano (por ejemplo, una
compañía de infantería de marina es de la Armada aunque su clase sea `infanteria`); si está vacío se deduce de la
clase y del tipo con `de_unidad`.

Las descripciones son orientaciones didácticas del ejercicio, no doctrina oficial."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Familia:
    id: str
    nombre: str
    clases: tuple


@dataclass(frozen=True)
class Componente:
    id: str
    nombre: str
    siglas: str
    color: str
    mision: str
    bando: str = "azul"  # "azul" (FANB) | "rojo" (adversario)
    familias: tuple = field(default_factory=tuple)
    capacidades: tuple = field(default_factory=tuple)  # titulares del apartado de la pestana


_INFRA = ("termoelectrica", "hidroelectrica", "refineria", "centro_comunicaciones", "puente")

FANB: dict[str, Componente] = {c.id: c for c in [
    Componente(
        "ejercito", "Ejército Bolivariano", "EB", "#4c9f38",
        "Conduce las operaciones terrestres. Se organiza en comandos (General, Logístico, Aviación del Ejército y "
        "Fuerzas Especiales) y en divisiones de infantería, de selva, blindada y de caballería, con su cuerpo de "
        "ingenieros.",
        familias=(
            Familia("infanteria", "Divisiones de infantería y de selva", ("infanteria", "reconocimiento")),
            Familia("blindados", "División blindada y caballería", ("blindado",)),
            Familia("artilleria", "Artillería de campaña y misiles", ("artilleria", "lanzador_balistico")),
            Familia("especiales", "Fuerzas especiales y aerotransportadas", ("paracaidistas",)),
            Familia("ingenieros", "Cuerpo de Ingenieros", ("ingenieros",)),
            Familia("logistica", "Comando Logístico", ("transporte", "deposito")),
            Familia("aviacion_ejercito", "Aviación del Ejército",
                    ("helicoptero", "helicoptero_artillado", "avion_transporte", "dron_reconocimiento")),
            Familia("ge", "Guerra electrónica y comunicaciones", ("guerra_electronica",)),
        ),
        capacidades=("Maniobra terrestre y control del terreno", "Fuego indirecto de campaña",
                     "Tendido de puentes y vados", "Abastecimiento de las unidades terrestres"),
    ),
    Componente(
        "armada", "Armada Bolivariana", "ARB", "#1e6fd9",
        "Defiende el espacio acuático bajo el Comando de Operaciones Navales: la Escuadra, la Infantería de Marina "
        "(brigadas de infantería de marina y de comandos del mar, y su comando fluvial), la Aviación Naval, los "
        "Guardacostas y las zonas navales.",
        familias=(
            Familia("escuadra", "Escuadra", ("fragata", "destructor", "portaaviones")),
            Familia("submarinos", "Submarinos", ("submarino",)),
            Familia("guardacostas", "Guardacostas y patrulleros", ("patrullero",)),
            Familia("infanteria_marina", "Infantería de Marina y comando fluvial", ("infanteria", "paracaidistas", "reconocimiento")),
            Familia("anfibia", "Anfibia y apoyo", ("buque_desembarco", "buque_logistico", "cazaminas")),
            Familia("aviacion_naval", "Aviación Naval", ("helicoptero", "helicoptero_artillado", "avion_ge", "ataque")),
            Familia("costera", "Defensa de costa", ("lanzador_misiles",)),
            Familia("puertos", "Zonas navales y puertos", ("puerto",)),
        ),
        capacidades=("Control del mar territorial y los ríos", "Misiles antibuque y de crucero",
                     "Desembarco anfibio e infantería de marina", "Guerra de minas y antisubmarina"),
    ),
    Componente(
        "aviacion", "Aviación Militar Bolivariana", "AMB", "#e0a21b",
        "Ejerce la soberanía del espacio aéreo con sus grupos aéreos (caza, ataque, transporte y reconocimiento) y sus "
        "bases aéreas. La defensa aeroespacial integral la conduce el CODAI, que recibe de la Aviación los "
        "interceptores que se le asignan.",
        familias=(
            Familia("caza", "Grupos aéreos de caza y ataque", ("caza", "ataque")),
            Familia("helicopteros", "Helicópteros", ("helicoptero", "helicoptero_artillado")),
            Familia("apoyo", "Transporte, cisterna y guerra electrónica", ("avion_transporte", "cisterna", "avion_ge")),
            Familia("drones", "Aeronaves no tripuladas",
                    ("dron_reconocimiento", "dron_ataque", "municion_merodeadora")),
            Familia("bases", "Bases aéreas", ("base_aerea", "punto_recobre")),
        ),
        capacidades=("Superioridad aérea y ataque a tierra", "Transporte táctico y lanzamiento de paracaidistas",
                     "Reconocimiento aéreo", "Operación de las bases aéreas"),
    ),
    Componente(
        "codai", "Comando de Defensa Aeroespacial Integral", "CODAI", "#14b8a6",
        "Conduce la defensa aeroespacial integral bajo el CEOFANB: sus brigadas de defensa aérea, sus grupos de "
        "vigilancia y control (radares y alerta temprana) y la aviación de interceptación que se le asigna. En la "
        "práctica actúa como un componente más y se coordina con las regiones de defensa integral (REDI).",
        familias=(
            Familia("vigilancia", "Grupos de vigilancia y control", ("radar", "alerta_temprana")),
            Familia("antiaerea", "Brigadas de defensa aérea", ("antiaerea", "antiaerea_portatil", "artilleria_antiaerea")),
            Familia("interceptores", "Interceptores asignados (control operacional)", ("caza", "ataque")),
            Familia("logistica", "Brigada logística", ("transporte", "deposito")),
        ),
        capacidades=("Vigilancia radar y alerta temprana del espacio aéreo", "Defensa antiaérea por capas y de punto",
                     "Control de los interceptores asignados", "Control del tránsito aéreo ilícito"),
    ),
    Componente(
        "gnb", "Guardia Nacional Bolivariana", "GNB", "#7a3fb5",
        "Seguridad y orden interno. Opera por comandos (Operaciones, Operaciones Especiales, Aéreo, Vigilancia "
        "Costera, Guardias del Pueblo, Antidrogas y Antiextorsión y Secuestro) y por comandos regionales y de zona; "
        "resguarda la infraestructura crítica y la frontera.",
        familias=(
            Familia("operaciones", "Comando de Operaciones y Guardias del Pueblo", ("gnb_seguridad",)),
            Familia("vigilancia_costera", "Vigilancia costera y fluvial", ("patrullero",)),
            Familia("aereo", "Comando Aéreo de la Guardia Nacional", ("helicoptero", "helicoptero_artillado", "avion_transporte")),
            Familia("infraestructura", "Resguardo de infraestructura", _INFRA),
        ),
        capacidades=("Orden interno y seguridad ciudadana", "Resguardo de infraestructura crítica",
                     "Control de carreteras, aduanas y frontera", "Operaciones especiales y antidrogas"),
    ),
    Componente(
        "milicia", "Milicia Nacional Bolivariana", "MNB", "#c0392b",
        "Componente de reserva y defensa popular con Comando General propio: Servicio de Reserva Nacional y Guardia "
        "Territorial (cuerpos de combatientes de resistencia especial y milicias territoriales). Guarnece localidades "
        "e instalaciones y libera a las unidades regulares.",
        familias=(Familia("territorial", "Guardia Territorial y reserva", ("milicia",)),),
        capacidades=("Defensa de localidades e instalaciones", "Guarnición de retaguardia",
                     "Vigilancia y alerta temprana local", "Resistencia en profundidad"),
    ),
]}

# Cadena de mando de la FANB (didactica, segun la Ley Organica de la FANB): el Comandante en Jefe es el Presidente; el
# CEOFANB (Comando Estratégico Operacional) conduce las operaciones de los componentes; el CODAI depende del CEOFANB y
# la Milicia tiene su propio Comando General, que reporta al Comandante en Jefe, al Ministro y al CEOFANB.
CADENA_DE_MANDO = (
    {"id": "comandante_en_jefe", "nombre": "Comandante en Jefe", "nivel": 0},
    {"id": "ministerio", "nombre": "Ministerio de Defensa", "nivel": 1},
    {"id": "ceofanb", "nombre": "CEOFANB (Comando Estratégico Operacional)", "nivel": 2},
)

ADVERSARIO: dict[str, Componente] = {c.id: c for c in [
    Componente(
        "adv_terrestre", "Fuerzas terrestres adversarias", "FTA", "#e8590c",
        "Fuerza convencional de tierra del adversario (real o imaginario): infantería, blindados, artillería y su "
        "defensa antiaérea, con su logística.", bando="rojo",
        familias=(
            Familia("infanteria", "Infantería y paracaidistas", ("infanteria", "paracaidistas", "reconocimiento")),
            Familia("blindados", "Blindados", ("blindado",)),
            Familia("artilleria", "Artillería y misiles", ("artilleria", "lanzador_misiles", "lanzador_balistico")),
            Familia("antiaerea", "Defensa antiaérea y sensores",
                    ("antiaerea", "antiaerea_portatil", "artilleria_antiaerea", "radar", "guerra_electronica")),
            Familia("apoyo", "Ingenieros y logística", ("ingenieros", "transporte", "deposito")),
            Familia("infraestructura", "Infraestructura", _INFRA),
        ),
        capacidades=("Maniobra terrestre convencional", "Fuego de artillería", "Defensa antiaérea propia"),
    ),
    Componente(
        "adv_naval", "Fuerzas navales adversarias", "FNA", "#c2255c",
        "Flota del adversario: buques de superficie, portaaviones, submarinos y fuerza anfibia.", bando="rojo",
        familias=(
            Familia("superficie", "Buques de superficie", ("fragata", "destructor", "patrullero", "portaaviones")),
            Familia("submarinos", "Submarinos", ("submarino",)),
            Familia("anfibia", "Anfibia y apoyo", ("buque_desembarco", "buque_logistico", "cazaminas")),
            Familia("puertos", "Puertos", ("puerto",)),
        ),
        capacidades=("Proyección naval", "Desembarco anfibio", "Guerra antisuperficie"),
    ),
    Componente(
        "adv_aereo", "Fuerzas aéreas adversarias", "FAA", "#f08c00",
        "Aviación del adversario: caza, ataque, helicópteros, drones, guerra electrónica y sus bases.", bando="rojo",
        familias=(
            Familia("caza", "Caza y ataque", ("caza", "ataque")),
            Familia("helicopteros", "Helicópteros", ("helicoptero", "helicoptero_artillado")),
            Familia("apoyo", "Transporte, cisterna y alerta temprana",
                    ("avion_transporte", "cisterna", "alerta_temprana", "avion_ge")),
            Familia("drones", "Aeronaves no tripuladas", ("dron_reconocimiento", "dron_ataque", "municion_merodeadora")),
            Familia("bases", "Bases aéreas", ("base_aerea", "punto_recobre")),
        ),
        capacidades=("Superioridad aérea", "Ataque a tierra y al mar", "Guerra electrónica"),
    ),
    Componente(
        "irregular", "Fuerzas irregulares (guerrilla)", "FIR", "#5f3dc4",
        "Grupos armados que no combaten en formación: columnas que se esconden en el monte, células urbanas, "
        "campamentos ocultos y lanchas o avionetas para su abastecimiento. Evitan el combate abierto y buscan "
        "desgastar y hostigar.", bando="rojo",
        familias=(
            Familia("columnas", "Columnas y células", ("columna_irregular", "celula_urbana")),
            Familia("medios", "Medios fluviales y aéreos", ("lancha_irregular", "avioneta_ilicita")),
            Familia("refugios", "Campamentos y refugios", ("campamento_irregular",)),
        ),
        capacidades=("Emboscada y hostigamiento", "Movimiento oculto por terreno cerrado",
                     "Abastecimiento clandestino"),
    ),
    Componente(
        "crimen", "Delincuencia organizada y desestabilización", "DOD", "#868e96",
        "Bandas armadas, bloqueos de vías y tomas de instalaciones que alteran el orden interno; se mezclan con la "
        "población y se dispersan ante la fuerza superior.", bando="rojo",
        familias=(
            Familia("bandas", "Bandas armadas", ("grupo_delictivo",)),
            Familia("bloqueos", "Bloqueos y tomas", ("bloqueo_vial",)),
        ),
        capacidades=("Control de un sector urbano", "Corte de vías", "Hostigamiento a la fuerza pública"),
    ),
]}

COMPONENTES: dict[str, Componente] = FANB  # compatibilidad: los componentes de la FANB
TODOS: dict[str, Componente] = {**FANB, **ADVERSARIO}
ORDEN = tuple(FANB)
ORDEN_ADVERSARIO = tuple(ADVERSARIO)

# Componente por clase cuando la unidad no lo fija a mano.
_FANB_POR_CLASE = {
    "milicia": "milicia", "gnb_seguridad": "gnb",
    # la defensa aeroespacial (sensores y antiaerea de cualquier origen) la conduce el CODAI; los interceptores son de
    # la Aviacion y pasan al CODAI solo cuando el escenario los asigna (componente fijado a mano)
    "radar": "codai", "alerta_temprana": "codai", "antiaerea": "codai", "antiaerea_portatil": "codai",
    "artilleria_antiaerea": "codai", "lanzador_misiles": "armada", "puerto": "armada",
    "base_aerea": "aviacion", "punto_recobre": "aviacion",
    **{c: "gnb" for c in _INFRA},
}
_FANB_POR_TIPO = {"terrestre": "ejercito", "naval": "armada", "aerea": "aviacion", "base": "ejercito"}
_ADV_POR_CLASE = {
    "columna_irregular": "irregular", "celula_urbana": "irregular", "lancha_irregular": "irregular",
    "avioneta_ilicita": "irregular", "campamento_irregular": "irregular",
    "grupo_delictivo": "crimen", "bloqueo_vial": "crimen",
    "base_aerea": "adv_aereo", "punto_recobre": "adv_aereo", "puerto": "adv_naval",
}
_ADV_POR_TIPO = {"terrestre": "adv_terrestre", "naval": "adv_naval", "aerea": "adv_aereo", "base": "adv_terrestre"}


def registro(bando: str) -> dict[str, Componente]:
    """Componentes que puede tener un bando (la FANB para el azul, el adversario para el rojo)."""
    return {"azul": FANB, "rojo": ADVERSARIO}.get(bando, {})


def de_unidad(unidad) -> str:
    """Id del componente de la unidad: el que fijó el escenario (si es de su bando) o el de su clase. "" si es neutral."""
    bando = getattr(unidad, "bando", "azul")
    reg = registro(bando)
    if not reg:
        return ""
    fijado = getattr(unidad, "componente", "") or ""
    if fijado in reg:
        return fijado
    clase, tipo = unidad.clase or "", unidad.tipo
    if bando == "azul":
        return _FANB_POR_CLASE.get(clase) or _FANB_POR_TIPO.get(tipo, "ejercito")
    return _ADV_POR_CLASE.get(clase) or _ADV_POR_TIPO.get(tipo, "adv_terrestre")


def error_de_exclusividad(clase_id: str, bando: str) -> str | None:
    """Motivo por el que una clase no puede estar en ese bando (None si puede)."""
    from app.engine import catalogo  # importacion tardia: catalogo no depende de este modulo

    c = catalogo.CLASES.get(clase_id)
    if c is not None and c.solo_bando and c.solo_bando != bando:
        quien = "la FANB" if c.solo_bando == "azul" else "el adversario"
        return f"{c.nombre} solo puede ser una unidad de {quien}"
    return None


def error_de_componente(componente: str, bando: str) -> str | None:
    """Motivo por el que un componente no corresponde a ese bando (None si corresponde o está vacío)."""
    if componente and componente not in registro(bando):
        return f"El componente {componente!r} no existe en el bando {bando}"
    return None


MANDO_CONJUNTO = {"azul": "Estado Mayor Conjunto (Comandancia en Jefe)", "rojo": "Mando conjunto del adversario"}


def nombre_aula(componente: str, bando: str) -> str:
    """Nombre del aula de un alumno: el Estado Mayor Conjunto del bando o el de su componente."""
    c = registro(bando).get(componente or "")
    return f"Estado Mayor de {c.nombre} ({c.siglas})" if c else MANDO_CONJUNTO.get(bando, "Estado Mayor")


def error_de_aula(usuario, unidad) -> str | None:
    """Motivo por el que el aula del alumno no conduce esa unidad (None si la conduce).

    El aula del Estado Mayor Conjunto (componente vacío) conduce todo el bando; el aula de un componente, con los
    mismos puestos del TIEM, solo las unidades de su componente."""
    propio = getattr(usuario, "componente", "") or ""
    if not propio or unidad is None:
        return None
    de_la_unidad = de_unidad(unidad)
    if de_la_unidad == propio:
        return None
    reg = registro(getattr(unidad, "bando", ""))
    ajeno = reg[de_la_unidad].siglas if de_la_unidad in reg else "otro mando"
    return (f"{getattr(unidad, 'nombre', 'Esa unidad')} pertenece a {ajeno}: la conduce su Estado Mayor o el "
            f"Estado Mayor Conjunto; usted integra el {nombre_aula(propio, usuario.rol)}")


def familia_de(componente_id: str, clase: str) -> str:
    """Id de la familia (subgrupo del apartado) a la que pertenece una clase dentro de un componente."""
    comp = TODOS.get(componente_id)
    if comp is not None:
        for f in comp.familias:
            if clase in f.clases:
                return f.id
    return "otras"


def _dict(c: Componente) -> dict:
    return {"id": c.id, "nombre": c.nombre, "siglas": c.siglas, "color": c.color, "mision": c.mision, "bando": c.bando,
            "capacidades": list(c.capacidades),
            "familias": [{"id": f.id, "nombre": f.nombre, "clases": list(f.clases)} for f in c.familias]}


def publico() -> list[dict]:
    """Definición de los componentes de la FANB para la interfaz."""
    return [_dict(c) for c in FANB.values()]


def publico_adversario() -> list[dict]:
    """Definición de los componentes del adversario para la interfaz."""
    return [_dict(c) for c in ADVERSARIO.values()]
