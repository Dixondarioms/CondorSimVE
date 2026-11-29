"""Sistemas de defensa aerea con sus armas: ZU-23-2, Mistral, RBS 70, S-125 Pechora-2M, Buk-M2E y S-300VM.

Cada sistema es un modelo del catalogo (clase "antiaerea" o "artilleria_antiaerea") con lo que el resto de la
antiaerea no tiene: sus armas (misiles guiados por radar o infrarrojos, y canones), con alcance minimo y maximo,
techo, probabilidad de derribo por misil y misiles por blanco; los misiles listos en los lanzadores y la reserva en
los vehiculos de recarga; radar de vigilancia (ve y alimenta el cuadro) y radar de tiro (guia los misiles); tiempo de
reaccion, canales de tiro, tiempos de despliegue y repliegue, vehiculos y personal.

Enfrentamiento (cada turno de 1 h, `enfrentar`): la bateria tiene 3 600 s de tiempo de fuego (menos lo que tardo en
moverse y desplegarse). Para cada aeronave enemiga que su bando detecta, elige el arma (la que fijo el operador o la
automatica: la de mayor probabilidad que alcance esa altura y distancia) y calcula:
  - la geometria: segun hacia donde vuela la aeronave respecto de la bateria (de frente, de traves o alejandose) el
    misil la alcanza a toda su distancia o solo a una parte (`factor_aspecto`);
  - la exposicion: cuanto tiempo de la hora pasa la aeronave dentro de ese alcance (la cuerda de su trayectoria);
  - las salvas que caben: (exposicion - reaccion) / (reaccion + tiempo de vuelo del misil + evaluacion), limitadas
    por los misiles listos; si se acaban, la bateria recarga desde su reserva y queda inoperativa ese tiempo;
  - la probabilidad de derribo por salva: 1 - (1 - pk)^misiles, con pk afectada por la interferencia enemiga (el
    radar de tiro pierde alcance y precision), la maniobra evasiva de las aeronaves tripuladas, la firma radar
    (furtivos), la cota baja para los misiles guiados por radar y la noche para los canones de punteria optica.
Los derribos esperados restan aeronaves al grupo (su fuerza). Los valores son de referencia (fuentes abiertas) y
didacticos, ajustables; no son datos oficiales de los sistemas.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

from app.engine import geo

TURNO_S = 3600.0
EVALUACION_S = 10.0  # tras cada salva, evaluar el resultado antes de la siguiente
REACCION_CUE_S = 20.0  # si el radar propio no tenia la traza (avisa otro sensor del bando), se suma a la reaccion
# modificadores de la probabilidad de derribo
FACTOR_INTERFERENCIA_PK = 0.6  # misiles guiados por radar dentro de una interferencia enemiga
# Las probabilidades de cada misil son de poligono (pruebas y datos de los fabricantes). En combate rinden bastante menos
# (sorpresa, perturbadores propios de la aeronave, tacticas, fallas): la experiencia historica da entre la cuarta parte y
# la mitad. Vale para la defensa aerea y para los misiles aire-aire (engine/tiempo_real.pk_aire_aire).
FACTOR_COMBATE = 0.5
# disciplina de fuego: disparo-observacion-disparo (una salva por aeronave del grupo en el turno; las que sobreviven se
# baten el turno siguiente), un solo misil por salva lejos (hay tiempo de evaluar y repetir) y una reserva para la
# autodefensa que solo se gasta contra blancos cercanos
ZONA_CERCANA = 0.5  # fraccion del alcance maximo del arma: dentro, salva completa y se puede usar la reserva
RESERVA_AUTODEFENSA = 0.25  # fraccion de la dotacion de misiles que se guarda para blancos cercanos
FACTOR_INTERFERENCIA_ALCANCE = 0.6  # el radar de tiro interferido solo "quema" la interferencia mas cerca
FACTOR_EVASION = {"misil_radar": 0.8, "misil_ir": 0.8, "misil_laser": 0.85, "canon": 0.7}  # aeronave tripulada que maniobra
FACTOR_NOCHE_CANON = 0.6  # punteria optica de noche
FACTOR_COTA_BAJA_RADAR = 0.85  # a pocos metros sobre el suelo el radar de tiro sufre el eco del terreno
# las armas rinden distinto segun el blanco: helicopteros y drones son lentos y bajos (canones), los misiles de
# crucero son pequenos y rapidos, los aviones grandes (alerta temprana, cisternas) son faciles
FACTOR_BLANCO = {
    "helicoptero": 1.5, "helicoptero_artillado": 1.5, "dron_reconocimiento": 1.3, "dron_ataque": 1.3,
    "municion_merodeadora": 1.2, "misil_crucero": 0.6, "alerta_temprana": 1.3, "cisterna": 1.3, "avion_ge": 1.1,
}
TIPOS_ARMA = {"misil_radar": "Misil guiado por radar", "misil_ir": "Misil infrarrojo",
              "misil_laser": "Misil guiado por haz láser (no lo engañan las bengalas ni la interferencia de radar)",
              "canon": "Cañón (puntería óptica)"}


@dataclass(frozen=True)
class Arma:
    id: str
    nombre: str
    tipo: str  # "misil_radar" | "misil_ir" | "misil_laser" | "canon"
    categoria: str  # "largo" | "corto": para que el operador elija
    alcance_min_km: float
    alcance_max_km: float
    altura_min_m: float
    altura_max_m: float
    pk: float  # probabilidad de derribo de un misil (o una rafaga) contra un caza que no maniobra
    por_blanco: int  # misiles (o rafagas) por salva
    velocidad_ms: float  # para el tiempo de vuelo
    cargados: int  # listos en los lanzadores
    reserva: int  # en los vehiculos de transporte y recarga
    recarga_min: float  # tiempo para volver a cargar los lanzadores desde la reserva (inoperativa)

    @property
    def guiado_radar(self) -> bool:
        return self.tipo == "misil_radar"


@dataclass(frozen=True)
class Sistema:
    modelo: str
    armas: tuple[Arma, ...]
    radar_vigilancia_km: float  # 0 = sin radar propio: depende del cuadro de su bando
    radar_tiro_km: float  # 0 = punteria optica o infrarroja
    reaccion_s: float  # de la deteccion al disparo
    canales: int  # blancos que puede batir a la vez
    despliegue_min: float  # de marcha a listo para tirar
    repliegue_min: float  # de listo a marcha
    movilidad: str
    vehiculos: tuple[tuple[int, str], ...]
    personal: int
    nota: str = ""

    def arma(self, arma_id: str | None) -> Arma | None:
        return next((a for a in self.armas if a.id == arma_id), None)

    @property
    def total_vehiculos(self) -> int:
        return sum(n for n, _ in self.vehiculos)


_ZU23 = Arma("zu23", "ZU-23-2 (cañón bitubo de 23 mm)", "canon", "corto", 0.2, 2.5, 0.0, 1500.0, 0.08, 3, 970.0,
             20, 120, 1.0)
SISTEMAS: dict[str, Sistema] = {s.modelo: s for s in [
    Sistema(
        "zu23_2", (_ZU23,), radar_vigilancia_km=0.0, radar_tiro_km=0.0, reaccion_s=6.0, canales=2,
        despliegue_min=1.0, repliegue_min=1.0, movilidad="Remolcada por camión (pesada: cruza ríos por puentes)",
        vehiculos=((2, "montajes ZU-23-2"), (2, "camiones tractores con la munición")), personal=12,
        nota="Defensa cercana de muy baja cota con puntería óptica: no emite, no la detecta la escucha enemiga, "
             "pero de noche tira peor. Depende del cuadro aéreo de su bando para saber qué viene."),
    Sistema(
        "pechora_2m", (
            Arma("5v27de", "5V27DE (largo alcance)", "misil_radar", "largo", 3.5, 32.0, 20.0, 20000.0, 0.6, 2, 900.0,
                 8, 8, 30.0),
            _ZU23,
        ), radar_vigilancia_km=160.0, radar_tiro_km=75.0, reaccion_s=25.0, canales=1,
        despliegue_min=25.0, repliegue_min=25.0, movilidad="Lanzadores y radares sobre camión (pesada)",
        vehiculos=((4, "lanzadores 5P73-2M de 2 misiles"), (1, "radar de tiro SNR-125-2M"),
                   (1, "radar de vigilancia P-18-2"), (1, "puesto de mando de la batería"),
                   (4, "vehículos de transporte y carga de misiles"), (2, "grupos electrógenos"),
                   (2, "montajes ZU-23-2 de defensa cercana"), (2, "camiones tractores")),
        personal=60,
        nota="Batería de mediano alcance modernizada. Un radar de tiro guía un blanco a la vez; recargar los "
             "lanzadores desde los vehículos de carga la deja unos 30 min sin poder tirar con misiles. Los "
             "ZU-23-2 de la batería cubren la cota muy baja."),
    Sistema(
        "buk_m2e", (
            Arma("9m317e", "9M317E (largo alcance)", "misil_radar", "largo", 3.0, 45.0, 15.0, 25000.0, 0.75, 2, 1200.0,
                 12, 8, 13.0),
            Arma("igla_s", "Igla-S (defensa cercana)", "misil_ir", "corto", 0.5, 6.0, 10.0, 3500.0, 0.4, 1, 600.0,
                 4, 8, 1.0),
        ), radar_vigilancia_km=160.0, radar_tiro_km=45.0, reaccion_s=12.0, canales=8,
        despliegue_min=5.0, repliegue_min=5.0, movilidad="Autopropulsada sobre ruedas (chasis MZKT, versión venezolana; pesada)",
        vehiculos=((2, "TELAR 9A317E (radar de tiro y 4 misiles)"), (1, "TEL 9A316E (4 misiles y 8 de recarga)"),
                   (1, "radar de vigilancia 9S18M1-3E"), (1, "puesto de mando 9S510E"),
                   (1, "vehículo de mantenimiento"), (1, "sección Igla-S de defensa cercana")),
        personal=30,
        nota="Batería de mediano alcance con radar de tiro en cada TELAR: hasta 8 blancos a la vez. Recargar los "
             "TELAR desde el TEL toma unos 13 min sin poder tirar con 9M317E. La sección Igla-S cubre la cota baja "
             "cercana sin emitir."),
    Sistema(
        "mistral", (
            Arma("mistral", "Mistral (infrarrojo)", "misil_ir", "corto", 0.5, 6.0, 5.0, 3000.0, 0.6, 1, 800.0, 4, 8, 1.0),
        ), radar_vigilancia_km=0.0, radar_tiro_km=0.0, reaccion_s=5.0, canales=4,
        despliegue_min=1.0, repliegue_min=1.0, movilidad="Portátil sobre trípode o en vehículo ligero",
        vehiculos=((4, "puestos de tiro Mistral sobre trípode"), (2, "vehículos ligeros con los misiles de recarga")),
        personal=16,
        nota="Sección de misiles portátiles de muy corto alcance, de guiado infrarrojo (dispara y olvida): no emite y "
             "la escucha enemiga no la detecta, pero depende del cuadro aéreo de su bando. Cada puesto tira un misil "
             "por blanco; recargar el tubo toma un minuto."),
    Sistema(
        "rbs70", (
            Arma("rbs70", "RBS 70 Mk2 (guiado por láser)", "misil_laser", "corto", 0.2, 8.0, 5.0, 5000.0, 0.6, 1, 600.0,
                 3, 9, 1.0),
        ), radar_vigilancia_km=40.0, radar_tiro_km=0.0, reaccion_s=5.0, canales=3,
        despliegue_min=2.0, repliegue_min=2.0, movilidad="Portátil sobre trípode; radar Giraffe en camión",
        vehiculos=((3, "puestos de tiro RBS 70"), (1, "radar de vigilancia Giraffe"), (2, "vehículos de transporte")),
        personal=18,
        nota="Sección de muy corto alcance guiada por haz láser: el misil sigue el haz que el apuntador mantiene "
             "sobre el blanco, por eso no lo engañan las bengalas ni la interferencia de radar. El radar Giraffe de "
             "la sección la alimenta (y emite: la escucha enemiga lo localiza)."),
    Sistema(
        "s300vm", (
            Arma("9m83me", "9M83ME (largo alcance)", "misil_radar", "largo", 6.0, 150.0, 25.0, 30000.0, 0.8, 2, 1800.0,
                 8, 8, 40.0),
            Arma("9m82me", "9M82ME (muy largo alcance)", "misil_radar", "largo", 13.0, 200.0, 25.0, 30000.0, 0.8, 2,
                 2400.0, 2, 4, 40.0),
        ), radar_vigilancia_km=250.0, radar_tiro_km=200.0, reaccion_s=10.0, canales=6,
        despliegue_min=5.0, repliegue_min=5.0, movilidad="Autopropulsado sobre orugas (pesado)",
        vehiculos=((2, "lanzadores 9A83ME de 4 misiles"), (1, "lanzador 9A82ME de 2 misiles"),
                   (2, "cargadores-lanzadores 9A84ME / 9A85ME"), (1, "radar de vigilancia 9S15M2"),
                   (1, "radar de tiro 9S32ME"), (1, "puesto de mando 9S457ME")),
        personal=60,
        nota="Batería de largo alcance (S-300VM Antey-2500): el radar de tiro 9S32ME guía varios misiles a la vez "
             "hasta 200 km. Recargar los lanzadores desde los cargadores toma unos 40 min sin poder tirar. Muy "
             "visible para la escucha enemiga mientras emite; necesita su defensa cercana."),
    # ---- catalogo ampliado (engine/catalogo_ampliado.py): cifras didacticas, no datos oficiales ----
    Sistema(
        "pantsir_s1", (
            Arma("57e6", "57E6 (misil de corto alcance)", "misil_radar", "corto", 1.2, 20.0, 15.0, 15000.0, 0.7, 1,
                 1300.0, 12, 12, 20.0),
            Arma("2a38m", "2A38M (cañones dobles de 30 mm)", "canon", "corto", 0.2, 4.0, 0.0, 3000.0, 0.15, 2, 960.0,
                 40, 80, 5.0),
        ), radar_vigilancia_km=36.0, radar_tiro_km=24.0, reaccion_s=5.0, canales=4,
        despliegue_min=5.0, repliegue_min=5.0, movilidad="Autopropulsado sobre camión 8x8 (pesado)",
        vehiculos=((1, "vehículo de combate con radares, 12 misiles y 2 cañones dobles"),
                   (1, "vehículo de transporte y recarga")), personal=6,
        nota="Defensa de punto de los sistemas de largo alcance: tira con misiles y cañones contra aviones, helicópteros, "
             "drones y misiles de crucero."),
    Sistema(
        "tor_m2e", (
            Arma("9m338", "9M338 (corto alcance)", "misil_radar", "corto", 1.0, 16.0, 10.0, 10000.0, 0.75, 1, 1000.0,
                 16, 16, 18.0),
        ), radar_vigilancia_km=32.0, radar_tiro_km=20.0, reaccion_s=8.0, canales=4,
        despliegue_min=3.0, repliegue_min=3.0, movilidad="Autopropulsado sobre orugas o ruedas (pesado)",
        vehiculos=((1, "vehículo de combate con radares y 16 misiles"), (1, "vehículo de transporte y recarga")),
        personal=8,
        nota="Vehículo autónomo con radar de búsqueda y de tiro propios: protege a las tropas y a los objetivos "
             "contra aviones, drones y misiles a corta distancia."),
    Sistema(
        "buk_m3", (
            Arma("9m317m", "9M317M (mediano alcance)", "misil_radar", "largo", 2.5, 70.0, 15.0, 35000.0, 0.8, 2,
                 1550.0, 12, 12, 15.0),
        ), radar_vigilancia_km=160.0, radar_tiro_km=70.0, reaccion_s=10.0, canales=12,
        despliegue_min=5.0, repliegue_min=5.0, movilidad="Autopropulsada sobre orugas (pesada)",
        vehiculos=((2, "TELAR 9A317M (radar de tiro y 6 misiles)"), (1, "TEL 9A316M"),
                   (1, "radar de vigilancia 9S18M1-3"), (1, "puesto de mando 9S510M")), personal=30,
        nota="Batería de mediano alcance con misiles en contenedores: más alcance y más blancos a la vez que el "
             "Buk-M2E. Recargar los TELAR desde el TEL toma unos 15 minutos."),
    Sistema(
        "s400", (
            Arma("48n6dm", "48N6DM (largo alcance)", "misil_radar", "largo", 3.0, 250.0, 10.0, 27000.0, 0.8, 2, 2000.0,
                 8, 8, 40.0),
            Arma("9m96", "9M96E2 (mediano alcance)", "misil_radar", "corto", 1.0, 120.0, 5.0, 30000.0, 0.8, 1, 1000.0,
                 8, 8, 40.0),
        ), radar_vigilancia_km=600.0, radar_tiro_km=250.0, reaccion_s=10.0, canales=10,
        despliegue_min=5.0, repliegue_min=5.0, movilidad="Lanzadores y radares sobre camión (pesado)",
        vehiculos=((2, "lanzadores 5P85TE2 de 4 misiles"), (1, "radar de tiro 92N6E"),
                   (1, "radar de vigilancia 91N6E"), (1, "puesto de mando 55K6E")), personal=60,
        nota="Batería estratégica: radar de vigilancia de 600 km y misiles de mediano a muy largo alcance. Muy visible "
             "para la escucha enemiga; necesita defensa cercana (Pantsir)."),
    Sistema(
        "hq9", (
            Arma("hq9", "HQ-9 (largo alcance)", "misil_radar", "largo", 6.0, 200.0, 25.0, 30000.0, 0.75, 2, 1500.0,
                 8, 8, 40.0),
        ), radar_vigilancia_km=300.0, radar_tiro_km=200.0, reaccion_s=12.0, canales=6,
        despliegue_min=6.0, repliegue_min=6.0, movilidad="Lanzadores y radares sobre camión (pesado)",
        vehiculos=((2, "lanzadores de 4 misiles"), (1, "radar de tiro HT-233"), (1, "radar de vigilancia"),
                   (1, "puesto de mando")), personal=50,
        nota="Batería china de largo alcance con lanzamiento vertical."),
    Sistema(
        "patriot", (
            Arma("pac3", "PAC-3 MSE (antimisil)", "misil_radar", "corto", 1.0, 35.0, 50.0, 24000.0, 0.85, 1, 1700.0,
                 12, 12, 45.0),
            Arma("pac2", "PAC-2 GEM-T (largo alcance)", "misil_radar", "largo", 3.0, 160.0, 60.0, 24000.0, 0.75, 2,
                 1700.0, 8, 8, 45.0),
        ), radar_vigilancia_km=180.0, radar_tiro_km=160.0, reaccion_s=9.0, canales=9,
        despliegue_min=15.0, repliegue_min=15.0, movilidad="Lanzadores y radar remolcados (pesado)",
        vehiculos=((2, "lanzadores M903"), (1, "radar AN/MPQ-65"), (1, "estación de control ECS"),
                   (1, "grupo electrógeno")), personal=90,
        nota="Batería de defensa aérea y antimisil: el radar de fase guía varios misiles a la vez. Recargar los "
             "lanzadores toma unos 45 minutos."),
    Sistema(
        "nasams", (
            Arma("amraam", "AIM-120 AMRAAM", "misil_radar", "largo", 1.0, 40.0, 30.0, 16000.0, 0.8, 1, 1200.0,
                 12, 12, 15.0),
            Arma("aim9x", "AIM-9X (infrarrojo)", "misil_ir", "corto", 0.5, 10.0, 10.0, 8000.0, 0.7, 1, 900.0,
                 6, 6, 15.0),
        ), radar_vigilancia_km=75.0, radar_tiro_km=0.0, reaccion_s=6.0, canales=8,
        despliegue_min=10.0, repliegue_min=10.0, movilidad="Lanzadores y radares sobre camión (pesado)",
        vehiculos=((2, "lanzadores de 6 misiles"), (2, "radares Sentinel AN/MPQ-64"), (1, "centro de dirección de fuego")),
        personal=30,
        nota="Batería en red: los radares Sentinel alimentan a lanzadores dispersos; el AMRAAM guía con su propio radar."),
    Sistema(
        "mim23", (
            Arma("mim23b", "MIM-23B Hawk", "misil_radar", "largo", 1.5, 40.0, 30.0, 18000.0, 0.6, 2, 900.0,
                 9, 9, 30.0),
        ), radar_vigilancia_km=100.0, radar_tiro_km=60.0, reaccion_s=20.0, canales=2,
        despliegue_min=30.0, repliegue_min=30.0, movilidad="Lanzadores y radares remolcados (pesado)",
        vehiculos=((3, "lanzadores M192 de 3 misiles"), (1, "radar de búsqueda"), (1, "radar de iluminación"),
                   (1, "puesto de mando")), personal=50,
        nota="Sistema veterano: un radar de iluminación por blanco; tarda en desplegar y en recargar."),
    Sistema(
        "iris_t_slm", (
            Arma("iris_t_sl", "IRIS-T SL", "misil_ir", "largo", 1.0, 40.0, 20.0, 20000.0, 0.8, 1, 1100.0,
                 16, 8, 15.0),
        ), radar_vigilancia_km=250.0, radar_tiro_km=0.0, reaccion_s=6.0, canales=8,
        despliegue_min=10.0, repliegue_min=10.0, movilidad="Lanzadores y radar sobre camión (pesado)",
        vehiculos=((2, "lanzadores de 8 misiles"), (1, "radar TRML-4D"), (1, "puesto de mando")), personal=25,
        nota="Misil infrarrojo de lanzamiento vertical con enlace de datos: no lo engaña la interferencia de radar."),
    Sistema(
        "osa_akm", (
            Arma("9m33m3", "9M33M3 (corto alcance)", "misil_radar", "corto", 1.5, 10.0, 25.0, 5000.0, 0.5, 2, 1000.0,
                 6, 6, 5.0),
        ), radar_vigilancia_km=30.0, radar_tiro_km=20.0, reaccion_s=26.0, canales=1,
        despliegue_min=4.0, repliegue_min=4.0, movilidad="Autopropulsado anfibio sobre ruedas 6x6",
        vehiculos=((1, "vehículo de combate con radares y 6 misiles"), (1, "vehículo de recarga")), personal=5,
        nota="Defensa de las tropas en movimiento: un blanco a la vez."),
    Sistema(
        "igla_s", (
            Arma("9m342", "9M342 Igla-S (infrarrojo)", "misil_ir", "corto", 0.5, 6.0, 10.0, 3500.0, 0.45, 1, 600.0,
                 4, 8, 1.0),
        ), radar_vigilancia_km=0.0, radar_tiro_km=0.0, reaccion_s=8.0, canales=4,
        despliegue_min=1.0, repliegue_min=1.0, movilidad="Portátil",
        vehiculos=((4, "puestos de tiro portátiles"), (1, "vehículo ligero con los misiles de recarga")), personal=12,
        nota="Sección de misiles portátiles infrarrojos: no emite, pero depende del cuadro aéreo de su bando."),
    Sistema(
        "stinger", (
            Arma("fim92", "FIM-92 Stinger (infrarrojo)", "misil_ir", "corto", 0.2, 8.0, 5.0, 3800.0, 0.5, 1, 750.0,
                 4, 8, 1.0),
        ), radar_vigilancia_km=0.0, radar_tiro_km=0.0, reaccion_s=6.0, canales=4,
        despliegue_min=1.0, repliegue_min=1.0, movilidad="Portátil",
        vehiculos=((4, "puestos de tiro portátiles"), (1, "vehículo ligero con los misiles de recarga")), personal=12,
        nota="Sección de misiles portátiles infrarrojos: no emite, pero depende del cuadro aéreo de su bando."),
    Sistema(
        "m_shorad", (
            Arma("fim92_ms", "Stinger (infrarrojo)", "misil_ir", "corto", 0.2, 8.0, 5.0, 3800.0, 0.55, 1, 750.0,
                 8, 8, 5.0),
            Arma("xm914", "XM914 (cañón de 30 mm)", "canon", "corto", 0.2, 3.0, 0.0, 2000.0, 0.1, 2, 1000.0,
                 30, 60, 5.0),
        ), radar_vigilancia_km=20.0, radar_tiro_km=0.0, reaccion_s=5.0, canales=4,
        despliegue_min=0.5, repliegue_min=0.5, movilidad="Autopropulsado sobre Stryker 8x8",
        vehiculos=((4, "Stryker M-SHORAD con radar, Stinger, Hellfire y cañón de 30 mm"),), personal=16,
        nota="Defensa antiaérea de maniobra: acompaña a las brigadas y tira casi sin detenerse."),
    Sistema(
        "gepard", (
            Arma("kdb35", "2 cañones Oerlikon de 35 mm", "canon", "corto", 0.2, 4.0, 0.0, 3000.0, 0.15, 2, 1175.0,
                 32, 64, 10.0),
        ), radar_vigilancia_km=15.0, radar_tiro_km=15.0, reaccion_s=5.0, canales=1,
        despliegue_min=0.5, repliegue_min=0.5, movilidad="Autopropulsado sobre orugas (Leopard 1)",
        vehiculos=((2, "Flakpanzer Gepard con radar de búsqueda y de tiro"),), personal=6,
        nota="Cañones guiados por radar: muy eficaces contra drones, helicópteros y aviones a baja cota."),
    Sistema(
        "zsu23_4", (
            Arma("azp23", "4 cañones AZP-23 de 23 mm", "canon", "corto", 0.2, 2.5, 0.0, 1500.0, 0.12, 2, 970.0,
                 30, 60, 10.0),
        ), radar_vigilancia_km=12.0, radar_tiro_km=12.0, reaccion_s=6.0, canales=1,
        despliegue_min=0.5, repliegue_min=0.5, movilidad="Autopropulsado sobre orugas",
        vehiculos=((2, "ZSU-23-4 Shilka con radar de tiro"),), personal=8,
        nota="Cuatro cañones guiados por radar: temible a muy baja cota, inútil por encima de 1 500 m."),
    Sistema(
        "bofors40", (
            Arma("l70", "Bofors 40 mm L/70 (espoleta de proximidad)", "canon", "corto", 0.2, 4.0, 0.0, 3000.0, 0.1, 2,
                 1000.0, 24, 96, 2.0),
        ), radar_vigilancia_km=0.0, radar_tiro_km=0.0, reaccion_s=8.0, canales=2,
        despliegue_min=2.0, repliegue_min=2.0, movilidad="Remolcado por camión",
        vehiculos=((2, "cañones de 40 mm"), (2, "camiones tractores con la munición")), personal=14,
        nota="Cañones de puntería óptica: no emiten, pero dependen del cuadro aéreo de su bando y de noche tiran peor."),
]}


# ---------------------------------------------------------------------------------------------- estado de la unidad
def sistema(u) -> Sistema | None:
    return SISTEMAS.get(getattr(u, "modelo", "") or "")


def _guardado(u) -> dict:
    try:
        datos = json.loads(getattr(u, "cargas_json", None) or "{}")
    except ValueError:
        datos = {}
    return datos if isinstance(datos, dict) else {}


def cargas(u, s: Sistema | None = None) -> dict[str, int]:
    """Misiles (o rafagas) listos de cada arma; al principio, los lanzadores llenos."""
    s = s or sistema(u)
    if s is None:
        return {}
    listos = _guardado(u).get("listos", {})
    return {a.id: int(listos.get(a.id, a.cargados)) for a in s.armas}


def reservas(u, s: Sistema | None = None) -> dict[str, int]:
    """Misiles de recarga de cada arma (en los vehiculos de transporte y carga). Cada arma lleva la suya; la municion
    de la unidad (%) es el total que queda, y cuando el deposito o el convoy la reponen, lo repuesto se reparte entre
    las armas a las que les falta."""
    s = s or sistema(u)
    if s is None:
        return {}
    guardada = _guardado(u).get("reserva")
    pct = max(0.0, min(100.0, getattr(u, "municion", 100.0) or 0.0))
    if guardada is None:  # aun no tiro: la reserva sigue a la municion de la unidad
        return {a.id: int(math.floor(a.reserva * pct / 100.0 + 1e-9)) for a in s.armas}
    res = {a.id: int(guardada.get(a.id, a.reserva)) for a in s.armas}
    total = reserva_total(s)
    repuesto = int(round(total * pct / 100.0)) - sum(res.values())
    while repuesto > 0:  # reabastecida: una a una, al arma con mas faltante relativo
        faltan = [a for a in s.armas if res[a.id] < a.reserva]
        if not faltan:
            break
        a = max(faltan, key=lambda x: (x.reserva - res[x.id]) / x.reserva)
        res[a.id] += 1
        repuesto -= 1
    return res


def guardar_cargas(u, listos: dict[str, int], reserva: dict[str, int] | None = None) -> None:
    s = sistema(u)
    reserva = reserva if reserva is not None else reservas(u, s)
    u.cargas_json = json.dumps({"listos": listos, "reserva": reserva}, sort_keys=True)
    total = reserva_total(s) if s else 0
    if total:
        u.municion = 100.0 * sum(reserva.values()) / total


def reserva_total(s: Sistema) -> int:
    return sum(a.reserva for a in s.armas)


def reserva_disponible(u, s: Sistema, arma: Arma) -> int:
    return reservas(u, s).get(arma.id, 0)


def arma_elegida(u, s: Sistema | None = None) -> Arma | None:
    s = s or sistema(u)
    return s.arma(getattr(u, "arma_elegida", None)) if s else None


# ---------------------------------------------------------------------------------------------- geometria
def _xy(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, float]:
    """Plano local en km centrado en (lat0, lon0)."""
    return ((lon - lon0) * 111.32 * math.cos(math.radians(lat0)), (lat - lat0) * 110.57)


def factor_aspecto(bat, desde: tuple[float, float] | None, hasta: tuple[float, float]) -> tuple[float, str]:
    """Cuanto del alcance del misil sirve segun el rumbo de la aeronave respecto de la bateria: 1 si viene de frente,
    ~0,8 si pasa de traves, 0,55 si se aleja (el misil tiene que perseguirla). Sin movimiento (orbita): 1."""
    if desde is None:
        return 1.0, "en órbita"
    x0, y0 = _xy(bat.lat, bat.lon, *desde)
    x1, y1 = _xy(bat.lat, bat.lon, *hasta)
    vx, vy = x1 - x0, y1 - y0
    v = math.hypot(vx, vy)
    d = math.hypot(x1, y1)
    if v < 1.0 or d < 1e-6:
        return 1.0, "en órbita"
    coseno = (vx * -x1 + vy * -y1) / (v * d)  # >0: la aeronave se acerca a la bateria
    f = 0.775 + 0.225 * coseno
    etiqueta = "de frente" if coseno > 0.5 else "alejándose" if coseno < -0.5 else "de través"
    return f, etiqueta


def exposicion_s(bat, desde: tuple[float, float] | None, hasta: tuple[float, float], radio_km: float,
                 radio_min_km: float = 0.0) -> float:
    """Segundos de la hora que la aeronave paso dentro del alcance [min, max] (cuerda de su trayectoria del turno)."""

    def dentro_de(radio: float) -> float:
        if radio <= 0:
            return 0.0
        x1, y1 = _xy(bat.lat, bat.lon, *hasta)
        if desde is None:
            return TURNO_S if math.hypot(x1, y1) <= radio else 0.0
        x0, y0 = _xy(bat.lat, bat.lon, *desde)
        dx, dy = x1 - x0, y1 - y0
        largo = math.hypot(dx, dy)
        if largo < 1.0:  # quieta u orbitando: todo el turno donde esta
            return TURNO_S if math.hypot(x1, y1) <= radio else 0.0
        # interseccion del segmento P0 + t*(P1-P0), t en [0,1], con el circulo de radio `radio`
        a = dx * dx + dy * dy
        b = 2 * (x0 * dx + y0 * dy)
        c = x0 * x0 + y0 * y0 - radio * radio
        disc = b * b - 4 * a * c
        if disc <= 0:
            return 0.0
        r = math.sqrt(disc)
        t0, t1 = max(0.0, (-b - r) / (2 * a)), min(1.0, (-b + r) / (2 * a))
        return max(0.0, t1 - t0) * TURNO_S

    return max(0.0, dentro_de(radio_km) - dentro_de(radio_min_km))


def puede_batir(arma: Arma, distancia_km: float, altura_m: float) -> bool:
    return arma.alcance_min_km <= distancia_km <= arma.alcance_max_km and arma.altura_min_m <= altura_m <= arma.altura_max_m


# ---------------------------------------------------------------------------------------------- enfrentamiento
@dataclass
class Disparo:
    blanco_id: int
    arma: Arma
    salvas: int
    misiles: int
    pk: float  # por misil, ya con los modificadores
    p_salva: float  # probabilidad de derribar una aeronave por salva
    derribos: float  # aeronaves derribadas esperadas
    aspecto: str
    distancia_km: float
    exposicion_s: float
    efectos: list[str]
    evasion: bool = False

    def texto(self, nombre_blanco: str) -> str:
        return (f"{self.salvas} salva(s) de {self.arma.nombre} ({self.misiles} disparo(s)) contra {nombre_blanco} "
                f"a {self.distancia_km:.0f} km, {self.aspecto}; {self.exposicion_s / 60:.0f} min en alcance; "
                f"probabilidad por salva {self.p_salva * 100:.0f} %, derribos esperados {self.derribos:.1f}"
                + (f" ({'; '.join(self.efectos)})" if self.efectos else ""))


@dataclass
class Resultado:
    disparos: list[Disparo]
    recargas: list[str]
    sin_fuego: str = ""  # motivo si no pudo tirar
    motivos: dict = None  # blanco_id -> por que no se lo batio

    def __post_init__(self):
        if self.motivos is None:
            self.motivos = {}


def pk_efectivo(arma: Arma, blanco, *, interferida: bool, noche: bool, tripulada: bool, firma: float,
                altura_m: float) -> tuple[float, list[str], bool]:
    pk = arma.pk * FACTOR_COMBATE
    efectos: list[str] = [f"en combate x{FACTOR_COMBATE:.2f}"]
    clase_blanco = getattr(blanco, "clase", "") or ""
    if clase_blanco in FACTOR_BLANCO:
        pk *= FACTOR_BLANCO[clase_blanco]
    if arma.guiado_radar:
        if interferida:
            pk *= FACTOR_INTERFERENCIA_PK
            efectos.append(f"radar de tiro interferido x{FACTOR_INTERFERENCIA_PK:.2f}")
        if firma < 1.0:
            pk *= 0.5 + 0.5 * firma
            efectos.append(f"firma radar reducida x{0.5 + 0.5 * firma:.2f}")
        if altura_m < 100.0:
            pk *= FACTOR_COTA_BAJA_RADAR
            efectos.append(f"cota muy baja (eco del terreno) x{FACTOR_COTA_BAJA_RADAR:.2f}")
    if arma.tipo == "canon" and noche:
        pk *= FACTOR_NOCHE_CANON
        efectos.append(f"puntería óptica de noche x{FACTOR_NOCHE_CANON:.2f}")
    evasion = tripulada
    if evasion:
        pk *= FACTOR_EVASION[arma.tipo]
        efectos.append(f"maniobra evasiva x{FACTOR_EVASION[arma.tipo]:.2f}")
    return max(0.0, min(0.95, pk)), efectos, evasion


def elegir_arma(s: Sistema, forzada: Arma | None, distancia_km: float, altura_m: float, radar_ok: bool,
                radio_radar_km: float, listos: dict[str, int], reserva: dict[str, int]) -> tuple[Arma | None, str]:
    """El arma con que se tira: la que fijo el operador o, en automatico, la de mayor probabilidad que alcance."""

    def apta(a: Arma) -> str:
        if not puede_batir(a, distancia_km, altura_m):
            if not a.altura_min_m <= altura_m <= a.altura_max_m:
                return f"{a.nombre}: fuera de su franja de altura ({a.altura_min_m:.0f}-{a.altura_max_m:.0f} m)"
            return f"{a.nombre}: fuera de alcance ({a.alcance_min_km:g}-{a.alcance_max_km:g} km)"
        if a.guiado_radar and not radar_ok:
            return f"{a.nombre}: radar de tiro apagado"
        if a.guiado_radar and distancia_km > radio_radar_km:
            return f"{a.nombre}: fuera del alcance del radar de tiro ({radio_radar_km:.0f} km)"
        if listos.get(a.id, 0) + reserva.get(a.id, 0) < a.por_blanco:
            return f"{a.nombre}: sin misiles"
        return ""

    if forzada is not None:
        motivo = apta(forzada)
        return (None, motivo) if motivo else (forzada, "")
    candidatas = [a for a in s.armas if not apta(a)]
    if not candidatas:
        return None, "; ".join(apta(a) for a in s.armas)
    return max(candidatas, key=lambda a: (a.pk, a.alcance_max_km)), ""


def enfrentar(bat, blancos: list[dict], *, se_movio: bool, radar_ok: bool, interferida: bool, noche: bool,
              arma_forzada: str | None = None) -> Resultado:
    """Tiro de una bateria durante el turno contra los blancos (dicts con unidad, desde, hasta, altura_m, firma,
    tripulada, aeronaves, traza_propia), ordenados del mas amenazante al menos. Actualiza sus cargas y su municion."""
    s = sistema(bat)
    if s is None:
        return Resultado([], [], "Sin sistema de armas")
    tiempo = TURNO_S
    if se_movio:
        tiempo -= TURNO_S / 2 + (s.repliegue_min + s.despliegue_min) * 60.0
        if tiempo <= 0:
            return Resultado([], [], f"Desplegando tras moverse ({s.despliegue_min:.0f} min)")
    listos = cargas(bat, s)
    reserva = reservas(bat, s)
    forzada = s.arma(arma_forzada) if arma_forzada else arma_elegida(bat, s)
    radio_radar = s.radar_tiro_km * (FACTOR_INTERFERENCIA_ALCANCE if interferida else 1.0)
    canales_tiempo = [tiempo] * max(1, s.canales)  # cada canal de tiro tiene su propia hora
    misiles = [a for a in s.armas if a.tipo != "canon"]
    minimo = math.ceil(RESERVA_AUTODEFENSA * sum(a.cargados + a.reserva for a in misiles))

    def quedan_misiles() -> int:
        return sum(listos[a.id] + reserva[a.id] for a in misiles)
    disparos: list[Disparo] = []
    recargas: list[str] = []
    motivos: dict[int, str] = {}

    for b in blancos:
        d = b["unidad"]
        distancia = geo.distancia_km(bat.lat, bat.lon, d.lat, d.lon)
        arma, motivo = elegir_arma(s, forzada, distancia, b["altura_m"], radar_ok, radio_radar, listos, reserva)
        if arma is None:
            motivos[d.id] = motivo
            continue
        f_asp, aspecto = factor_aspecto(bat, b.get("desde"), b["hasta"])
        alcance = arma.alcance_max_km * f_asp
        if arma.guiado_radar:
            alcance = min(alcance, radio_radar)
        expo = exposicion_s(bat, b.get("desde"), b["hasta"], alcance, arma.alcance_min_km)
        reaccion = s.reaccion_s + (0.0 if b.get("traza_propia", True) else REACCION_CUE_S)
        vuelo = distancia * 1000.0 / arma.velocidad_ms
        ciclo = reaccion + vuelo + EVALUACION_S
        canal = max(range(len(canales_tiempo)), key=lambda i: canales_tiempo[i])
        disponible = min(expo, canales_tiempo[canal]) + EVALUACION_S  # la ultima evaluacion puede ser despues
        if ciclo > disponible:
            motivos[d.id] = (f"{arma.nombre}: la aeronave paso solo {expo / 60:.0f} min a su alcance ({aspecto}) y la "
                             f"bateria necesita {ciclo:.0f} s para reaccionar y que el misil llegue")
            continue
        pk, efectos, evasion = pk_efectivo(arma, d, interferida=interferida, noche=noche, tripulada=b["tripulada"],
                                           firma=b["firma"], altura_m=b["altura_m"])
        cercano = distancia <= arma.alcance_max_km * ZONA_CERCANA
        por_salva = arma.por_blanco if cercano or arma.tipo == "canon" else 1
        p_salva = 1.0 - (1.0 - pk) ** por_salva
        quedan = max(0.0, float(b["aeronaves"]))
        max_salvas = max(1, math.ceil(quedan - 0.05))  # una por aeronave: las que sobreviven, el turno siguiente
        salvas = 0
        usado = 0.0
        derribos = 0.0
        conserva = False
        while usado + ciclo <= disponible and quedan - derribos > 0.05 and salvas < max_salvas:
            if arma.tipo != "canon" and not cercano and quedan_misiles() - por_salva < minimo:
                conserva = True  # guarda la reserva de autodefensa para blancos cercanos
                break
            if listos[arma.id] < por_salva:  # recargar los lanzadores desde la reserva: inoperativa
                if reserva[arma.id] < por_salva or usado + arma.recarga_min * 60.0 + ciclo > disponible:
                    break
                n = min(arma.cargados - listos[arma.id], reserva[arma.id])
                listos[arma.id] += n
                reserva[arma.id] -= n
                usado += arma.recarga_min * 60.0
                recargas.append(f"{bat.nombre} recargó {n} {arma.nombre} desde su reserva: {arma.recarga_min:.0f} min "
                                f"sin poder tirar con ese misil")
            listos[arma.id] -= por_salva
            salvas += 1
            usado += ciclo
            derribos += min(p_salva, quedan - derribos)  # cada salva va por una aeronave del grupo
        if not salvas:
            motivos[d.id] = (f"{arma.nombre}: conserva sus últimos {quedan_misiles()} misiles para su autodefensa "
                             f"(blancos a {arma.alcance_max_km * ZONA_CERCANA:.0f} km o menos)" if conserva
                             else f"{arma.nombre}: sin misiles listos ni tiempo para recargar")
            continue
        canales_tiempo[canal] -= usado
        disparos.append(Disparo(d.id, arma, salvas, salvas * por_salva, pk, p_salva, min(quedan, derribos),
                                aspecto, distancia, expo, efectos, evasion))

    # en el tiempo libre del turno, los lanzadores que quedaron a medias se recargan
    libre = max(canales_tiempo)
    for a in s.armas:
        falta = a.cargados - listos[a.id]
        if falta > 0 and reserva[a.id] > 0 and libre >= a.recarga_min * 60.0:
            n = min(falta, reserva[a.id])
            listos[a.id] += n
            reserva[a.id] -= n
    guardar_cargas(bat, listos, reserva)
    return Resultado(disparos, recargas, motivos=motivos)


# ---------------------------------------------------------------------------------------------- para la interfaz
def arma_dict(a: Arma) -> dict:
    return {"id": a.id, "nombre": a.nombre, "tipo": a.tipo, "tipo_nombre": TIPOS_ARMA[a.tipo], "categoria": a.categoria,
            "alcance_min_km": a.alcance_min_km, "alcance_max_km": a.alcance_max_km, "altura_min_m": a.altura_min_m,
            "altura_max_m": a.altura_max_m, "pk": a.pk, "por_blanco": a.por_blanco, "cargados": a.cargados,
            "reserva": a.reserva, "recarga_min": a.recarga_min}


def sistema_dict(s: Sistema) -> dict:
    return {"modelo": s.modelo, "armas": [arma_dict(a) for a in s.armas], "radar_vigilancia_km": s.radar_vigilancia_km,
            "radar_tiro_km": s.radar_tiro_km, "reaccion_s": s.reaccion_s, "canales": s.canales,
            "despliegue_min": s.despliegue_min, "repliegue_min": s.repliegue_min, "movilidad": s.movilidad,
            "vehiculos": [{"cantidad": n, "descripcion": t} for n, t in s.vehiculos],
            "total_vehiculos": s.total_vehiculos, "personal": s.personal, "nota": s.nota}


def estado_dict(u) -> dict | None:
    """Lo que el operador ve de su bateria: misiles listos y en reserva de cada arma y el arma elegida."""
    s = sistema(u)
    if s is None:
        return None
    listos, reserva = cargas(u, s), reservas(u, s)
    return {"armas": [{"id": a.id, "listos": listos[a.id], "reserva": reserva[a.id]} for a in s.armas],
            "arma_elegida": getattr(u, "arma_elegida", None)}
