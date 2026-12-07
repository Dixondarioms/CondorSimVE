"""Catalogo de clases de unidad: valores por defecto, efectividad por tipo de
objetivo, fidelidad de plataforma (movilidad, cadencia, despliegue, recarga) y
codigo de simbolo (APP-6 / MIL-STD-2525B, validados con milsymbol).

Los valores son parametros de juego (abstracciones didacticas ajustables), no datos
tecnicos de sistemas reales."""

from dataclasses import dataclass, replace

TIPOS = ("terrestre", "aerea", "naval", "base")

# Escalon (tamano de la unidad) -> letra en la posicion 12 del SIDC.
ESCALONES = {
    "": "-", "equipo": "A", "escuadra": "B", "seccion": "C", "peloton": "D",
    "compania": "E", "batallon": "F", "regimiento": "G", "brigada": "H", "division": "I",
}

# Movilidad en tierra: las unidades "ligeras" vadean los rios (a media velocidad); las "pesadas"
# (vehiculos) solo los cruzan sobre un puente o vado tendido por ingenieros.
MOVILIDADES = ("ligera", "pesada", "aerea", "naval", "fija")


@dataclass(frozen=True)
class Clase:
    id: str
    nombre: str
    tipo: str
    dimension: str  # G terrestre/instalacion, A aire, S superficie, U submarino
    funcion: str  # 6 caracteres del SIDC
    velocidad_kmh: float
    alcance_km: float
    deteccion_km: float
    autonomia_km: float  # distancia con el tanque lleno
    ataque_vs: dict  # multiplicador de ataque segun el tipo del objetivo (0 = no puede atacarlo)
    defensa: float
    escalon: str = ""
    suministra: tuple = ()  # tipos de unidad a los que reabastece (solo bases)
    # ---- fidelidad de plataforma ----
    movilidad: str = "pesada"
    penalizacion_movilidad: float = 0.0  # fraccion de velocidad que se pierde (peso, carga, armamento)
    cadencia_fuego: float = 1.0  # 1.0 = normal; consume mas municion y aporta potencia (raiz cuadrada)
    municion_por_ataque: float | None = None  # % de municion por ataque (None = valor del tipo)
    despliegue_turnos: int = 0  # turnos quieta para poder disparar tras moverse
    recarga_turnos: int = 0  # turnos sin poder disparar despues de un ataque
    armamento: str = ""
    vulnerable_emboscada: bool = False  # sufre mucho mas si el atacante no fue detectado
    nodo_movil_km: float = 0.0  # radio de reabastecimiento de un convoy (0 = no es nodo movil)
    carga_max: float = 0.0  # suministros que transporta un convoy (%)
    construye: bool = False  # puede tender puentes y vados
    # ---- sensores, guerra electronica y drones (ver engine/guerra_electronica.py) ----
    firma: float = 1.0  # multiplica la distancia a la que se la detecta (drones: firma radar pequena)
    solo_aereo: bool = False  # sensor que ve aeronaves en vuelo muy lejos, pero lo que esta en tierra solo de cerca
    emisor: bool = False  # emite (radar): la escucha electronica enemiga lo localiza a gran distancia
    escucha_km: float = 0.0  # radio en que localiza emisores enemigos (0 = no escucha)
    interferencia_km: float = 0.0  # radio de la zona que puede interferir (0 = no interfiere)
    dron: bool = False  # aeronave no tripulada: pierde el enlace dentro de una interferencia enemiga
    se_consume: bool = False  # municion merodeadora: se destruye al atacar
    celula: str = ""  # "ge": radares (A-3 D/A) y guerra electronica (C-E)
    defensa_aerea: bool = False  # dispara sola contra aeronaves enemigas detectadas a su alcance (si su fuego esta libre)
    # ---- buques, portaaviones y misiles de crucero (ver engine/misiles.py y engine/aeronaves.py) ----
    misil: bool = False  # misil de crucero en vuelo: autonomo, guiado hacia su blanco, no admite ordenes
    lanza_misiles: bool = False  # puede lanzar salvas de misiles de crucero (orden "lanzar")
    plazas_aeronaves: int = 0  # aeronaves que opera y estaciona (base aerea, portaaviones); 0 = ninguna
    embarcable: bool = False  # la aeronave puede operar desde un portaaviones (helicopteros, drones)
    # ---- bases: existencias (ver engine/logistica.py) ----
    stock_max: float = 0.0  # existencias maximas de combustible y de municion (puntos; 100 = llenar una unidad)
    reposicion_turno: float = 0.0  # puntos que repone cada turno (depositos: la linea de abastecimiento)
    # ---- infraestructura no militar (ver engine/infraestructura.py): "energia" | "combustible" | "comunicaciones" |
    # "puente". Fija, sin armas ni sensores ni personal militar; su estado pesa en lo que el bando puede hacer ----
    infraestructura: str = ""
    # ---- trafico civil (engine/trafico.py): sin armas ni sensores, del bando neutral ----
    civil: bool = False
    # ---- exclusividad por bando (ver engine/componentes.py): "azul" = solo la FANB, "rojo" = solo el adversario ----
    solo_bando: str = ""


def _atk(t=1.0, a=1.0, n=1.0):
    return {"terrestre": t, "aerea": a, "naval": n}


