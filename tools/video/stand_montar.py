"""Video del stand (tools/video/video_stand.py), paso 3: arma el MP4 de 1920x1536 a 30 cuadros/s.

Toma las escenas grabadas por stand_grabar.py (dist/video/stand/escenas/) y les pone, al estilo del video del
simulador IGLA-S: rotulo grande con barra amarilla, sello «MODO DEMOSTRACIÓN», escudo de la DIDA en la esquina,
movimientos de camara hacia lo que se muestra, fundidos entre escenas, portada y cierre con el escudo, y musica de
fondo generada aqui mismo (sin locucion: pensado para una pantalla de stand). Necesita ffmpeg.

    backend\\venv\\Scripts\\python tools/video/stand_montar.py            # -> dist/video/stand/Condor_stand_1920x1536.mp4
    backend\\venv\\Scripts\\python tools/video/stand_montar.py --cuadro 12  # solo guarda el cuadro del segundo 12
"""

import argparse
import bisect
import json
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "dist" / "video" / "stand"
ESCENAS = CARPETA / "escenas"
SALIDA = CARPETA / "Condor_stand_1920x1536.mp4"
IMG = RAIZ / "frontend" / "static" / "img"
FUENTE = Path(r"C:\Windows\Fonts\bahnschrift.ttf")
ANCHO, ALTO, FPS = 1920, 1536, 30
SR = 44100
AMBAR = (240, 180, 0)
NAVY = (12, 20, 36)
FUNDIDO = 0.5  # segundos de fundido entre escenas
FFMPEG = shutil.which("ffmpeg") or str(next(Path.home().glob(
    "AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/*/bin/ffmpeg.exe")))

# recuadros de camara (x, y, ancho) en la pantalla de 1920x1536; el alto sale de la proporcion 5:4
PANEL_RECORTE = (322, 1186, 1646, 1442)  # panel «Unidad seleccionada» (abajo): se muestra ampliado en un recuadro
DIALOGO_ARMA = (430, 330, 1060)  # ficha de un arma (centro)
CATALOGO = (330, 140, 1270)      # tarjetas del catalogo

# escena, titulo, subtitulo, recorte inicial (s), duracion maxima (s), camara [(segundo, recuadro | None)],
# [panel ampliado (desde, hasta) en segundos]
GUION = [
    ("acceso", "Acceso al simulador", "Cada participante entra con su cuenta, desde el navegador y sin internet", 0.3, 5.5,
     [(0.0, None), (5.5, (410, 330, 1100))]),
    ("teatro", "Teatro de operaciones", "Mapa ficticio: País Azul contra País Rojo, con relieve, ríos, ciudades y carreteras", 0.3, 6.5, None),
    ("tiempo_real", "Simulación en tiempo real", "Las unidades se mueven en vivo; el reloj corre a 1×, 10× o 60×", 0.3, 10.0, None),
    ("combate_aereo", "Combate aéreo", "Intercepciones, misiles y pérdidas resueltas al instante", 0.3, 6.5, None),
    ("naval", "Operaciones navales", "Fragatas, destructores, corbetas y submarinos con sus misiles", 0.3, 7.0, None),
    ("ficha_buque", "Ficha de cada unidad", "Foto real, características, estado y armamento de cada plataforma", 0.3, 9.5,
     [(0.0, None), (5.0, None), (5.9, DIALOGO_ARMA)], (0.6, 5.0)),
    ("ficha_tanque", "Fuerzas terrestres", "Tanques, artillería e infantería con sus modelos reales", 0.3, 4.8, None, (0.6, 99)),
    ("ficha_antiaerea", "Defensa aérea", "Sistemas de misiles tierra-aire con su alcance y sus anillos de armas", 0.3, 4.8, None, (0.4, 99)),
    ("ficha_radar", "Radares", "Alerta temprana y vigilancia con su alcance de detección", 0.3, 4.8, None, (0.4, 99)),
    ("cat_aeronaves", "Catálogo de aeronaves", "Cazas y aviones de ataque de fuerzas aéreas del mundo, con foto, ficha y armas", 0.5, 11.0,
     [(0.0, None), (1.0, CATALOGO)]),
    ("cat_helicopteros", "Helicópteros", "De ataque, transporte y lucha antisubmarina", 0.5, 5.5, [(0.0, CATALOGO)]),
    ("cat_buques", "Buques y submarinos", "Fragatas, destructores y submarinos con sus sistemas de armas", 0.5, 15.0, [(0.0, CATALOGO)]),
    ("cat_terrestres", "Blindados, antiaérea y radares", "Cada sistema terrestre con su foto y su ficha técnica", 0.5, 15.0, [(0.0, CATALOGO)]),
    ("niebla", "Niebla de guerra", "Cada bando ve solo lo que detectan sus propios sensores", 0.3, 7.0, None),
    ("relieve", "Terreno y relieve", "La elevación y la vegetación influyen en el movimiento y la detección", 0.3, 7.5, None),
    ("tiem", "Trabajo de Estado Mayor", "Planeamiento según el TIEM: apreciaciones, órdenes y supervisión", 0.3, 7.0, None),
    ("videowall", "Centro de operaciones", "Modo videowall para proyectores y pantallas grandes", 0.3, 7.5, None),
]
PORTADA_S, CIERRE_S = 6.0, 7.0


