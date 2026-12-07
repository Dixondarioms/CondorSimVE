"""Consulta de clases de terreno a partir de las grillas generadas por tools/preparar_terreno.py
(elevacion SRTM + cobertura WorldCover + ciudades), una por region del mapa.

Hay varias regiones superpuestas con distinta resolucion (Venezuela a ~300 m, America a ~1 km, el mundo si el
usuario lo genero, recuadros a medida): en cada punto se consulta la mas detallada que lo cubra. Cada region vive
en backend/data/terreno/<id>/ (meta.json + clases.bin.z)."""

import json
import math
import zlib
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "terreno"
# foto satelital por region (tools/preparar_satelite.py): tiles_sat/<id>/{z}/{x}/{y}.jpg
TILES_SAT_DIR = Path(__file__).resolve().parents[2] / "frontend" / "static" / "tiles_sat"
# capas de referencia por region (fronteras, rios, carreteras, infraestructura...): static/geo/<id>/
GEO_DIR = Path(__file__).resolve().parents[2] / "frontend" / "static" / "geo"

AGUA, LLANO, BOSQUE, URBANO, MONTANA, PANTANO, RIO = 0, 1, 2, 3, 4, 5, 6
NOMBRES = {
    AGUA: "agua", LLANO: "llano", BOSQUE: "bosque", URBANO: "urbano", MONTANA: "montana", PANTANO: "pantano",
    RIO: "rio",
}

# Factor sobre la fuerza defensiva de una unidad terrestre segun el terreno.
FACTOR_DEFENSA = {
    "agua": 1.0, "llano": 1.0, "bosque": 1.3, "urbano": 1.5, "montana": 1.6, "pantano": 1.0, "rio": 1.0,
}
# Fraccion de velocidad de una unidad terrestre segun el terreno (0 = intransitable). En "rio" es el
# vadeo a pie; los vehiculos pesados no lo cruzan sin puente o vado (ver engine/movimiento.py).
FACTOR_MOVIMIENTO = {
    "agua": 0.0, "llano": 1.0, "bosque": 0.6, "urbano": 0.7, "montana": 0.4, "pantano": 0.5, "rio": 0.5,
}
# Carreteras (tools/preparar_vias.py): nivel de via por celda y velocidad que permiten a las unidades terrestres,
# por encima de la del terreno que atraviesan. Donde una via cruza un rio o el agua hay un puente.
VIA_SECUNDARIA, VIA_PRINCIPAL = 1, 2
NOMBRES_VIA = {VIA_SECUNDARIA: "carretera secundaria", VIA_PRINCIPAL: "carretera principal"}
FACTOR_VIA = {VIA_SECUNDARIA: 1.25, VIA_PRINCIPAL: 1.5}
FACTOR_PUENTE = 0.9  # cruce de un rio o del agua por el puente de la carretera (como un puente de ingenieros)
# Multiplicador del radio de deteccion enemigo sobre un objetivo terrestre.
OCULTAMIENTO = {
    "agua": 1.0, "llano": 1.0, "bosque": 0.6, "urbano": 0.7, "montana": 0.75, "pantano": 0.9, "rio": 1.0,
}