CLASES: dict[str, Clase] = {c.id: c for c in [
    # ---- terrestres ----
    Clase("infanteria", "Infanteria", "terrestre", "G", "UCI---", 30, 10, 8, 300, _atk(1.0, 0.3, 0.4), 1.0,
          "compania", movilidad="ligera"),
    Clase("paracaidistas", "Infantería paracaidista", "terrestre", "G", "UCIA--", 25, 10, 8, 250, _atk(1.05, 0.35, 0.4),
          1.0, "compania", movilidad="ligera",
          armamento="Infantería entrenada para el salto: embarca en un avión de transporte y se lanza en paracaídas sobre "
                    "la zona elegida. Armas ligeras, morteros y misiles antitanque y antiaéreos portátiles; sin vehículos"),
    # ---- Guardia Nacional y Milicia Bolivariana (engine/componentes.py) ----
    Clase("gnb_seguridad", "Seguridad y orden interno (GNB)", "terrestre", "G", "UCIM--", 45, 8, 10, 350,
          _atk(0.9, 0.2, 0.3), 1.0, "compania", movilidad="pesada",
          solo_bando="azul",
          armamento="Compañía de la Guardia Nacional con vehículos ligeros: controla carreteras, puentes y accesos y "
                    "resguarda la infraestructura; combate como infantería motorizada ligera"),
    Clase("milicia", "Milicia Nacional Bolivariana (Guardia Territorial)", "terrestre", "G", "UCI---", 25, 8, 8, 200,
          _atk(0.85, 0.3, 0.3), 0.85, "batallon", movilidad="ligera", solo_bando="azul",
          armamento="Infantería ligera de reserva: guarnece localidades e instalaciones y sostiene la defensa en "
                    "profundidad; más lenta y menos resistente que la unidad regular, pero numerosa"),
    # ---- fuerzas irregulares y desestabilizadoras: solo las puede tener el bando adversario ----
    Clase("columna_irregular", "Columna guerrillera (fuerza irregular)", "terrestre", "G", "UCIL--", 20, 7, 7, 200,
          _atk(0.9, 0.25, 0.2), 0.8, "compania", movilidad="ligera", firma=0.6, solo_bando="rojo",
          armamento="Grupo armado irregular que se mueve por el monte y evita el combate abierto: pequeña firma "
                    "(se la detecta a menos distancia), poca potencia de fuego y poca resistencia si se la fija"),
    Clase("celula_urbana", "Célula armada urbana", "terrestre", "G", "UCIL--", 15, 4, 5, 120,
          _atk(0.6, 0.15, 0.1), 0.6, "equipo", movilidad="ligera", firma=0.4, solo_bando="rojo",
          armamento="Equipo clandestino en una población: casi indetectable de lejos, hostiga y sabotea; no sostiene "
                    "un combate"),
    Clase("grupo_delictivo", "Banda armada (delincuencia organizada)", "terrestre", "G", "UCI---", 35, 5, 6, 250,
          _atk(0.7, 0.1, 0.1), 0.6, "seccion", movilidad="ligera", firma=0.7, solo_bando="rojo",
          armamento="Banda con armas cortas y largas que controla un sector urbano o una vía; se dispersa ante la "
                    "fuerza superior"),
    Clase("bloqueo_vial", "Bloqueo de vía o toma de instalación", "terrestre", "G", "UCE---", 5, 3, 4, 50,
          _atk(0.4, 0.0, 0.0), 0.7, "seccion", movilidad="ligera", solo_bando="rojo",
          armamento="Barricada o toma de un punto crítico por manifestantes violentos o delincuentes: corta la vía y "
                    "obliga a despejarla; casi sin fuego propio"),
    Clase("lancha_irregular", "Lancha artillada irregular", "naval", "S", "CPSB--", 60, 4, 8, 400,
          _atk(0.3, 0.1, 0.4), 0.4, movilidad="naval", firma=0.5, solo_bando="rojo",
          armamento="Lancha rápida de río o costa para contrabando y hostigamiento: veloz, pequeña y poco blindada"),
    Clase("avioneta_ilicita", "Aeronave ilícita (avioneta)", "aerea", "A", "MFC---", 280, 0, 5, 1200,
          _atk(0.0, 0.0, 0.0), 0.3, movilidad="aerea", firma=0.7, solo_bando="rojo",
          armamento="Avioneta que vuela bajo y sin plan de vuelo para transportar ilícitos: sin armas; hay que "
                    "interceptarla o inducirla a aterrizar"),
    Clase("campamento_irregular", "Campamento o refugio irregular", "base", "G", "UUS---", 0, 5, 4, 0,
          _atk(0.1, 0.0, 0.0), 0.7, "", ("terrestre",), movilidad="fija", stock_max=300.0, reposicion_turno=10.0,
          solo_bando="rojo",
          armamento="Refugio oculto con víveres, combustible y municiones de una fuerza irregular; reabastece a sus "
                    "columnas cercanas. Destruirlo corta su logística"),
    Clase("blindado", "Blindados", "terrestre", "G", "UCA---", 45, 15, 8, 250, _atk(1.25, 0.3, 0.9), 1.15,
          "compania"),
    Clase("artilleria", "Artilleria", "terrestre", "G", "UCFH--", 25, 30, 6, 200, _atk(1.3, 0.1, 1.0), 0.7,
          "batallon"),
    Clase("reconocimiento", "Reconocimiento", "terrestre", "G", "UCR---", 60, 6, 16, 350, _atk(0.6, 0.2, 0.3), 0.8,
          "seccion", movilidad="ligera"),
    Clase("antiaerea", "Defensa antiaerea", "terrestre", "G", "UCD---", 30, 20, 20, 250, _atk(0.4, 2.0, 0.2), 0.9,
          "batallon", emisor=True, defensa_aerea=True,
          armamento="Misiles y canones guiados por radar: dispara sola contra aviones enemigos a su alcance si su radar "
                    "emite; la guerra electronica enemiga la localiza y la degrada"),
    Clase("antiaerea_portatil", "Antiaerea portatil (tipo IGLA-S)", "terrestre", "G", "UCDM--", 20, 5, 10, 200,
          _atk(0.0, 2.6, 0.0), 0.6, "equipo", movilidad="ligera", municion_por_ataque=50.0,
          despliegue_turnos=1, recarga_turnos=1, defensa_aerea=True,
          armamento="Sistema portatil antiaereo: debe desplegarse (1 turno quieto) y recargar (1 turno) entre disparos"),
    Clase("artilleria_antiaerea", "Artilleria antiaerea (canones)", "terrestre", "G", "UCDG--", 40, 2.5, 8, 300,
          _atk(0.6, 1.6, 0.3), 0.7, "seccion", defensa_aerea=True,
          armamento="Canones antiaereos de punteria optica: muy baja cota y corto alcance; no emiten (la escucha "
                    "enemiga no los encuentra) pero dependen del cuadro aereo de su bando y de noche tiran peor"),
    Clase("ingenieros", "Ingenieros", "terrestre", "G", "UCEC--", 25, 5, 8, 250, _atk(0.5, 0.1, 0.2), 0.9,
          "compania", movilidad="ligera", construye=True,
          armamento="Tiende vados (rapidos, precarios) y puentes (mas lentos, permiten pasar a los vehiculos)"),
    Clase("transporte", "Transporte logistico (convoy)", "terrestre", "G", "USTM--", 40, 0, 6, 400,
          _atk(0.0, 0.0, 0.0), 0.5, "compania", suministra=("terrestre",), vulnerable_emboscada=True,
          nodo_movil_km=3.0, carga_max=100.0,
          armamento="Convoy: reabastece en marcha a las unidades terrestres a <= 3 km; muy vulnerable a emboscadas"),
    Clase("lanzador_misiles", "Lanzador de misiles de crucero (bateria costera)", "terrestre", "G", "UCMT--", 40, 0,
          10, 400, _atk(0.0, 0.0, 0.0), 0.7, "compania", despliegue_turnos=1, lanza_misiles=True,
          armamento="Sin fuego directo: lanza salvas de misiles de crucero contra blancos terrestres y navales; debe "
                    "desplegarse (1 turno quieto) tras moverse"),
    Clase("lanzador_balistico", "Lanzador de misiles balísticos (tipo Iskander)", "terrestre", "G", "UCMS--", 40, 0,
          10, 500, _atk(0.0, 0.0, 0.0), 0.8, "compania", despliegue_turnos=1,
          armamento="Misiles balísticos de corto alcance (hasta 500 km, unos 6 minutos de vuelo): caen donde estaba el "
                    "blanco al lanzar; solo los derriban los sistemas antimisil (S-300VM, S-400, Patriot, HQ-9, "
                    "destructores con SM-3). Debe desplegarse (1 turno quieto) tras moverse"),
    # ---- sensores (A-3 D/A) y guerra electronica (C-E) terrestres ----
    Clase("radar", "Radar de vigilancia aerea", "terrestre", "G", "ESR---", 15, 0, 150, 150, _atk(0.0, 0.0, 0.0), 0.5,
          "", movilidad="pesada", solo_aereo=True, emisor=True, celula="ge",
          armamento="Radar 3D: ve aeronaves en vuelo hasta 150 km, pero lo que esta en tierra solo a pocos km. "
                    "Emite: la escucha enemiga lo localiza"),
    Clase("guerra_electronica", "Guerra electronica (escucha e interferencia)", "terrestre", "G", "UUMSE-", 35, 40, 10,
          300, _atk(0.0, 0.0, 0.0), 0.6, "compania", movilidad="pesada", escucha_km=120.0, interferencia_km=25.0,
          celula="ge",
          armamento="Escucha: localiza radares e interferidores enemigos hasta 120 km. Interferencia: degrada "
                    "sensores, antiaerea y enlaces de drones enemigos en 25 km a hasta 40 km de la unidad; al emitir se delata"),
    # ---- aereas ----
    Clase("caza", "Caza", "aerea", "A", "MFF---", 900, 80, 60, 1800, _atk(0.7, 1.25, 0.7), 1.0, movilidad="aerea"),
    Clase("ataque", "Ataque a tierra", "aerea", "A", "MFA---", 700, 100, 30, 2000, _atk(1.3, 0.4, 1.2), 0.8,
          movilidad="aerea"),
    Clase("helicoptero", "Helicoptero", "aerea", "A", "MH----", 250, 25, 20, 500, _atk(1.1, 0.3, 0.9), 0.8,
          movilidad="aerea", embarcable=True),
    Clase("helicoptero_artillado", "Helicoptero de transporte artillado", "aerea", "A", "MHU---", 220, 6, 15, 450,
          _atk(0.45, 0.15, 0.3), 0.7, movilidad="aerea", penalizacion_movilidad=0.15, cadencia_fuego=1.6, embarcable=True,
          armamento="Ametralladora de 12,7 mm en afuste: alta cadencia (mas municion), -15 % de velocidad por peso"),
    Clase("avion_ge", "Avion de guerra electronica", "aerea", "A", "MFJ---", 750, 60, 60, 2500, _atk(0.0, 0.0, 0.0),
          0.6, movilidad="aerea", escucha_km=200.0, interferencia_km=40.0,
          armamento="Interferidor en orbita: degrada sensores, antiaerea y enlaces de drones enemigos en 40 km a hasta "
                    "60 km de su posicion; escucha emisores hasta 200 km. Sin armas"),
    Clase("dron_reconocimiento", "Dron de reconocimiento", "aerea", "A", "MFQR--", 150, 0, 45, 1500,
          _atk(0.0, 0.0, 0.0), 0.35, movilidad="aerea", firma=0.5, dron=True, embarcable=True,
          armamento="Camaras electroopticas e infrarrojas, sin armas. Firma radar pequena: se lo detecta a la mitad de distancia"),
    Clase("dron_ataque", "Dron armado", "aerea", "A", "MFQA--", 200, 15, 30, 1200, _atk(0.9, 0.0, 0.6), 0.35,
          movilidad="aerea", firma=0.6, dron=True, municion_por_ataque=50.0, embarcable=True,
          armamento="Misiles guiados ligeros contra vehiculos y buques (2 ataques por carga); firma radar pequena"),
    Clase("municion_merodeadora", "Municion merodeadora (dron kamikaze)", "aerea", "A", "MFQA--", 180, 5, 15, 300,
          _atk(1.4, 0.0, 1.0), 0.2, movilidad="aerea", firma=0.4, dron=True, se_consume=True, embarcable=True,
          armamento="Merodea sobre la zona y se estrella contra el blanco: un solo ataque, se destruye al impactar"),
    Clase("alerta_temprana", "Alerta temprana y control aerotransportado (AEW&C)", "aerea", "A", "MFRW--", 600, 0, 300,
          4000, _atk(0.0, 0.0, 0.0), 0.5, movilidad="aerea", solo_aereo=True, emisor=True,
          armamento="Radar aerotransportado de largo alcance: ve aeronaves en vuelo hasta 300 km por encima del relieve, "
                    "pero lo que esta en tierra solo de cerca. Emite (la escucha enemiga lo localiza). Sin armas"),
    Clase("avion_transporte", "Avión de transporte (tropas y paracaidistas)", "aerea", "A", "MFC---", 550, 0, 20, 3800,
          _atk(0.0, 0.0, 0.0), 0.45, movilidad="aerea", firma=1.5,
          armamento="Sin armas. Embarca tropas ligeras en tierra (en una base) y las desembarca al aterrizar, o lanza "
                    "paracaidistas sobre una zona (orden «Lanzar paracaidistas»). Grande y lento: blanco fácil para la "
                    "antiaérea; necesita escolta"),
    Clase("cisterna", "Avion cisterna (reabastecimiento en vuelo)", "aerea", "A", "MFKB--", 800, 0, 30, 9000,
          _atk(0.0, 0.0, 0.0), 0.5, movilidad="aerea", suministra=("aerea",), nodo_movil_km=40.0, carga_max=100.0,
          armamento="Reabastece de combustible en vuelo (+40 %) a las aeronaves propias a <= 40 km de su orbita; recarga "
                    "su carga en una base aerea propia. Sin armas"),
    Clase("avion_comercial", "Avión comercial", "aerea", "A", "C-----", 850, 0, 0, 12000, _atk(0.0, 0.0, 0.0), 0.3,
          "", movilidad="aerea", firma=1.5, civil=True,
          armamento="Avión de pasajeros o de carga que vuela por una aerovía: sin armas ni sensores militares. Tirarle es "
                    "daño colateral"),
    Clase("misil_balistico", "Misil balístico de corto alcance", "aerea", "A", "WMB---", 5000, 1.5, 0, 750,
          _atk(2.4, 0.0, 1.4), 0.3, "", movilidad="aerea", firma=0.5, se_consume=True, misil=True,
          armamento="Misil balístico en vuelo (engine/balisticos.py): trayectoria alta y muy rápida hacia el punto donde "
                    "estaba el blanco; solo lo derriban los sistemas antimisil en su fase final"),
    Clase("misil_crucero", "Misil de crucero", "aerea", "A", "WMCM--", 850, 5, 0, 1000, _atk(1.5, 0.0, 1.6), 0.3,
          movilidad="aerea", firma=0.3, se_consume=True, misil=True,
          armamento="Salva de misiles guiados hacia su blanco: vuela sola, se estrella contra el blanco (un solo "
                    "ataque) y puede ser derribada antes del impacto por la antiaerea o las patrullas enemigas"),
    # ---- navales ----
    Clase("fragata", "Fragata", "naval", "S", "CLFF--", 40, 40, 30, 4000, _atk(0.6, 0.5, 1.2), 1.0, movilidad="naval",
          lanza_misiles=True,
          armamento="Canon y misiles antibuque y antiaereos de corto alcance; lanza misiles de crucero (orden lanzar)"),
    Clase("patrullero", "Patrullero", "naval", "S", "CPSB--", 55, 20, 20, 1500, _atk(0.4, 0.3, 0.9), 0.7,
          movilidad="naval"),
    Clase("destructor", "Destructor", "naval", "S", "CLDD--", 55, 60, 60, 5000, _atk(0.8, 1.6, 1.4), 1.2,
          movilidad="naval", emisor=True, defensa_aerea=True, lanza_misiles=True,
          armamento="Radar de busqueda aerea y misiles antiaereos: derriba solo aeronaves y misiles enemigos a su "
                    "alcance si su radar emite (la escucha enemiga lo localiza). Misiles antibuque y de crucero"),
    Clase("portaaviones", "Portaaviones", "naval", "S", "CLCV--", 45, 15, 50, 8000, _atk(0.2, 0.5, 0.3), 1.5,
          "", ("aerea",), movilidad="naval", plazas_aeronaves=10, stock_max=1500.0,
          armamento="Base aerea movil: lanza y recibe helicopteros, drones y cazas embarcados (10 plazas). Repone "
                    "sus existencias junto a un puerto propio. Armas propias debiles: necesita escolta"),
    Clase("submarino", "Submarino", "naval", "U", "SC----", 35, 30, 25, 6000, _atk(0.0, 0.0, 1.6), 1.0,
          movilidad="naval", firma=0.25, lanza_misiles=True,
          armamento="Torpedos contra buques y submarinos (30 km) y misiles de crucero a cota periscópica. Sumergido solo "
                    "lo detecta el sonar (a cota periscópica, también un radar o un vigía a menos de 8 km); al atacar se "
                    "delata. No puede atacar aeronaves"),
    Clase("buque_desembarco", "Buque de desembarco anfibio", "naval", "S", "CALS--", 35, 10, 25, 5000,
          _atk(0.4, 0.2, 0.2), 0.9, movilidad="naval",
          armamento="Transporte anfibio de tropas y vehiculos con armas de autodefensa debiles: necesita escolta"),
    Clase("cazaminas", "Cazaminas", "naval", "S", "CMMH--", 25, 5, 15, 3000, _atk(0.1, 0.1, 0.2), 0.6, "",
          movilidad="naval",
          armamento="Sonar de minas y vehículos submarinos: descubre los campos de minas a 5 km y los barre (orden "
                    "«Barrer minas»); dentro de ellos corre poco riesgo"),
    Clase("buque_logistico", "Buque logístico (reabastecimiento en el mar)", "naval", "S", "NR----", 35, 5, 20, 12000,
          _atk(0.05, 0.1, 0.05), 0.7, "", ("naval",), movilidad="naval", nodo_movil_km=5.0, carga_max=300.0,
          armamento="Petrolero de flota: reabastece en el mar (combustible y munición, +40 % por hora) a los buques propios "
                    "a 5 km o menos y repone sus señuelos; se recarga en un puerto propio. Armas de autodefensa débiles: "
                    "necesita escolta"),
    Clase("torpedo", "Torpedo", "naval", "U", "WT----", 75, 1, 0, 50, _atk(0.0, 0.0, 2.2), 0.2, "",
          movilidad="naval", firma=0.4, se_consume=True, misil=True,
          armamento="Torpedo en recorrido hacia su blanco (engine/asw.py): navega solo y lo golpea al llegar; si no lo "
                    "alcanza en su autonomía, se pierde"),
    # ---- trafico civil (engine/trafico.py) ----
    Clase("buque_mercante", "Buque mercante", "naval", "S", "XM----", 28, 0, 0, 20000, _atk(0.0, 0.0, 0.0), 0.8,
          "", movilidad="naval", civil=True,
          armamento="Buque civil (carga o contenedores) que cruza la zona: sin armas ni sensores militares. Tirarle es "
                    "daño colateral"),
    Clase("pesquero", "Pesquero", "naval", "S", "XF----", 18, 0, 0, 5000, _atk(0.0, 0.0, 0.0), 0.4, "",
          movilidad="naval", firma=0.6, civil=True,
          armamento="Embarcación de pesca: va de un caladero a otro dentro de la zona. Tirarle es daño colateral"),
    # ---- bases ----
    Clase("base_aerea", "Base aerea", "base", "G", "IBA---", 0, 25, 6, 0, _atk(0.0, 0.0, 0.0), 1.0, "",
          ("aerea",), movilidad="fija", stock_max=2000.0, plazas_aeronaves=12),
    Clase("punto_recobre", "Punto de recobre operacional (PRO)", "base", "G", "IBA---", 0, 10, 4, 0,
          _atk(0.0, 0.0, 0.0), 0.8, "", ("aerea",), movilidad="fija", stock_max=400.0, plazas_aeronaves=4,
          armamento="Aerodromo avanzado o tramo de carretera: reabastece y rearma a 4 aeronaves cerca del frente (1 turno "
                    "con su personal completo); pista corta o ninguna (solo helicopteros); existencias que reponen los convoyes"),
    Clase("deposito", "Deposito logistico", "base", "G", "UUS---", 0, 20, 5, 0, _atk(0.0, 0.0, 0.0), 1.0, "",
          ("terrestre",), movilidad="fija", stock_max=3000.0, reposicion_turno=150.0),
    Clase("puerto", "Puerto / base naval", "base", "G", "IBN---", 0, 25, 6, 0, _atk(0.0, 0.0, 0.0), 1.0, "",
          ("naval",), movilidad="fija", stock_max=2000.0),
    # ---- infraestructura no militar (objetivos que pesan en la conduccion; ver engine/infraestructura.py) ----
    Clase("termoelectrica", "Central termoelectrica", "base", "G", "IUEF--", 0, 0, 0, 0, _atk(0.0, 0.0, 0.0), 0.9, "",
          movilidad="fija", infraestructura="energia",
          armamento="Genera electricidad con gas o fueloil. Si se la daña, los radares fijos del bando pierden alcance "
                    "(trabajan con generadores de respaldo)"),
    Clase("instalacion_nuclear", "Instalación nuclear", "base", "G", "IUEN--", 0, 0, 0, 0, _atk(0.0, 0.0, 0.0), 1.4, "",
          movilidad="fija",
          armamento="Reactor o centro de investigación nuclear: estructura de hormigón muy resistente. Blanco estratégico "
                    "de algunas operaciones históricas (reproducción)"),
    Clase("hidroelectrica", "Central hidroelectrica", "base", "G", "IUED--", 0, 0, 0, 0, _atk(0.0, 0.0, 0.0), 1.6, "",
          movilidad="fija", infraestructura="energia",
          armamento="Presa y casa de maquinas: genera electricidad. Muy robusta. Si se la daña, los radares fijos del "
                    "bando pierden alcance"),
    Clase("refineria", "Refineria", "base", "G", "IRP---", 0, 0, 0, 0, _atk(0.0, 0.0, 0.0), 0.8, "",
          movilidad="fija", infraestructura="combustible",
          armamento="Produce combustible. Si se la daña, los depositos del bando reponen menos combustible cada turno"),
    Clase("centro_comunicaciones", "Centro de comunicaciones", "base", "G", "IUT---", 0, 0, 0, 0, _atk(0.0, 0.0, 0.0),
          0.8, "", movilidad="fija", infraestructura="comunicaciones",
          armamento="Antenas, enlaces y centrales. Si se lo daña, mas ordenes del bando no llegan a tiempo"),
    Clase("puente", "Puente estrategico", "base", "G", "IT----", 0, 0, 0, 0, _atk(0.0, 0.0, 0.0), 1.2, "",
          movilidad="fija", infraestructura="puente",
          armamento="Por debajo del 50 % de fuerza queda cortado: ninguna unidad terrestre cruza por el"),
]}