# ---------------------------------------------------------------- dibujo
@lru_cache(maxsize=None)
def fuente(tam: int, variante: str = "Bold Condensed") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FUENTE), tam)
    f.set_variation_by_name(variante)
    return f


@lru_cache(maxsize=None)
def escudo(lado: int) -> Image.Image:
    return Image.open(IMG / "dida_logo_redondo.png").convert("RGBA").resize((lado, lado), Image.LANCZOS)


def rotulo(titulo: str, subtitulo: str) -> Image.Image:
    """Rotulo de la escena (arriba a la izquierda) con el sello de demostracion: imagen RGBA del cuadro entero."""
    capa = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    ft, fs = fuente(74), fuente(36, "SemiLight")
    x, y = 48, 66
    ancho = max(d.textlength(titulo.upper(), font=ft), d.textlength(subtitulo, font=fs)) + 76
    d.rectangle([x, y, x + ancho, y + 156], fill=(*NAVY, 222))
    d.rectangle([x, y, x + 11, y + 156], fill=(*AMBAR, 255))
    d.text((x + 38, y + 14), titulo.upper(), font=ft, fill=(255, 255, 255, 255))
    d.text((x + 40, y + 102), subtitulo, font=fs, fill=(205, 214, 228, 255))
    # sello
    fb = fuente(38)
    texto = "MODO DEMOSTRACIÓN"
    bx = x + ancho + 26
    bw = d.textlength(texto, font=fb) + 44
    d.rectangle([bx, y, bx + bw, y + 62], fill=(*NAVY, 222), outline=(*AMBAR, 255), width=3)
    d.text((bx + 22, y + 9), texto, font=fb, fill=(*AMBAR, 255))
    # escudo
    e = escudo(132)
    capa.alpha_composite(e, (ANCHO - 132 - 40, 52))
    return capa


def fondo_tarjeta(base: Image.Image | None) -> Image.Image:
    """Fondo de portada y cierre: la pantalla del simulador muy oscura y desenfocada, con una grilla tenue."""
    if base is None:
        im = Image.new("RGB", (ANCHO, ALTO), NAVY)
    else:
        im = base.convert("RGB").filter(ImageFilter.GaussianBlur(7))
        im = Image.blend(im, Image.new("RGB", (ANCHO, ALTO), NAVY), 0.8)
    d = ImageDraw.Draw(im)
    for gx in range(0, ANCHO, 96):
        d.line([(gx, 0), (gx, ALTO)], fill=(28, 40, 62))
    for gy in range(0, ALTO, 96):
        d.line([(0, gy), (ANCHO, gy)], fill=(28, 40, 62))
    return im


def centrado(d, y, texto, f, color, espaciado=0):
    if espaciado:
        texto = (" " * espaciado).join(texto)
    d.text((ANCHO / 2, y), texto, font=f, fill=color, anchor="mm")