class Teselada:
    """Grilla de un byte por celda (clases de terreno, carreteras) guardada en bloques de LADO x LADO celdas: el bloque
    que es todo igual (mar abierto, campo sin carreteras) es un solo numero y los demas van comprimidos; solo se
    descomprimen los que se consultan (los ultimos MAX_BLOQUES). La region America ocupaba 400 MB descomprimida y el
    mundo 180 MB; asi, unos pocos MB. Se lee igual que los bytes de antes: grilla[indice]."""

    LADO = 256
    MAX_BLOQUES = 400  # bloques descomprimidos a mano (64 KB cada uno: a lo sumo 25 MB por grilla)

    def __init__(self, datos: bytes, ancho: int, alto: int):
        self.ancho, self.alto = ancho, alto
        lado = self.LADO
        self.por_fila = -(-ancho // lado)
        self.bloques: list = []
        vista = memoryview(datos)
        for by in range(0, alto, lado):
            for bx in range(0, ancho, lado):
                w = min(lado, ancho - bx)
                filas = [vista[(y * ancho + bx):(y * ancho + bx + w)] for y in range(by, min(by + lado, alto))]
                primero = filas[0][0]
                if all(f.tobytes().count(primero) == w for f in filas):  # todo el bloque vale lo mismo
                    self.bloques.append(primero)
                else:
                    self.bloques.append((w, zlib.compress(b"".join(filas), 1)))
        self._abiertos: dict[int, tuple[int, bytes]] = {}

    def __getitem__(self, i: int) -> int:
        y, x = divmod(i, self.ancho)
        k = (y // self.LADO) * self.por_fila + x // self.LADO
        b = self.bloques[k]
        if type(b) is int:
            return b
        abierto = self._abiertos.get(k)
        if abierto is None:
            if len(self._abiertos) >= self.MAX_BLOQUES:
                self._abiertos = {}  # se reemplaza entero (seguro entre hilos): los que se usan se abren de nuevo
            abierto = self._abiertos[k] = (b[0], zlib.decompress(b[1]))
        return abierto[1][(y % self.LADO) * abierto[0] + x % self.LADO]

    def __len__(self) -> int:
        return self.ancho * self.alto

    def bytes_en_memoria(self) -> int:
        return sum(len(b[1]) for b in self.bloques if type(b) is not int) + len(self._abiertos) * self.LADO ** 2


class Grilla:
    """Grilla de clases de una region: teselas [x0, x0+ancho/256) x [y0, y0+alto/256) del zoom z."""

    def __init__(self, meta: dict, clases: bytes, elevacion: memoryview | None = None, vias: bytes | None = None):
        self.meta = meta
        self.clases = clases
        # nivel de via por celda (0 ninguna, 1 secundaria, 2 principal), mismo indice que las clases
        self.vias = vias
        # alturas (m, enteros de 16 bits) a 1/elev_paso de la resolucion de las clases (tools/preparar_elevacion.py)
        self.elevacion = elevacion

    def altura(self, lat: float, lon: float) -> float | None:
        """Metros sobre el nivel del mar del punto (lo mas alto de su celda), o None si la region no tiene alturas
        o el punto cae fuera."""
        if self.elevacion is None:
            return None
        # la linea de vista lo pide miles de veces por vuelta del reloj: las constantes de la grilla se calculan una vez
        # y un punto fuera de la region se descarta por la longitud antes de la cuenta de la latitud
        k = self.__dict__.get("_constantes_altura")
        if k is None:
            m = self.meta
            paso = m.get("elev_paso", 1)
            k = self._constantes_altura = (2 ** self.z * 256, m["x0"] * 256, m["y0"] * 256, paso,
                                           m.get("elev_ancho", m["ancho"] // paso), m.get("elev_alto", m["alto"] // paso))
        n, x0, y0, paso, ancho, alto = k
        x = (lon + 180.0) / 360.0 * n - x0
        xi = int(x) // paso
        if x < 0 or not 0 <= xi < ancho:
            return None
        lat = max(-85.0, min(85.0, lat))
        s = math.sin(math.radians(lat))
        y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n - y0
        yi = int(y) // paso
        if y < 0 or not 0 <= yi < alto:
            return None
        return float(self.elevacion[yi * ancho + xi])

    def altura_suave(self, lat: float, lon: float) -> float | None:
        """Como altura(), pero interpolada entre los centros de las cuatro celdas vecinas: para dibujar el relieve con
        mas puntos que celdas (la vista 3D de cerca) sin que salga en escalones. None fuera de la region."""
        if self.altura(lat, lon) is None:
            return None
        n, x0, y0, paso, ancho, alto = self._constantes_altura
        lat = max(-85.0, min(85.0, lat))
        s = math.sin(math.radians(lat))
        fx = ((lon + 180.0) / 360.0 * n - x0) / paso - 0.5
        fy = ((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n - y0) / paso - 0.5
        i, j = math.floor(fx), math.floor(fy)
        dx, dy = fx - i, fy - j
        e = self.elevacion
        def h(a: int, b: int) -> float:
            return float(e[min(alto - 1, max(0, b)) * ancho + min(ancho - 1, max(0, a))])
        return (h(i, j) * (1 - dx) * (1 - dy) + h(i + 1, j) * dx * (1 - dy)
                + h(i, j + 1) * (1 - dx) * dy + h(i + 1, j + 1) * dx * dy)

    @property
    def id(self) -> str:
        return self.meta.get("id", "venezuela")

    @property
    def z(self) -> int:
        return int(self.meta["z"])

    def indice(self, lat: float, lon: float) -> int | None:
        """Posicion en `clases` de la celda que contiene el punto, o None si cae fuera de la region. (Lo llaman
        millones de veces las rutas de las unidades de tierra: las constantes se calculan una vez y un punto fuera de
        la region se descarta por la longitud antes de la cuenta de la latitud.)"""
        k = self.__dict__.get("_constantes_indice")
        if k is None:
            m = self.meta
            k = self._constantes_indice = (2 ** self.z * 256, m["x0"] * 256, m["y0"] * 256, m["ancho"], m["alto"])
        n, x0, y0, ancho, alto = k
        xi = int((lon + 180.0) / 360.0 * n - x0)
        if not 0 <= xi < ancho:
            return None
        s = math.sin(math.radians(max(-85.0, min(85.0, lat))))
        yi = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n - y0)
        if not 0 <= yi < alto:
            return None
        return yi * ancho + xi

    def resumen(self) -> dict:
        """Lo que necesita el frontend para dibujar la region (GET /api/terreno/mapas)."""
        m = self.meta
        return {"id": self.id, "nombre": m.get("nombre", self.id), "bbox": m.get("bbox"), "z": self.z,
                "z_min": int(m.get("z_min", max(2, self.z - 4))), "metros_por_pixel": m.get("metros_por_pixel"),
                "satelite": satelite_de(self.id), "capas": capas_de(self.id),
                # tamano de la celda de las alturas (la vista 3D no pide el relieve mas fino que esto)
                "metros_alturas": (m.get("metros_por_pixel") or 0) * m.get("elev_paso", 1) if self.elevacion is not None else None}


def capas_de(id_: str) -> list[str]:
    """Capas de referencia que tiene la region en frontend/static/geo/<id>/ (fronteras, rios, carreteras,
    infraestructura...): la pantalla pide solo esas (antes pedia todas y las que faltaban llenaban la consola de avisos)."""
    carpeta = GEO_DIR / id_
    if not carpeta.is_dir():
        return []
    return sorted(f.stem for f in carpeta.iterdir() if f.is_file() and f.suffix in (".geojson", ".json"))


def satelite_de(id_: str) -> dict | None:
    """Zooms {z_min, z_max} de la foto satelital descargada para la region, o None si no tiene."""
    carpeta = TILES_SAT_DIR / id_
    if not carpeta.is_dir():
        return None
    zooms = sorted(int(p.name) for p in carpeta.iterdir() if p.is_dir() and p.name.isdigit() and any(p.iterdir()))
    return {"z_min": zooms[0], "z_max": zooms[-1]} if zooms else None


class Terreno:
    def __init__(self, meta: dict | None = None, clases: bytes | None = None, grillas: list[Grilla] | None = None):
        # (meta, clases) se conserva por compatibilidad: una sola region
        self.grillas = list(grillas or [])
        if meta is not None and clases is not None:
            self.grillas.append(Grilla(meta, clases))
        self.grillas.sort(key=lambda g: -g.z)  # de mas a menos detallada

    @property
    def disponible(self) -> bool:
        return bool(self.grillas)

    @property
    def meta(self) -> dict | None:
        return self.grillas[0].meta if self.grillas else None

    def regiones(self) -> list[dict]:
        return [g.resumen() for g in self.grillas]

    def via(self, lat: float, lon: float) -> int:
        """Nivel de carretera en (lat, lon): 0 ninguna, 1 secundaria, 2 principal (region mas detallada con vias)."""
        for g in self.grillas:
            if g.vias is None:
                continue
            i = g.indice(lat, lon)
            if i is not None:
                return g.vias[i]
        return 0

    def clase_y_via(self, lat: float, lon: float) -> tuple[str, int]:
        """clase(lat, lon) y via(lat, lon) en una sola pasada: cada region calcula la celda una vez (las rutas de las
        unidades de tierra lo consultan millones de veces)."""
        if type(self).clase is not Terreno.clase or type(self).via is not Terreno.via:
            return self.clase(lat, lon), self.via(lat, lon)  # un terreno que redefine clase o via (las pruebas)
        clase, via = None, None
        for g in self.grillas:
            if clase is not None and (via is not None or g.vias is None):
                continue
            i = g.indice(lat, lon)
            if i is None:
                continue
            if clase is None:
                clase = NOMBRES.get(g.clases[i], "llano")
            if via is None and g.vias is not None:
                via = g.vias[i]
            if via is not None:
                break
        return clase or "llano", via or 0

    def clase(self, lat: float, lon: float) -> str:
        """Nombre de la clase de terreno en (lat, lon), segun la region mas detallada que cubra el punto.
        Fuera de toda grilla: llano."""
        for g in self.grillas:
            i = g.indice(lat, lon)
            if i is not None:
                return NOMBRES.get(g.clases[i], "llano")
        return "llano"

    @property
    def tiene_elevacion(self) -> bool:
        """Si hay alturas cargadas: sin ellas el motor no calcula linea de vista (todo se ve, como antes)."""
        return any(g.elevacion is not None for g in self.grillas)

    def altura(self, lat: float, lon: float) -> float | None:
        """Metros sobre el nivel del mar en (lat, lon) segun la region mas detallada con alturas que lo cubra."""
        for g in self.grillas:
            h = g.altura(lat, lon)
            if h is not None:
                return h
        return None

    def altura_suave(self, lat: float, lon: float) -> float | None:
        """altura() interpolada entre celdas vecinas (Grilla.altura_suave), en la region mas detallada que lo cubra."""
        for g in self.grillas:
            h = g.altura_suave(lat, lon)
            if h is not None:
                return h
        return None

    def hay_rio_cerca(self, lat: float, lon: float, radio_km: float = 1.0) -> bool:
        """True si hay una celda de rio a <= radio_km (se muestrea el punto y 8 direcciones)."""
        if self.clase(lat, lon) == "rio":
            return True
        d_lat = radio_km / 111.32
        d_lon = radio_km / (111.32 * max(0.05, math.cos(math.radians(lat))))
        for i in range(8):
            a = i * math.pi / 4
            if self.clase(lat + d_lat * math.sin(a), lon + d_lon * math.cos(a)) == "rio":
                return True
        return False

    def ubicacion_valida(self, tipo: str, lat: float, lon: float) -> bool:
        """Una unidad de tierra (o una base) no puede estar en el agua; una naval solo en el agua."""
        if tipo in ("terrestre", "base"):
            return self.clase(lat, lon) != "agua"
        if tipo == "naval":
            return self.clase(lat, lon) == "agua"
        return True

    def lugar_valido(self, tipo: str, lat: float, lon: float, margen_km: float = 0.4,
                     max_km: float = 40.0) -> tuple[float, float]:
        """El punto en tierra mas cercano a (lat, lon) para una unidad de tierra o una base (las navales no se mueven:
        pueden ir por un rio o fuera de los mapas de terreno). Si ya esta en tierra, el
        mismo; si no, se busca en anillos cada 250 m (36 rumbos) uno que lo sea con `margen_km` alrededor (para no
        quedar justo en la orilla). Sin terreno cargado, o si no hay ninguno a `max_km`, devuelve el mismo punto."""
        if not self.disponible or tipo not in ("terrestre", "base") or self.ubicacion_valida(tipo, lat, lon):
            return lat, lon
        km_lat = 1 / 111.32
        km_lon = 1 / (111.32 * max(0.05, math.cos(math.radians(lat))))

        def holgado(a: float, b: float) -> bool:
            if not self.ubicacion_valida(tipo, a, b):
                return False
            return all(self.ubicacion_valida(tipo, a + margen_km * km_lat * math.sin(i * math.pi / 2),
                                             b + margen_km * km_lon * math.cos(i * math.pi / 2)) for i in range(4))

        paso = 0.25
        for k in range(1, int(max_km / paso) + 1):
            r = k * paso
            for i in range(36):
                ang = i * math.pi / 18
                a, b = lat + r * km_lat * math.sin(ang), lon + r * km_lon * math.cos(ang)
                if holgado(a, b):
                    return round(a, 5), round(b, 5)
        return lat, lon


def _cargar_grilla(carpeta: Path) -> Grilla | None:
    meta_path, datos_path = carpeta / "meta.json", carpeta / "clases.bin.z"
    if not (meta_path.exists() and datos_path.exists()):
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.setdefault("id", carpeta.name)
    elevacion = None
    elev_path = carpeta / "elevacion.bin.z"
    if elev_path.exists() and "elev_paso" in meta:
        elevacion = memoryview(zlib.decompress(elev_path.read_bytes())).cast("h")  # int16 little endian (Windows/Linux x86)
    vias_path = carpeta / "vias.bin.z"
    ancho, alto = int(meta["ancho"]), int(meta["alto"])
    # clases y carreteras en bloques (Teselada): solo se descomprime lo que se consulta
    vias = Teselada(zlib.decompress(vias_path.read_bytes()), ancho, alto) if vias_path.exists() else None
    return Grilla(meta, Teselada(zlib.decompress(datos_path.read_bytes()), ancho, alto), elevacion, vias)


@lru_cache(maxsize=1)
def cargar() -> Terreno:
    grillas = []
    if DATA_DIR.is_dir():
        for carpeta in sorted(p for p in DATA_DIR.iterdir() if p.is_dir()):
            g = _cargar_grilla(carpeta)
            if g is not None:
                grillas.append(g)
    return Terreno(grillas=grillas)


def get_terreno() -> Terreno:
    return cargar()