# Clase por defecto de cada tipo (compatibilidad con unidades creadas sin clase).
CLASE_POR_TIPO = {"terrestre": "infanteria", "aerea": "caza", "naval": "fragata", "base": "deposito"}


def obtener(clase: str | None, tipo: str) -> Clase:
    """Clase indicada o, si no existe o no corresponde al tipo, la clase por defecto del tipo."""
    c = CLASES.get(clase or "")
    if c is None or c.tipo != tipo:
        c = CLASES[CLASE_POR_TIPO[tipo]]
    return c


def plazas_aeronaves(unidad) -> int:
    """Aeronaves que la unidad puede estacionar y lanzar (base aerea, portaaviones); 0 si no opera aeronaves."""
    return obtener(getattr(unidad, "clase", None), unidad.tipo).plazas_aeronaves


def opera_aeronaves(unidad) -> bool:
    return plazas_aeronaves(unidad) > 0


def es_portaaviones(unidad) -> bool:
    """Opera aeronaves y no es una base fija (se mueve con ellas a bordo)."""
    return unidad.tipo != "base" and opera_aeronaves(unidad)


def es_misil(unidad) -> bool:
    """Arma autoguiada en recorrido: misil de crucero (aereo) o torpedo (naval). No admite ordenes."""
    return obtener(getattr(unidad, "clase", None), unidad.tipo).misil