def portada(fondo: Image.Image) -> Image.Image:
    im = fondo.copy()
    e = escudo(430)
    im.paste(e, ((ANCHO - 430) // 2, 250), e)
    d = ImageDraw.Draw(im)
    centrado(d, 770, "SISTEMA DE ENTRENAMIENTO INTEGRADO", fuente(46, "SemiLight"), (200, 208, 222), 1)
    centrado(d, 945, "SIMULADOR CÓNDOR", fuente(176), (236, 240, 246))
    d.line([(ANCHO / 2 - 460, 1040), (ANCHO / 2 + 460, 1040)], fill=AMBAR, width=5)
    centrado(d, 1100, "OPERACIONES AÉREAS, TERRESTRES Y NAVALES EN TIEMPO REAL", fuente(44, "SemiBold Condensed"), (236, 240, 246))
    centrado(d, 1172, "DIVISIÓN DE INGENIERÍA Y DESARROLLO AEROESPACIAL", fuente(50, "SemiBold"), AMBAR)
    return im


def cierre(fondo: Image.Image) -> Image.Image:
    im = fondo.copy()
    e = escudo(500)
    im.paste(e, ((ANCHO - 500) // 2, 250), e)
    d = ImageDraw.Draw(im)
    centrado(d, 930, "SIMULADOR CÓNDOR", fuente(150), (236, 240, 246))
    d.line([(ANCHO / 2 - 400, 1030), (ANCHO / 2 + 400, 1030)], fill=AMBAR, width=5)
    centrado(d, 1090, "DIVISIÓN DE INGENIERÍA Y DESARROLLO AEROESPACIAL", fuente(50, "SemiBold"), AMBAR)
    centrado(d, 1170, "«El infinito es el límite»", fuente(44, "Light"), (200, 208, 222))
    return im


# ---------------------------------------------------------------- escenas
def suave(k: float) -> float:
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def recuadro(r):
    if r is None:
        return (0.0, 0.0, float(ANCHO), float(ALTO))
    x, y, w = r
    h = w * ALTO / ANCHO
    x = min(max(0, x), ANCHO - w)
    y = min(max(0, y), ALTO - h)
    return (float(x), float(y), float(w), float(h))


def camara(claves, t: float):
    """Recuadro de la camara en el instante t (interpolado con suavidad entre las claves)."""
    if not claves:
        return recuadro(None)
    claves = [(s, recuadro(r)) for s, r in claves]
    if t <= claves[0][0]:
        return claves[0][1]
    for (s0, r0), (s1, r1) in zip(claves, claves[1:]):
        if t <= s1:
            k = suave((t - s0) / max(s1 - s0, 1e-6))
            return tuple(a + (b - a) * k for a, b in zip(r0, r1))
    return claves[-1][1]


class Escena:
    def __init__(self, nombre, titulo, subtitulo, recorte, maximo, claves, ampliar=None):
        self.nombre, self.claves, self.recorte, self.ampliar = nombre, claves, recorte, ampliar
        meta = json.loads((ESCENAS / nombre / "meta.json").read_text(encoding="utf-8"))
        self.tiempos = meta["tiempos"]
        self.duracion = min(maximo, meta["duracion"] - recorte)
        self.capa = rotulo(titulo, subtitulo)
        self._cache = (None, None)

    def cuadro_fuente(self, t: float) -> Image.Image:
        i = max(0, bisect.bisect_right(self.tiempos, t + self.recorte) - 1)
        if self._cache[0] != i:
            self._cache = (i, Image.open(ESCENAS / self.nombre / f"{i:05d}.jpg").convert("RGB"))
        return self._cache[1]

    def recuadro_panel(self, im: Image.Image, fuente_im: Image.Image, t: float) -> None:
        """El panel de la unidad seleccionada, ampliado 1,4 veces con borde amarillo, sobre la parte de abajo."""
        t0, t1 = self.ampliar
        k = suave((t - t0) / 0.5) * (1 - suave((t - t1) / 0.4))
        if k <= 0:
            return
        x0, y0, x1, y1 = PANEL_RECORTE
        ancho = 1800
        alto = round((y1 - y0) * ancho / (x1 - x0))
        panel = fuente_im.crop(PANEL_RECORTE).resize((ancho, alto), Image.LANCZOS)
        marco = Image.new("RGB", (ancho + 12, alto + 12), AMBAR)
        marco.paste(panel, (6, 6))
        x = (ANCHO - marco.width) // 2
        y = ALTO - marco.height - 40 + round(30 * (1 - k))
        if k < 1:
            fondo = im.crop((x, y, x + marco.width, y + marco.height))
            marco = Image.blend(fondo, marco, k)
        im.paste(marco, (x, y))

    def cuadro(self, t: float) -> Image.Image:
        im = self.cuadro_fuente(t)
        if im.size != (ANCHO, ALTO):
            im = im.resize((ANCHO, ALTO), Image.LANCZOS)
        x, y, w, h = camara(self.claves, t)
        if (x, y, w, h) != (0, 0, ANCHO, ALTO):
            im = im.resize((ANCHO, ALTO), Image.BICUBIC, box=(x, y, x + w, y + h))
        else:
            im = im.copy()
        if self.ampliar:
            self.recuadro_panel(im, self.cuadro_fuente(t), t)
        # rotulo: entra deslizandose y aparece en 0.5 s
        k = suave((t - 0.25) / 0.5)
        if k > 0:
            capa = self.capa
            if k < 1:
                a = capa.getchannel("A").point(lambda v: int(v * k))
                capa = capa.copy()
                capa.putalpha(a)
            im = im.convert("RGBA")
            im.alpha_composite(capa, (int(-40 * (1 - k)), 0))
            im = im.convert("RGB")
        return im


class EscenaTiras(Escena):
    """Catalogo grabado como columnas de tarjetas (stand_grabar.catalogo_tiras): aqui se desplazan con suavidad."""
    POR_CLASE = 4.2  # segundos por clase

    def __init__(self, nombre, titulo, subtitulo, recorte, maximo, claves, ampliar=None):
        self.nombre, self.claves, self.recorte, self.ampliar = nombre, claves, 0.0, None
        meta = json.loads((ESCENAS / nombre / "meta.json").read_text(encoding="utf-8"))
        self.clases = meta["clases"]
        self.pantallas = [Image.open(ESCENAS / nombre / f"pantalla_{i}.jpg").convert("RGB") for i in range(len(self.clases))]
        self.tiras = [Image.open(ESCENAS / nombre / f"tira_{i}.jpg").convert("RGB") for i in range(len(self.clases))]
        self.duracion = min(maximo, self.POR_CLASE * len(self.clases))
        self.capa = rotulo(titulo, subtitulo)

    def _clase(self, i: int, t: float) -> Image.Image:
        x, y, w, h = self.clases[i]["recuadro"]
        recorrido = max(0, min(self.clases[i]["alto"] - h, 1100))
        desde = round(recorrido * suave((t - 0.5) / (self.POR_CLASE - 1.0)))
        im = self.pantallas[i].copy()
        im.paste(self.tiras[i].crop((0, desde, w, desde + h)), (x, y))
        return im

    def cuadro_fuente(self, t: float) -> Image.Image:
        i = min(len(self.clases) - 1, int(t // self.POR_CLASE))
        tl = t - i * self.POR_CLASE
        im = self._clase(i, tl)
        if i + 1 < len(self.clases) and tl > self.POR_CLASE - 0.4:  # fundido hacia la clase siguiente
            im = Image.blend(im, self._clase(i + 1, 0.0), suave((tl - (self.POR_CLASE - 0.4)) / 0.4))
        return im


def linea_de_tiempo(fondo):
    """[(duracion, funcion t -> Image)] en orden."""
    tramos = []
    img_p = portada(fondo)
    tramos.append((PORTADA_S, lambda t: Image.blend(Image.new("RGB", (ANCHO, ALTO)), img_p, suave(t / 1.0))))
    for g in GUION:
        if not (ESCENAS / g[0] / "meta.json").exists():
            print(f"  falta la escena {g[0]}: se omite")
            continue
        tiras = json.loads((ESCENAS / g[0] / "meta.json").read_text(encoding="utf-8")).get("tiras")
        e = (EscenaTiras if tiras else Escena)(*g)
        tramos.append((e.duracion, e.cuadro))
    img_c = cierre(fondo)
    tramos.append((CIERRE_S, lambda t: Image.blend(img_c, Image.new("RGB", (ANCHO, ALTO)), suave((t - (CIERRE_S - 1.2)) / 1.2))))
    return tramos


# ---------------------------------------------------------------- musica
def musica(segundos: float) -> np.ndarray:
    """Fondo de exposicion: acordes largos, un pulso grave a 96 pulsos por minuto y un arpegio suave (estereo)."""
    n = int(segundos * SR)
    t = np.arange(n) / SR
    acordes = [[146.83, 174.61, 220.00], [116.54, 174.61, 233.08], [174.61, 220.00, 261.63], [130.81, 196.00, 261.63]]
    bajos = [73.42, 58.27, 87.31, 65.41]
    pulso = 60 / 96
    compas = pulso * 8  # dos compases por acorde
    pad = np.zeros(n)
    arpe = np.zeros(n)
    bombo = np.zeros(n)
    for k in range(int(segundos / compas) + 2):
        t0 = k * compas
        i0, i1 = int(t0 * SR), min(n, int((t0 + compas + 1.5) * SR))
        if i0 >= n:
            break
        tt = t[i0:i1] - t0
        env = np.clip(tt / 1.2, 0, 1) * np.clip((compas + 1.5 - tt) / 1.5, 0, 1)
        acorde = acordes[k % 4]
        s = sum(np.sin(2 * np.pi * (f + d) * tt) + 0.3 * np.sin(4 * np.pi * (f + d) * tt) for f in acorde for d in (-0.7, 0.7))
        s = s + 1.4 * np.sin(2 * np.pi * bajos[k % 4] * tt)
        pad[i0:i1] += s * env
        # arpegio en corcheas
        notas = [acorde[0] * 2, acorde[1] * 2, acorde[2] * 2, acorde[1] * 2]
        for j in range(16):
            a0 = int((t0 + j * pulso / 2) * SR)
            a1 = min(n, a0 + int(0.45 * SR))
            if a0 >= n:
                break
            ta = t[a0:a1] - t[a0]
            arpe[a0:a1] += np.sin(2 * np.pi * notas[j % 4] * ta) * np.exp(-ta * 9)
    for b in np.arange(0, segundos, pulso):
        b0 = int(b * SR)
        b1 = min(n, b0 + int(0.35 * SR))
        tb = t[b0:b1] - t[b0]
        f = 48 + 60 * np.exp(-tb * 30)
        bombo[b0:b1] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tb * 11)
    pad /= np.max(np.abs(pad)) + 1e-9
    arpe /= np.max(np.abs(arpe)) + 1e-9
    bombo /= np.max(np.abs(bombo)) + 1e-9
    izq = 0.55 * pad + 0.22 * arpe + 0.42 * bombo
    der = 0.55 * pad + 0.16 * np.roll(arpe, int(0.18 * SR)) + 0.42 * bombo
    est = np.stack([izq, der], axis=1)
    entrada = np.clip(t / 2.0, 0, 1)[:, None]
    salida = np.clip((segundos - t) / 3.5, 0, 1)[:, None]
    est = est * entrada * salida
    est /= np.max(np.abs(est)) + 1e-9
    return (est * 0.6).astype(np.float32)


def escribir_wav(ruta: Path, datos: np.ndarray) -> None:
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((datos * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- montaje
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cuadro", type=float, help="solo guarda el cuadro de ese segundo (para revisar)")
    a = ap.parse_args()

    teatro = ESCENAS / "teatro"
    base = Image.open(sorted(teatro.glob("*.jpg"))[-1]) if teatro.exists() else None
    tramos = linea_de_tiempo(fondo_tarjeta(base))
    # cada tramo empieza FUNDIDO s antes de que termine el anterior (fundido cruzado)
    inicios, t = [], 0.0
    for dur, _ in tramos:
        inicios.append(t)
        t += dur - FUNDIDO
    total = t + FUNDIDO
    print(f"Duración: {total:.1f} s ({len(tramos)} tramos)")

    def cuadro(tg: float) -> Image.Image:
        activos = [(i, tg - inicios[i]) for i in range(len(tramos)) if 0 <= tg - inicios[i] < tramos[i][0]]
        if len(activos) == 1:
            return tramos[activos[0][0]][1](activos[0][1])
        (i0, t0), (i1, t1) = activos[0], activos[-1]
        return Image.blend(tramos[i0][1](t0), tramos[i1][1](t1), suave(t1 / FUNDIDO))

    if a.cuadro is not None:
        destino = CARPETA / f"cuadro_{a.cuadro:05.1f}.jpg"
        cuadro(a.cuadro).save(destino, quality=90)
        print(destino)
        return

    wav = CARPETA / "musica.wav"
    escribir_wav(wav, musica(total))
    cmd = [FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ANCHO}x{ALTO}", "-r", str(FPS),
           "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(SALIDA)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cuadros = int(total * FPS)
    for k in range(cuadros):
        proc.stdin.write(cuadro(k / FPS).tobytes())
        if k % (FPS * 10) == 0:
            print(f"  {k / FPS:5.0f} s de {total:.0f}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg falló")
    print(f"Listo: {SALIDA}")


if __name__ == "__main__":
    main()