# ---------------------------------------------------------------------------------------------------------
# Modelos de aeronave: variantes de una clase (p. ej. "caza") con su foto y sus propios valores de juego.
# Las cifras son parametros didacticos relativos entre modelos, no datos tecnicos oficiales.
# ---------------------------------------------------------------------------------------------------------
TAMANO_GRUPO_REFERENCIA = 4  # un grupo de 4 aeronaves rinde "1.0"
MAX_AERONAVES_GRUPO = 8
MAX_AERONAVES_BANDO = 24  # tope de aeronaves de combate en vuelo o en pista por bando (despegues de los alumnos)
MAX_DRONES_BANDO = 16  # los drones tienen su propio tope y no cuentan para el de aeronaves tripuladas


@dataclass(frozen=True)
class Modelo:
    id: str
    clase: str  # clase del catalogo a la que pertenece (define el simbolo APP-6)
    nombre: str
    corto: str  # para rotulos en el mapa
    fabricante: str
    pais: str
    funcion: str
    descripcion: str
    armamento: str
    velocidad_kmh: float
    alcance_km: float
    deteccion_km: float
    autonomia_km: float
    ataque_vs: dict
    defensa: float
    foto: str
    credito: dict  # autor, licencia, url_licencia, pagina
    embarcable: bool | None = None  # opera desde un portaaviones (None = lo que diga su clase)
    firma: float | None = None  # firma radar propia (furtivos); None = la de su clase


_CREDITO_PROPIO = {"autor": "Simulador Fenix (ilustracion propia)", "licencia": "CC0",
                   "url_licencia": "https://creativecommons.org/publicdomain/zero/1.0/",
                   "pagina": "/static/fotos/CREDITOS.md"}

MODELOS: dict[str, Modelo] = {m.id: m for m in [
    Modelo(
        "f16", "caza", "F-16A/B Fighting Falcon", "F-16", "General Dynamics (hoy Lockheed Martin)", "Estados Unidos",
        "Caza multirol monomotor",
        "Caza ligero y muy maniobrable, adquirido por la Aviacion Militar Bolivariana en los anos 80. "
        "Mejor en combate aereo que contra tierra o buques.",
        "Canon M61 de 20 mm, misiles aire-aire de corto y medio alcance, bombas y cohetes.",
        950, 80, 65, 1900, _atk(0.85, 1.3, 0.75), 1.0,
        "", {},  # imagen de su modelo 3D (imagenes3d.json, aplicar_imagenes_3d)
    ),
    Modelo(
        "su30", "caza", "Su-30MK2 Flanker-G", "Su-30", "Sukhoi", "Rusia",
        "Caza multirol biplaza de largo alcance",
        "Caza pesado de dos motores y dos tripulantes, adquirido por la Aviacion Militar Bolivariana a partir de 2006. "
        "Mayor autonomia y radar que el F-16; buena capacidad contra buques y tierra.",
        "Canon de 30 mm, misiles aire-aire de corto y largo alcance, misiles aire-superficie y antibuque.",
        1000, 100, 90, 3000, _atk(0.9, 1.35, 1.1), 1.05,
        "", {},  # imagen de su modelo 3D (imagenes3d.json, aplicar_imagenes_3d)
    ),
    # ---- no tripulados y guerra electronica (cifras didacticas; ilustracion propia hasta tener su foto) ----
    Modelo(
        "uav_reco", "dron_reconocimiento", "Insitu ScanEagle", "ScanEagle", "Insitu (Boeing)", "Estados Unidos",
        "Dron táctico de reconocimiento",
        "Dron pequeño lanzado por catapulta desde tierra o buques, con más de 20 horas de vuelo. Vigila sin ser visto, "
        "pero no lleva armas y dentro de una interferencia enemiga pierde el enlace. Operado por Colombia, Perú y "
        "muchos otros.",
        "Sin armas: cámaras electroópticas e infrarrojas.",
        150, 0, 45, 1500, _atk(0.0, 0.0, 0.0), 0.35,
        "/static/fotos/dron_reconocimiento.svg", _CREDITO_PROPIO,
    ),
    Modelo(
        "uav_armado", "dron_ataque", "Qods Mohajer-6", "Mohajer-6", "Qods Aviation Industry", "Irán",
        "Dron armado táctico",
        "Dron iraní de reconocimiento y ataque con bombas guiadas Qaem; base de los drones venezolanos ANSU. Lento y "
        "frágil si lo detectan; vulnerable a la interferencia de su enlace.",
        "2 a 4 bombas guiadas Qaem (2 ataques por carga).",
        200, 15, 30, 1200, _atk(0.9, 0.0, 0.6), 0.35,
        "/static/fotos/dron_armado.svg", _CREDITO_PROPIO,
    ),
    Modelo(
        "merodeadora", "municion_merodeadora", "IAI Harop", "Harop", "Israel Aerospace Industries", "Israel",
        "Munición merodeadora antirradiación",
        "Munición merodeadora que vuela horas sobre la zona y se lanza contra radares y otros blancos de alto valor. "
        "Muy difícil de detectar; se pierde al atacar.",
        "Carga explosiva de 23 kg (un solo ataque).",
        180, 5, 15, 300, _atk(1.4, 0.0, 1.0), 0.2,
        "/static/fotos/municion_merodeadora.svg", _CREDITO_PROPIO,
    ),
    Modelo(
        "ge_aereo", "avion_ge", "Ilyushin Il-22PP Porubshchik", "Il-22PP", "Ilyushin", "Rusia",
        "Interferencia y escucha desde el aire",
        "Cuatrimotor turbohélice de guerra electrónica: en órbita, fuera del alcance de la defensa enemiga, interfiere "
        "sus radares, su antiaérea y sus enlaces de drones, y localiza sus emisores. Sin armas: necesita escolta.",
        "Interferidores y receptores de escucha; sin armas.",
        600, 60, 60, 4500, _atk(0.0, 0.0, 0.0), 0.5,
        "/static/fotos/avion_ge.svg", _CREDITO_PROPIO,
    ),
    # ---- aviacion embarcada y de apoyo, y misil de crucero ----
    Modelo(
        "caza_embarcado", "caza", "Dassault Rafale M", "Rafale M", "Dassault Aviation", "Francia",
        "Caza polivalente embarcado",
        "Versión naval del Rafale, reforzada y con gancho de apontaje: despega y aterriza en un portaaviones (Charles "
        "de Gaulle). Buena capacidad antibuque y aire-aire.",
        "Cañón de 30 mm, misiles Meteor y MICA, misiles antibuque Exocet AM39 y de crucero SCALP.",
        1000, 100, 110, 2000, _atk(1.1, 1.35, 1.2), 1.0,
        "/static/fotos/caza_embarcado.svg", _CREDITO_PROPIO, embarcable=True,
    ),
    Modelo(
        "helo_ataque", "helicoptero", "Mil Mi-35M Hind-E", "Mi-35M", "Mil (Rostvertol)", "Rusia",
        "Helicóptero de ataque y transporte",
        "Helicóptero de ataque blindado que también lleva 8 soldados. Muy eficaz contra blindados y embarcaciones. "
        "La Aviación Militar venezolana lo opera.",
        "Cañón doble GSh-23V de 23 mm, misiles antitanque Shturm y Ataka, cohetes de 80 mm.",
        280, 25, 20, 550, _atk(1.2, 0.3, 1.0), 0.85,
        "/static/fotos/helo_ataque.svg", _CREDITO_PROPIO,
    ),
    Modelo(
        "helo_transporte", "helicoptero_artillado", "Mil Mi-17V-5 Hip-H", "Mi-17V-5", "Mil (Kazan Helicopters)",
        "Rusia",
        "Helicóptero de transporte medio artillado",
        "Helicóptero de transporte de 30 soldados o 4 t de carga, con ametralladoras en las puertas y cohetes. "
        "La Aviación Militar venezolana lo opera.",
        "Ametralladoras de 7,62 y 12,7 mm en afuste, cohetes de 80 mm (alta cadencia).",
        230, 6, 15, 500, _atk(0.45, 0.15, 0.3), 0.7,
        "/static/fotos/helo_transporte.svg", _CREDITO_PROPIO,
    ),
    Modelo(
        "ataque_ligero", "ataque", "Hongdu K-8W Karakorum", "K-8W", "Hongdu (AVIC)", "China / Pakistán",
        "Entrenador avanzado y ataque ligero a reacción",
        "Entrenador a reacción con capacidad de ataque ligero contra blancos poco defendidos. La Aviación Militar "
        "venezolana lo opera (K-8W). Vulnerable a la antiaérea y a los cazas; solo opera desde bases terrestres.",
        "Cañón de 23 mm en contenedor, cohetes, bombas ligeras y misiles aire-aire de corto alcance.",
        800, 60, 30, 2000, _atk(1.0, 0.3, 0.7), 0.7,
        "/static/fotos/ataque_ligero.svg", _CREDITO_PROPIO,
    ),
    Modelo(
        "crucero", "misil_crucero", "BGM-109 Tomahawk Block IV", "Tomahawk", "Raytheon", "Estados Unidos",
        "Misil de crucero de ataque a tierra",
        "Misil subsónico de vuelo rasante lanzado en salvas desde buques y submarinos, con alcance de más de 1 600 km. "
        "Vuela solo hacia su blanco; la antiaérea enemiga puede derribarlo antes del impacto.",
        "Cabeza de 450 kg (un solo impacto).",
        850, 5, 0, 1600, _atk(1.6, 0.0, 1.4), 0.3,
        "/static/fotos/crucero.svg", _CREDITO_PROPIO,
    ),
    # ---- aeronaves de EE. UU. del 3 de enero de 2026 (plantilla ataque_3_enero_2026). Ilustraciones propias generadas
    #      de las miniaturas 3D (tools/ilustraciones_aeronaves.js); cifras didacticas relativas, no datos oficiales ----
    *[Modelo(i, c, n, k, f, "Estados Unidos", fu, d, a, v, al, de, au, atk, df, f"/static/fotos/{i}.svg", _CREDITO_PROPIO,
             embarcable=e, firma=fi)
      for (i, c, n, k, f, fu, d, a, v, al, de, au, atk, df, e, fi) in [
        ("f22", "caza", "F-22A Raptor", "F-22", "Lockheed Martin / Boeing", "Caza furtivo de superioridad aerea",
         "Caza furtivo de quinta generacion con supercrucero: escolta los paquetes de ataque y barre a los cazas "
         "enemigos. Se lo detecta a menos de un tercio de la distancia normal.",
         "Canon M61 de 20 mm, misiles AIM-120 y AIM-9 en bodegas internas, bombas guiadas GBU-32/39.",
         1500, 120, 150, 3000, _atk(0.9, 1.6, 0.7), 1.3, None, 0.3),
        ("f35a", "caza", "F-35A Lightning II", "F-35A", "Lockheed Martin", "Caza furtivo multirol (supresion de defensas)",
         "Caza furtivo con sensores y guerra electronica integrados, empleado para suprimir y destruir defensas "
         "antiaereas (SEAD/DEAD). Firma radar muy reducida.",
         "Canon de 25 mm, misiles AIM-120, bombas guiadas, AGM-154 JSOW y misiles antirradiacion.",
         1200, 120, 140, 2200, _atk(1.35, 1.2, 1.0), 1.2, None, 0.35),
        ("f35b", "caza", "F-35B Lightning II (STOVL)", "F-35B", "Lockheed Martin", "Caza furtivo de despegue corto",
         "Version de despegue corto y aterrizaje vertical del F-35, de la Infanteria de Marina: opera desde buques de "
         "asalto y pistas cortas. Algo menos de autonomia que el F-35A.",
         "Canon externo de 25 mm, misiles AIM-120 y bombas guiadas.",
         1100, 110, 130, 1700, _atk(1.25, 1.15, 1.0), 1.15, True, 0.35),
        ("fa18ef", "caza", "F/A-18E/F Super Hornet", "F/A-18", "Boeing", "Caza multirol embarcado",
         "Caza naval del ala aerea del portaaviones: ataque a tierra y antibuque, escolta y reabastecimiento entre "
         "aviones de su misma ala.",
         "Canon M61 de 20 mm, misiles AIM-120/AIM-9, JSOW, bombas guiadas y misiles antibuque.",
         1100, 100, 90, 2000, _atk(1.1, 1.25, 1.2), 1.0, True, None),
        ("ea18g", "avion_ge", "EA-18G Growler", "EA-18G", "Boeing", "Ataque electronico embarcado",
         "Version de guerra electronica del Super Hornet: interfiere radares y comunicaciones enemigas y ataca sus "
         "emisores con misiles antirradiacion.",
         "Pods de interferencia, misiles antirradiacion AGM-88 y AIM-120 de autodefensa.",
         1100, 80, 90, 1800, _atk(0.8, 0.3, 0.2), 0.9, True, None),
        ("b1b", "ataque", "B-1B Lancer", "B-1B", "Rockwell (hoy Boeing)", "Bombardero pesado supersonico",
         "Bombardero de largo alcance de ala de geometria variable: lleva la mayor carga de armas guiadas de la fuerza "
         "y llega desde el territorio continental de EE. UU. con reabastecimiento en vuelo.",
         "Hasta 24 armas guiadas por salida: JDAM, JSOW y misiles de crucero JASSM.",
         1100, 150, 60, 12000, _atk(1.8, 0.0, 1.4), 1.0, None, None),
        ("p8a", "ataque", "P-8A Poseidon", "P-8A", "Boeing", "Patrulla maritima y antisubmarina",
         "Avion de patrulla maritima con radar de busqueda de superficie: vigila el mar, sigue buques y submarinos y "
         "puede atacarlos.",
         "Torpedos Mk 54, misiles antibuque Harpoon, sonoboyas.",
         800, 120, 180, 7500, _atk(0.3, 0.0, 1.5), 0.6, None, None),
        ("e2d", "alerta_temprana", "E-2D Advanced Hawkeye", "E-2D", "Northrop Grumman", "Alerta temprana embarcada",
         "Avion de alerta temprana del portaaviones con radar en domo giratorio: vigila el espacio aereo y dirige a "
         "los cazas del ala aerea.",
         "Sin armas: radar AN/APY-9 y enlaces de datos.",
         550, 0, 300, 2700, _atk(0.0, 0.0, 0.0), 0.5, True, None),
        ("e3g", "alerta_temprana", "E-3G Sentry (AWACS)", "E-3G", "Boeing", "Alerta temprana y control",
         "Avion de alerta temprana y control de largo alcance: mantiene la imagen aerea de toda la zona y coordina "
         "los paquetes de ataque.",
         "Sin armas: radar de vigilancia en domo giratorio y enlaces de datos.",
         800, 0, 400, 7400, _atk(0.0, 0.0, 0.0), 0.5, None, None),
        ("rc135", "avion_ge", "RC-135V/W Rivet Joint", "RC-135", "Boeing", "Inteligencia de señales (SIGINT)",
         "Avion de reconocimiento electronico: escucha y localiza radares y comunicaciones a gran distancia. En el "
         "ejercicio, empleelo solo para escuchar (no interfiere en la realidad).",
         "Sin armas: receptores de inteligencia de señales.",
         850, 0, 60, 6500, _atk(0.0, 0.0, 0.0), 0.5, None, None),
        ("ec130h", "avion_ge", "EC-130H Compass Call", "EC-130H", "Lockheed Martin", "Interferencia de comunicaciones",
         "Avion de ataque electronico sobre celula de C-130: interfiere las comunicaciones de mando y los enlaces de "
         "datos del adversario desde fuera del alcance de su defensa.",
         "Sin armas: interferidores de comunicaciones.",
         550, 0, 60, 4000, _atk(0.0, 0.0, 0.0), 0.45, None, None),
        ("kc135", "cisterna", "KC-135R Stratotanker", "KC-135", "Boeing", "Reabastecimiento en vuelo",
         "Avion cisterna: en orbita sobre el mar reabastece de combustible a los cazas y bombarderos propios para "
         "que puedan llegar al blanco y volver.",
         "Sin armas: pertiga de reabastecimiento.",
         850, 0, 30, 9000, _atk(0.0, 0.0, 0.0), 0.5, None, None),
        ("rq170", "dron_reconocimiento", "RQ-170 Sentinel", "RQ-170", "Lockheed Martin", "Reconocimiento furtivo no tripulado",
         "Dron de ala volante furtivo de reconocimiento: vigila en profundidad sin ser detectado (su presencia fue "
         "reportada por videos, no confirmada oficialmente).",
         "Sin armas: sensores electroopticos y de señales.",
         700, 0, 60, 3000, _atk(0.0, 0.0, 0.0), 0.4, None, 0.15),
        ("mq9", "dron_ataque", "MQ-9A Reaper", "MQ-9", "General Atomics", "Dron armado de media altitud",
         "Dron armado de gran autonomia: vigilancia persistente y ataques de precision contra vehiculos y "
         "embarcaciones.",
         "Misiles Hellfire y bombas guiadas GBU-12.",
         370, 15, 50, 3000, _atk(1.0, 0.0, 0.7), 0.35, None, None),
        ("lucas", "municion_merodeadora", "Dron de ataque de un solo uso (tipo LUCAS)", "LUCAS", "SpektreWorks",
         "Ataque de un solo uso",
         "Dron de ataque de bajo costo que se estrella contra el blanco. Se reporto el primer empleo operacional de "
         "este tipo de arma por EE. UU.; el modelo exacto no esta confirmado.",
         "Carga explosiva (un solo ataque).",
         180, 5, 15, 800, _atk(1.4, 0.0, 1.0), 0.2, None, None),
        ("mh47g", "helicoptero_artillado", "MH-47G Chinook (160.º SOAR)", "MH-47G", "Boeing", "Asalto de operaciones especiales",
         "Helicoptero pesado de rotores en tandem del 160.º Regimiento de Aviacion de Operaciones Especiales: inserta "
         "la fuerza de asalto volando rasante sobre el mar, con reabastecimiento en vuelo.",
         "Ametralladoras de 7,62 mm (minigun) en las puertas.",
         280, 6, 15, 1100, _atk(0.5, 0.15, 0.3), 0.8, None, None),
        ("mh60m", "helicoptero_artillado", "MH-60M Black Hawk (160.º SOAR)", "MH-60M", "Sikorsky", "Asalto de operaciones especiales",
         "Helicoptero medio de asalto del 160.º SOAR para la insercion y extraccion de equipos de operaciones especiales.",
         "Ametralladoras de 7,62 mm (minigun) en las puertas.",
         280, 6, 15, 900, _atk(0.5, 0.15, 0.3), 0.75, None, None),
        ("mh60dap", "helicoptero", "MH-60M DAP (Direct Action Penetrator)", "MH-60 DAP", "Sikorsky", "Helicoptero de ataque y escolta",
         "Black Hawk armado del 160.º SOAR: escolta a los helicopteros de asalto y neutraliza la defensa antiaerea "
         "de corto alcance en la zona del objetivo.",
         "Canon de 30 mm, cohetes de 70 mm, misiles Hellfire y miniguns.",
         280, 8, 20, 800, _atk(1.3, 0.3, 0.9), 0.8, None, None),
        ("ah6m", "helicoptero", "AH-6M Little Bird (160.º SOAR)", "AH-6M", "Boeing (MD Helicopters)", "Helicoptero ligero de ataque",
         "Helicoptero ligero de ataque muy agil para el apoyo de fuego cercano a la fuerza de asalto en zona urbana.",
         "Miniguns de 7,62 mm, cohetes de 70 mm y ametralladoras de 12,7 mm.",
         250, 6, 15, 450, _atk(1.0, 0.2, 0.6), 0.55, None, None),
        ("mh6m", "helicoptero_artillado", "MH-6M Little Bird (160.º SOAR)", "MH-6M", "Boeing (MD Helicopters)", "Insercion ligera",
         "Helicoptero ligero que lleva equipos de asalto en bancos exteriores para posarlos en azoteas y espacios reducidos.",
         "Armamento individual de los operadores.",
         250, 3, 12, 450, _atk(0.3, 0.1, 0.1), 0.5, None, None),
      ]],
    # ---- defensa aerea: sistemas con sus armas, radares, tiempos y vehiculos (ver engine/defensa_aerea.py) ----
    Modelo("zu23_2", "artilleria_antiaerea", "ZU-23-2 (sección de 2 montajes)", "ZU-23-2", "Rusia (fabricación bajo licencia)",
           "Rusia", "Artillería antiaérea de muy baja cota",
           "Cañón antiaéreo bitubo de 23 mm remolcado, de puntería óptica. Defensa cercana de bases, puentes y "
           "baterías de misiles contra helicópteros, drones y aviones a muy baja cota.",
           "2 montajes ZU-23-2 (23 mm, 2 tubos cada uno); alcance eficaz 2,5 km y 1 500 m de altura.",
           40, 2.5, 8, 300, _atk(0.6, 1.6, 0.3), 0.7, "/static/fotos/zu23_2.svg", _CREDITO_PROPIO),
    Modelo("pechora_2m", "antiaerea", "S-125 Pechora-2M (batería)", "Pechora-2M", "Almaz-Antey / Defense Systems", "Rusia / Bielorrusia",
           "Sistema de misiles tierra-aire de mediano alcance",
           "Modernización móvil del S-125 Neva/Pechora, operada por la Defensa Antiaérea venezolana. Radar de "
           "vigilancia P-18-2 y radar de tiro SNR-125-2M; misil 5V27DE guiado por radar.",
           "8 misiles 5V27DE en 4 lanzadores (32 km, de 20 m a 20 km de altura) y 8 de recarga; 2 ZU-23-2 de defensa "
           "cercana.",
           30, 32, 160, 400, _atk(0.1, 2.4, 0.1), 0.85, "/static/fotos/pechora_2m.svg", _CREDITO_PROPIO),
    Modelo("buk_m2e", "antiaerea", "Buk-M2E (batería)", "Buk-M2E", "Almaz-Antey", "Rusia",
           "Sistema de misiles tierra-aire de mediano alcance autopropulsado",
           "Sistema autopropulsado sobre ruedas (chasis MZKT en la versión venezolana), operado por la Defensa Antiaérea venezolana. Cada TELAR lleva su "
           "radar de tiro y 4 misiles; el radar de vigilancia 9S18M1-3E alimenta a la batería.",
           "12 misiles 9M317E listos (45 km, de 15 m a 25 km de altura) y 8 de recarga en el TEL; sección Igla-S de "
           "defensa cercana.",
           45, 45, 160, 500, _atk(0.1, 2.8, 0.2), 0.95, "/static/fotos/buk_m2e.svg", _CREDITO_PROPIO),
    Modelo("mistral", "antiaerea_portatil", "Mistral (sección de 4 puestos)", "Mistral", "MBDA", "Francia",
           "Misil tierra-aire portátil de muy corto alcance",
           "Misil infrarrojo de dispara y olvida lanzado desde un trípode (MPCV, ATLAS) o un vehículo ligero. Defensa "
           "cercana contra helicópteros, drones y aviones a baja cota.",
           "4 puestos de tiro con 4 misiles listos y 8 de recarga (6 km, de 5 a 3 000 m de altura).",
           40, 6, 8, 300, _atk(0.1, 1.5, 0.1), 0.6, "/static/fotos/mistral.svg", _CREDITO_PROPIO),
    Modelo("rbs70", "antiaerea", "RBS 70 (sección con radar Giraffe)", "RBS 70", "Saab", "Suecia",
           "Misil tierra-aire de muy corto alcance guiado por láser",
           "Misil guiado por haz láser desde un trípode, operado por la Defensa Antiaérea venezolana. El radar de "
           "vigilancia Giraffe alerta a los puestos de tiro.",
           "3 puestos de tiro con 3 misiles listos y 9 de recarga (8 km, de 5 a 5 000 m de altura); radar Giraffe de 40 km.",
           40, 8, 40, 300, _atk(0.1, 1.7, 0.1), 0.65, "/static/fotos/rbs70.svg", _CREDITO_PROPIO),
    Modelo("s300vm", "antiaerea", "S-300VM Antey-2500 (batería)", "S-300VM", "Almaz-Antey", "Rusia",
           "Sistema de misiles tierra-aire de largo alcance autopropulsado",
           "Sistema autopropulsado sobre orugas, operado por la Defensa Antiaérea venezolana. Radar de vigilancia "
           "9S15M2 y radar de tiro 9S32ME; misiles 9M83ME y 9M82ME.",
           "8 misiles 9M83ME (150 km) y 2 9M82ME (200 km) listos, de 25 m a 30 km de altura, con su recarga en los "
           "cargadores-lanzadores.",
           40, 200, 250, 500, _atk(0.1, 3.2, 0.2), 1.0, "/static/fotos/s300vm.svg", _CREDITO_PROPIO),
]}


# ---- catalogo ampliado (engine/catalogo_ampliado.py): aeronaves, drones, misiles, sistemas terrestres y buques reales
from app.engine.catalogo_ampliado import MODELOS_AMPLIADOS as _AMPLIADOS  # noqa: E402

for (_i, _c, _n, _k, _f, _p, _fu, _d, _a, _v, _al, _de, _au, _atq, _df, _e, _fi) in _AMPLIADOS:
    if _i in MODELOS or _c not in CLASES:
        raise ValueError(f"catalogo ampliado: modelo repetido o de clase desconocida: {_i}")
    MODELOS[_i] = Modelo(_i, _c, _n, _k, _f, _p, _fu, _d, _a, _v, _al, _de, _au, _atk(*_atq), _df, "", {},
                         embarcable=_e, firma=_fi)


def modelo_embarcable(m: Modelo) -> bool:
    return CLASES[m.clase].embarcable if m.embarcable is None else m.embarcable


def es_embarcable(clase_id: str | None, modelo_id: str | None = None) -> bool:
    """La aeronave (su clase y, si lo tiene, su modelo) puede operar desde un portaaviones."""
    m = MODELOS.get(modelo_id or "")
    if m is not None and m.clase == clase_id:
        return modelo_embarcable(m)
    c = CLASES.get(clase_id or "")
    return bool(c and c.embarcable)


def firma(unidad) -> float:
    """Firma radar de la unidad: la de su modelo (aeronaves furtivas) o, si no tiene, la de su clase."""
    m = MODELOS.get(getattr(unidad, "modelo", "") or "")
    clase = obtener(getattr(unidad, "clase", None), unidad.tipo)
    return m.firma if m is not None and m.clase == clase.id and m.firma is not None else clase.firma


def perfil(unidad) -> Clase:
    """Clase de la unidad con los valores de combate de su modelo (si tiene y corresponde a la clase)."""
    base = obtener(getattr(unidad, "clase", None), unidad.tipo)
    m = MODELOS.get(getattr(unidad, "modelo", "") or "")
    if m is None or m.clase != base.id:
        return base
    return replace(base, nombre=m.nombre, ataque_vs=m.ataque_vs, defensa=m.defensa, armamento=m.armamento)


def factor_grupo(unidad) -> float:
    """Un grupo de aeronaves rinde con la raiz de su tamano frente al grupo de referencia (4)."""
    if unidad.tipo != "aerea":
        return 1.0
    n = max(1, int(getattr(unidad, "aeronaves", 1) or 1))
    return max(0.5, min(2.0, (n / TAMANO_GRUPO_REFERENCIA) ** 0.5))


def escalon_grupo(aeronaves: int) -> str:
    """Escalon APP-6 segun el tamano del grupo aereo: pareja, escuadrilla o seccion."""
    return "equipo" if aeronaves <= 2 else "escuadra" if aeronaves <= 4 else "seccion"


def modelo_dict(m: Modelo) -> dict:
    return {
        "id": m.id, "clase": m.clase, "tipo": CLASES[m.clase].tipo, "nombre": m.nombre, "corto": m.corto,
        "fabricante": m.fabricante,
        "pais": m.pais, "funcion": m.funcion, "descripcion": m.descripcion, "armamento": m.armamento,
        "velocidad_kmh": m.velocidad_kmh, "alcance_km": m.alcance_km, "deteccion_km": m.deteccion_km,
        "autonomia_km": m.autonomia_km, "ataque_vs": m.ataque_vs, "defensa": m.defensa,
        "foto": (FOTOS_PROPIAS.get(f"modelos:{m.id}") or {}).get("foto") or m.foto
        or (FOTOS_PROPIAS.get(f"clases:{m.clase}") or FOTOS_CLASE.get(m.clase) or {}).get("foto"),
        "credito": (FOTOS_PROPIAS.get(f"modelos:{m.id}") or {}).get("credito") or m.credito
        or (FOTOS_PROPIAS.get(f"clases:{m.clase}") or FOTOS_CLASE.get(m.clase) or {}).get("credito"),
        "foto_propia": f"modelos:{m.id}" in FOTOS_PROPIAS,
        "embarcable": modelo_embarcable(m), "misil": CLASES[m.clase].misil,
        "firma": m.firma if m.firma is not None else CLASES[m.clase].firma,
        "propio": m.id.startswith("u_"),  # tipo del catalogo propio del instructor (engine/modelos_usuario.py)
    }


def generar_sidc(bando: str, clase: Clase, escalon: str = "") -> str:
    afiliacion = {"azul": "F", "rojo": "H", "neutral": "N"}.get(bando, "U")
    esc = ESCALONES.get(escalon or clase.escalon, "-")
    return f"S{afiliacion}{clase.dimension}P{clase.funcion}-{esc}---"


def como_dict(c: Clase) -> dict:
    return {
        "id": c.id, "nombre": c.nombre, "tipo": c.tipo, "velocidad_kmh": c.velocidad_kmh,
        "alcance_km": c.alcance_km, "deteccion_km": c.deteccion_km, "autonomia_km": c.autonomia_km,
        "escalon": c.escalon, "suministra": list(c.suministra), "movilidad": c.movilidad,
        "penalizacion_movilidad": c.penalizacion_movilidad, "cadencia_fuego": c.cadencia_fuego,
        "despliegue_turnos": c.despliegue_turnos, "recarga_turnos": c.recarga_turnos, "armamento": c.armamento,
        "vulnerable_emboscada": c.vulnerable_emboscada, "nodo_movil_km": c.nodo_movil_km,
        "carga_max": c.carga_max, "construye": c.construye, "firma": c.firma, "solo_aereo": c.solo_aereo,
        "emisor": c.emisor, "escucha_km": c.escucha_km, "interferencia_km": c.interferencia_km, "dron": c.dron,
        "se_consume": c.se_consume, "celula": c.celula, "defensa_aerea": c.defensa_aerea, "stock_max": c.stock_max,
        "reposicion_turno": c.reposicion_turno, "misil": c.misil, "lanza_misiles": c.lanza_misiles,
        "plazas_aeronaves": c.plazas_aeronaves, "embarcable": c.embarcable, "infraestructura": c.infraestructura, "civil": c.civil, "solo_bando": c.solo_bando,
        "ataque_vs": dict(c.ataque_vs), "defensa": c.defensa,
        "foto": (FOTOS_PROPIAS.get(f"clases:{c.id}") or FOTOS_CLASE.get(c.id) or {}).get("foto"),
        "credito": (FOTOS_PROPIAS.get(f"clases:{c.id}") or FOTOS_CLASE.get(c.id) or {}).get("credito"),
        "foto_propia": f"clases:{c.id}" in FOTOS_PROPIAS,
    }


# ---------------------------------------------------------------------------------------------------------
# Ajustes del instructor sin tocar el codigo: backend/data/ajustes_catalogo.json (opcional).
# Sobrescribe campos numericos de clases y modelos y los topes de aeronaves. Formato:
#   {"clases": {"caza": {"velocidad_kmh": 950, "ataque_vs": {"aerea": 1.4}}},
#    "modelos": {"f16": {"alcance_km": 90}},
#    "topes": {"MAX_AERONAVES_BANDO": 32}}
# Las claves que empiezan por "_" (p. ej. "_comentario") se ignoran. Ver data/ajustes_catalogo.ejemplo.json.
# ---------------------------------------------------------------------------------------------------------
import json as _json
import logging as _logging
import os as _os
import sys as _sys
from pathlib import Path as _Path

_log = _logging.getLogger("simulador.catalogo")

RUTA_AJUSTES = _Path(__file__).resolve().parent.parent.parent / "data" / "ajustes_catalogo.json"
VAR_AJUSTES = "SIMULADOR_AJUSTES_CATALOGO"

# Campos que se pueden ajustar (nombre -> tipo esperado). Los enteros no admiten decimales; los flotantes
# aceptan enteros. "ataque_vs" es un dict que se fusiona clave a clave (terrestre / aerea / naval).
_CAMPOS_CLASE = {
    "velocidad_kmh": float, "alcance_km": float, "deteccion_km": float, "autonomia_km": float,
    "defensa": float, "ataque_vs": dict, "stock_max": float, "reposicion_turno": float, "firma": float,
    "escucha_km": float, "interferencia_km": float, "cadencia_fuego": float, "municion_por_ataque": float,
    "despliegue_turnos": int, "recarga_turnos": int, "plazas_aeronaves": int,
}
_CAMPOS_MODELO = {
    "velocidad_kmh": float, "alcance_km": float, "deteccion_km": float, "autonomia_km": float,
    "defensa": float, "ataque_vs": dict,
}
_TOPES = ("MAX_AERONAVES_GRUPO", "MAX_AERONAVES_BANDO", "MAX_DRONES_BANDO")


def _es_numero(valor, tipo) -> bool:
    if isinstance(valor, bool):
        return False
    if tipo is int:
        return isinstance(valor, int)
    return isinstance(valor, (int, float))


def _valores_validos(entrada: dict, campos: dict, actual, donde: str) -> dict:
    """Filtra los campos de una entrada del JSON: devuelve solo los validos, ya con el tipo correcto."""
    cambios = {}
    for campo, valor in entrada.items():
        if campo.startswith("_"):
            continue
        tipo = campos.get(campo)
        if tipo is None:
            _log.warning("ajustes_catalogo: campo desconocido %r en %s (se ignora)", campo, donde)
            continue
        if tipo is dict:
            if not isinstance(valor, dict):
                _log.warning("ajustes_catalogo: %s.%s debe ser un objeto {tipo: factor} (se ignora)", donde, campo)
                continue
            fusion = dict(getattr(actual, campo))
            for objetivo, factor in valor.items():
                if objetivo.startswith("_"):
                    continue
                if objetivo not in TIPOS or objetivo == "base":
                    _log.warning("ajustes_catalogo: %s.%s: tipo de objetivo desconocido %r (se ignora)",
                                 donde, campo, objetivo)
                    continue
                if not _es_numero(factor, float) or factor < 0:
                    _log.warning("ajustes_catalogo: %s.%s.%s debe ser un numero >= 0 (se ignora)",
                                 donde, campo, objetivo)
                    continue
                fusion[objetivo] = float(factor)
            if fusion != getattr(actual, campo):
                cambios[campo] = fusion
            continue
        if not _es_numero(valor, tipo) or valor < 0:
            _log.warning("ajustes_catalogo: %s.%s debe ser un numero %s>= 0 (se ignora)",
                         donde, campo, "entero " if tipo is int else "")
            continue
        cambios[campo] = tipo(valor)
    return cambios


def aplicar_ajustes(ruta=None) -> dict:
    """Aplica los ajustes del instructor a CLASES, MODELOS y los topes de aeronaves.

    `ruta`: archivo JSON; si es None se usa la variable de entorno SIMULADOR_AJUSTES_CATALOGO o, en su
    defecto, backend/data/ajustes_catalogo.json. Si el archivo no existe no se hace nada. Las entradas
    desconocidas o con tipos incorrectos se registran como aviso y se ignoran. Devuelve un resumen
    {"clases": {id: [campos]}, "modelos": {id: [campos]}, "topes": [nombres]} de lo aplicado.
    """
    modulo = _sys.modules[__name__]
    resumen = {"clases": {}, "modelos": {}, "topes": []}
    if ruta is None:
        ruta = _os.environ.get(VAR_AJUSTES) or RUTA_AJUSTES
    ruta = _Path(ruta)
    if not ruta.is_file():
        return resumen
    try:
        datos = _json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        _log.warning("ajustes_catalogo: no se pudo leer %s: %s (se ignora)", ruta, e)
        return resumen
    if not isinstance(datos, dict):
        _log.warning("ajustes_catalogo: %s debe contener un objeto JSON (se ignora)", ruta)
        return resumen

    for seccion, catalogo_sec, campos in (("clases", CLASES, _CAMPOS_CLASE), ("modelos", MODELOS, _CAMPOS_MODELO)):
        entradas = datos.get(seccion) or {}
        if not isinstance(entradas, dict):
            _log.warning("ajustes_catalogo: la seccion %r debe ser un objeto (se ignora)", seccion)
            continue
        for id_, entrada in entradas.items():
            if id_.startswith("_"):
                continue
            actual = catalogo_sec.get(id_)
            if actual is None:
                _log.warning("ajustes_catalogo: %s desconocido %r (se ignora)", seccion[:-1], id_)
                continue
            if not isinstance(entrada, dict):
                _log.warning("ajustes_catalogo: %s.%s debe ser un objeto (se ignora)", seccion, id_)
                continue
            cambios = _valores_validos(entrada, campos, actual, f"{seccion}.{id_}")
            if cambios:
                catalogo_sec[id_] = replace(actual, **cambios)
                resumen[seccion][id_] = sorted(cambios)

    topes = datos.get("topes") or {}
    if not isinstance(topes, dict):
        _log.warning("ajustes_catalogo: la seccion 'topes' debe ser un objeto (se ignora)")
    else:
        for nombre, valor in topes.items():
            if nombre.startswith("_"):
                continue
            if nombre not in _TOPES:
                _log.warning("ajustes_catalogo: tope desconocido %r (se ignora)", nombre)
                continue
            if not _es_numero(valor, int) or valor < 1:
                _log.warning("ajustes_catalogo: topes.%s debe ser un entero >= 1 (se ignora)", nombre)
                continue
            setattr(modulo, nombre, int(valor))
            resumen["topes"].append(nombre)

    for claves in (seccion for seccion in datos if seccion not in ("clases", "modelos", "topes")
                   and not seccion.startswith("_")):
        _log.warning("ajustes_catalogo: seccion desconocida %r (se ignora)", claves)
    if resumen["clases"] or resumen["modelos"] or resumen["topes"]:
        _log.info("ajustes_catalogo: aplicado %s (clases: %s, modelos: %s, topes: %s)", ruta,
                  ", ".join(resumen["clases"]) or "-", ", ".join(resumen["modelos"]) or "-",
                  ", ".join(resumen["topes"]) or "-")
    return resumen


aplicar_ajustes()


# ---------------------------------------------------------------------------------------------------------
# Fotos de referencia (tools/fotos/fotos_referencia.py): frontend/static/fotos/referencias.json reemplaza la
# ilustracion de un modelo por una foto de Wikimedia Commons y da foto a las clases sin modelo (los buques).
#   {"modelos": {"helo_ataque": {"foto": "/static/fotos/ref_helo_ataque.jpg", "obra": "...", "autor": "...",
#                                "licencia": "CC BY-SA 4.0", "url_licencia": "https://...", "pagina": "https://..."}},
#    "clases": {"fragata": {...}}}
# Solo cambia la imagen y su credito, nunca los valores de juego. Las entradas sin archivo se ignoran.
# ---------------------------------------------------------------------------------------------------------
RUTA_FOTOS = _Path(__file__).resolve().parent.parent.parent.parent / "frontend" / "static"
RUTA_REFERENCIAS = RUTA_FOTOS / "fotos" / "referencias.json"
FOTOS_CLASE: dict[str, dict] = {}  # clase -> {"foto": url, "credito": {...}}
# fotos que cargo el instructor ("modelos:<id>" o "clases:<id>" -> {"foto", "credito"}; engine/fotos_usuario.py):
# tienen prioridad sobre la foto de referencia y la ilustracion
FOTOS_PROPIAS: dict[str, dict] = {}
_CAMPOS_CREDITO = ("obra", "autor", "licencia", "url_licencia", "pagina")


def _referencia_valida(entrada, donde: str, raiz: _Path) -> dict | None:
    if not isinstance(entrada, dict) or not all(isinstance(entrada.get(k), str) and entrada[k]
                                                for k in ("foto", *_CAMPOS_CREDITO)):
        _log.warning("referencias de fotos: %s incompleta (se ignora)", donde)
        return None
    foto = entrada["foto"]
    if not foto.startswith("/static/fotos/") or ".." in foto or not (raiz / foto[len("/static/"):]).is_file():
        _log.warning("referencias de fotos: %s: no existe %s (se ignora)", donde, foto)
        return None
    if not entrada["pagina"].startswith("https://"):
        _log.warning("referencias de fotos: %s: el origen debe ser un enlace https (se ignora)", donde)
        return None
    return {"foto": foto, "credito": {k: entrada[k] for k in _CAMPOS_CREDITO}}


def aplicar_referencias(ruta=None, raiz_static=None) -> dict:
    """Aplica las fotos de referencia a MODELOS y FOTOS_CLASE. Devuelve {"modelos": [ids], "clases": [ids]}."""
    ruta = _Path(ruta or RUTA_REFERENCIAS)
    raiz = _Path(raiz_static or RUTA_FOTOS)
    resumen = {"modelos": [], "clases": []}
    if not ruta.is_file():
        return resumen
    try:
        datos = _json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        _log.warning("referencias de fotos: no se pudo leer %s: %s (se ignora)", ruta, e)
        return resumen
    if not isinstance(datos, dict):
        return resumen
    for id_, entrada in (datos.get("modelos") or {}).items():
        if id_ not in MODELOS:
            _log.warning("referencias de fotos: modelo desconocido %r (se ignora)", id_)
            continue
        ref = _referencia_valida(entrada, f"modelos.{id_}", raiz)
        if ref:
            MODELOS[id_] = replace(MODELOS[id_], foto=ref["foto"], credito=ref["credito"])
            resumen["modelos"].append(id_)
    for id_, entrada in (datos.get("clases") or {}).items():
        if id_ not in CLASES:
            _log.warning("referencias de fotos: clase desconocida %r (se ignora)", id_)
            continue
        ref = _referencia_valida(entrada, f"clases.{id_}", raiz)
        if ref:
            FOTOS_CLASE[id_] = ref
            resumen["clases"].append(id_)
    return resumen


# ilustracion propia de cada clase aerea para el modelo que todavia no tiene foto de referencia
ILUSTRACION_CLASE = {
    "caza": "caza_embarcado.svg", "ataque": "ataque_ligero.svg", "helicoptero": "helo_ataque.svg",
    "helicoptero_artillado": "helo_transporte.svg", "avion_ge": "avion_ge.svg",
    "dron_reconocimiento": "dron_reconocimiento.svg", "dron_ataque": "dron_armado.svg",
    "municion_merodeadora": "municion_merodeadora.svg", "misil_crucero": "crucero.svg",
    "alerta_temprana": "e3g.svg", "cisterna": "kc135.svg", "avion_transporte": "ec130h.svg",
}


def completar_fotos() -> list[str]:
    """Los modelos sin foto toman la de su clase (o su ilustracion). Devuelve los ids completados."""
    hechos = []
    for id_, m in list(MODELOS.items()):
        if m.foto:
            continue
        ref = FOTOS_CLASE.get(m.clase)
        if ref:
            MODELOS[id_] = replace(m, foto=ref["foto"], credito=ref["credito"])
        elif m.clase in ILUSTRACION_CLASE:
            MODELOS[id_] = replace(m, foto=f"/static/fotos/{ILUSTRACION_CLASE[m.clase]}", credito=_CREDITO_PROPIO)
        else:
            continue
        hechos.append(id_)
    return hechos


# ---------------------------------------------------------------------------------------------------------
# Imagenes de los modelos 3D (tools/sprites3d/fichas.py): frontend/static/fotos/imagenes3d.json da a las aeronaves
# con modelo 3D propio una imagen dibujada desde ese modelo, en la misma pose y sobre el mismo fondo para todas.
#   {"modelos": {"mig29": {"foto": "/static/fotos/3d_mig29.jpg", "modelo3d": "mig29", "obra": "...", "autor": "...",
#                          "licencia": "CC BY 4.0", "url_licencia": "https://...", "pagina": "https://...",
#                          "plataforma": "Sketchfab"}}}
# Reemplaza a la foto de referencia (y a la del catalogo); el credito lleva "tipo": "modelo3d" para que la ficha
# diga "Imagen: modelo 3D de <autor> (<plataforma>)". Solo cambia la imagen, nunca los valores de juego.
# ---------------------------------------------------------------------------------------------------------
RUTA_IMAGENES_3D = RUTA_FOTOS / "fotos" / "imagenes3d.json"


def aplicar_imagenes_3d(ruta=None, raiz_static=None) -> list[str]:
    """Aplica las imagenes de los modelos 3D a MODELOS. Devuelve los ids aplicados."""
    ruta = _Path(ruta or RUTA_IMAGENES_3D)
    raiz = _Path(raiz_static or RUTA_FOTOS)
    if not ruta.is_file():
        return []
    try:
        datos = _json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        _log.warning("imagenes 3D: no se pudo leer %s: %s (se ignora)", ruta, e)
        return []
    aplicados = []
    for id_, entrada in ((datos.get("modelos") or {}) if isinstance(datos, dict) else {}).items():
        if id_ not in MODELOS:
            _log.warning("imagenes 3D: modelo desconocido %r (se ignora)", id_)
            continue
        ref = _referencia_valida(entrada, f"imagenes3d.{id_}", raiz)
        if ref:
            plataforma = entrada.get("plataforma") if isinstance(entrada.get("plataforma"), str) else ""
            ref["credito"].update(tipo="modelo3d", plataforma=plataforma)
            MODELOS[id_] = replace(MODELOS[id_], foto=ref["foto"], credito=ref["credito"])
            aplicados.append(id_)
    return aplicados


aplicar_referencias()
aplicar_imagenes_3d()
completar_fotos()
