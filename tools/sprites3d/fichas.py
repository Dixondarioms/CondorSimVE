"""Imagenes de la ficha de las unidades desde sus modelos 3D: la misma pose, luz y fondo para todas.

    cd tools/sprites3d && npm install                       # una vez (three.js)
    python tools/sprites3d/fichas.py                        # todos los modelos del catalogo con modelo 3D
    python tools/sprites3d/fichas.py mig29 c130             # solo esas (ids de modelos.json)
    python tools/sprites3d/fichas.py --componer             # rehace las JPG desde los PNG ya dibujados (sin navegador)
    python tools/sprites3d/fichas.py --modelos D:\\Modelos3D_Condor

Para cada modelo de modelos.json que es un modelo del catalogo (aeronave, buque, vehiculo o misil), abre
render.html?modo=ficha en Chrome o Edge sin ventana (WebGL por software): la unidad queda en 3/4 desde adelante a
la izquierda y un poco arriba, con la orientacion de modelos.json (nariz, arriba, rotz, roty, pintar, color, dobles,
sin, recorte). El PNG (fondo transparente) queda en
tools/sprites3d/salida/fichas/ y se compone, como las fotos de referencia, sobre el fondo comun de las fotos del
simulador (tools/fotos/fotos_referencia.py: colocar) en frontend/static/fotos/3d_<id>.jpg.

Luego anota cada imagen, con el credito del modelo 3D, en frontend/static/fotos/imagenes3d.json (el servidor la
prefiere a la foto de Wikimedia: catalogo.aplicar_imagenes_3d), quita la foto de Wikimedia que reemplaza (archivo,
original y entrada de referencias.json), rehace las tablas de CREDITOS.md y deja la hoja de contactos
tools/sprites3d/salida/fichas_contactos.jpg para revisarlas todas de un vistazo.

Los originales .glb/.stl/.obj no se versionan: por defecto se buscan en Documents\\Modelos3D_Condor\\<id> (o
<id>_cc, la copia con licencia libre, si existe).
"""

import argparse
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
FOTOS = RAIZ / "frontend" / "static" / "fotos"
MANIFIESTO = FOTOS / "imagenes3d.json"
CREDITOS = FOTOS / "CREDITOS.md"
MODELOS_JSON = AQUI / "modelos.json"
PNG = AQUI / "salida" / "fichas"
CONTACTOS = AQUI / "salida" / "fichas_contactos.jpg"
MODELOS_3D = Path.home() / "Documents" / "Modelos3D_Condor"
INICIO_TABLA, FIN_TABLA = "<!-- modelos3d:inicio -->", "<!-- modelos3d:fin -->"
URL_LICENCIA = {"CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
                "CC0": "https://creativecommons.org/publicdomain/zero/1.0/"}
PLATAFORMAS = {"sketchfab.com": "Sketchfab", "thingiverse.com": "Thingiverse"}

# Modelos 3D cuyo id no es un modelo del catalogo: la imagen va a los modelos del catalogo que son ese mismo avion
# (los parecidos de la familia, p. ej. su35 o fa18ef, conservan su foto).
MISMO_AVION = {
    "k8": ["ataque_ligero"],        # Hongdu K-8W Karakorum
    "fa18": ["fa18a", "fa18cd"],    # el modelo es un Hornet (no el Super Hornet)
    "f35": ["f35a"],
    "mi24": ["mi24v"],
    "ah64": ["ah64a"],
    "e2": ["e2c"],
    "b737": ["b737ng"],
    "c130": ["c130h"],
    "uh60": ["uh60l"],
    "f15": ["f15a", "f15c"],
    "ch47": ["ch47f"],
    "e3": ["e3g"],
    "b52": ["b52h"],
    "mohajer6": ["uav_armado"],     # Qods Mohajer-6
    "il76": ["il76md"],
    "mi28": ["mi28ne"],
    "sa227": ["sa227_elint"],
    "harop": ["merodeadora"],       # IAI Harop
    "il20": ["ge_aereo"],           # el Il-20, casi igual al Il-22 del catalogo
}
# Modelos 3D que no sirven para la ficha (la unidad sigue con su foto)
SIN_IMAGEN = {
    "mi17": "el modelo no trae las palas del rotor principal",
    "bmp3": "modelo de impresion 3D, sin pintura ni detalle: la foto se ve mejor",
    "ural4320": "modelo de impresion 3D, sin pintura ni detalle: la foto se ve mejor",
    "nimitz": "modelo de impresion 3D, sin pintura ni detalle: la foto se ve mejor",
}
# Correcciones de orientacion para la ficha sobre los parametros de modelos.json (en la vista de 3/4 se nota lo que
# desde arriba no: un avion al reves o volando de cola)
CORRECCIONES: dict[str, dict[str, str]] = {
    "dhc6": {"dobles": "1", "normales": "1"},  # caras y normales invertidas: se veia hueco y oscuro
    "bell212": {"azimut": "65"},  # a 50 grados una pala apunta a la camara y el rotor parece un muñon
    # antenas, cables o vientos muy largos agrandan el cuadro y el vehiculo queda chico
    "scorpion90": {"sin": "Object_3,Object_2"},
    "p18": {"sin": "Object_10"},
    "patriot": {"sin": "Object_13"},
    "hmmwv": {"sin": "Object_22"},
}

sys.path.insert(0, str(AQUI))
from servidor import crear_manejador  # noqa: E402


def _herramienta_fotos():
    """tools/fotos/fotos_referencia.py (fondo comun, colocar, manifiesto y creditos de las fotos de Wikimedia)."""
    spec = importlib.util.spec_from_file_location("fotos_referencia", RAIZ / "tools" / "fotos" / "fotos_referencia.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _catalogo():
    sys.path.insert(0, str(RAIZ / "backend"))
    from app.engine import catalogo
    return catalogo


def leer_modelos() -> dict:
    return json.loads(MODELOS_JSON.read_text(encoding="utf-8"))


def destinos(modelos: dict, catalogo=None) -> dict[str, list[str]]:
    """{id del modelo 3D: [ids del catalogo que muestran su imagen]}: el modelo del catalogo con ese mismo id
    (aeronave, buque, vehiculo o misil) y los de MISMO_AVION; no los de SIN_IMAGEN."""
    catalogo = catalogo or _catalogo()
    del_catalogo = set(catalogo.MODELOS)
    salida = {}
    for id_ in modelos:
        if id_ in SIN_IMAGEN:
            continue
        ids = [id_] if id_ in del_catalogo else [i for i in MISMO_AVION.get(id_, []) if i in del_catalogo]
        if ids:
            salida[id_] = ids
    return salida


def partes_del_modelo(id_: str, carpeta: Path) -> list[Path]:
    """Los archivos del modelo (glb, stl u obj, en el orden de su prefijo 0_, 1_...): la copia con licencia libre
    <id>_cc si existe, si no <id>."""
    for nombre in (f"{id_}_cc", id_):
        d = carpeta / nombre
        if d.is_dir():
            return sorted(p for p in d.iterdir() if p.suffix.lower() in (".glb", ".stl", ".obj"))
    return []


def parametros(id_: str, m: dict) -> str:
    """Los parametros de orientacion de modelos.json para render.html (con las CORRECCIONES), listos para la URL
    (el "+" de nariz=+x va como %2B)."""
    pares = [(k, unquote(v)) for k, v in (p.partition("=")[::2] for p in m["parametros"].split("&") if p)]
    pares = [(k, v) for k, v in pares if k not in ("pasos", "px", "marco", "largo")]  # son del sprite
    cambios = CORRECCIONES.get(id_, {})
    pares = [(k, cambios.get(k, v)) for k, v in pares] + [(k, v) for k, v in cambios.items() if k not in dict(pares)]
    return "&".join(f"{quote(k)}={quote(v)}" for k, v in pares)


def _navegador() -> str:
    candidatos = [os.environ.get("NAVEGADOR_3D", ""), shutil.which("chrome") or "", shutil.which("msedge") or "",
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    for c in candidatos:
        if c and Path(c).is_file():
            return c
    raise SystemExit("No encuentro Chrome ni Edge: indique la ruta con la variable NAVEGADOR_3D")


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def renderizar(ids: list[str], modelos: dict, carpeta: Path, espera: float = 240) -> list[str]:
    """Dibuja con el navegador sin ventana el PNG de la ficha de cada id. Devuelve los ids que fallaron."""
    partes = {i: partes_del_modelo(i, carpeta) for i in ids}
    faltan = [i for i, p in partes.items() if not p]
    for i in faltan:
        print(f"  {i}: no encuentro el modelo en {carpeta}\\{i}")
    PNG.mkdir(parents=True, exist_ok=True)
    puerto = _puerto_libre()
    class Silencioso(crear_manejador(partes, PNG)):
        def log_message(self, *a):
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Silencioso)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    navegador = _navegador()
    fallos = list(faltan)
    try:
        for i in ids:
            if i in faltan:
                continue
            destino = PNG / f"ficha_{i}.png"
            destino.unlink(missing_ok=True)
            url = f"http://127.0.0.1:{puerto}/render.html?modelo={quote(i)}&modo=ficha&{parametros(i, modelos[i])}"
            with tempfile.TemporaryDirectory() as perfil:
                proceso = subprocess.Popen([navegador, "--headless=new", f"--user-data-dir={perfil}", "--no-first-run",
                                            "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
                                            "--ignore-gpu-blocklist", "--window-size=800,600", url],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                inicio = time.time()
                while not destino.is_file() and time.time() - inicio < espera and proceso.poll() is None:
                    time.sleep(0.5)
                time.sleep(0.3)  # que termine de escribirse
                proceso.kill()
                proceso.wait()
                time.sleep(0.5)  # que suelte el perfil temporal
            if destino.is_file():
                print(f"  {i}: dibujado ({time.time() - inicio:.0f} s)")
            else:
                print(f"  {i}: ERROR, el navegador no devolvio la imagen")
                fallos.append(i)
    finally:
        servidor.shutdown()
    return fallos


def componer(id_: str, fotos) -> Path | None:
    """La JPG de la ficha (frontend/static/fotos/3d_<id>.jpg) desde el PNG dibujado."""
    png = PNG / f"ficha_{id_}.png"
    if not png.is_file():
        return None
    final = fotos.colocar(Image.open(png).convert("RGBA"))
    ruta = FOTOS / f"3d_{id_}.jpg"
    final.save(ruta, "JPEG", quality=84, optimize=True, progressive=True)
    return ruta


def credito(m: dict) -> dict:
    pagina = m["origen"].split()[0]
    plataforma = next((v for k, v in PLATAFORMAS.items() if k in pagina), pagina.split("/")[2])
    return {"obra": m["modelo"], "autor": m["autor"], "licencia": m["licencia"],
            "url_licencia": URL_LICENCIA[m["licencia"]], "pagina": pagina, "plataforma": plataforma}


def escribir_manifiesto(modelos: dict, dest: dict[str, list[str]]) -> dict:
    """imagenes3d.json: {"modelos": {id del catalogo: {"foto", "modelo3d", obra, autor, licencia, ...}}} con las
    imagenes que existen."""
    entradas = {}
    for id3d, ids in dest.items():
        if not (FOTOS / f"3d_{id3d}.jpg").is_file():
            continue
        for i in ids:
            entradas[i] = {"foto": f"/static/fotos/3d_{id3d}.jpg", "modelo3d": id3d, **credito(modelos[id3d])}
    datos = {"_comentario": "Generado por tools/sprites3d/fichas.py: imagenes de la ficha dibujadas desde los "
                            "modelos 3D (tools/sprites3d/modelos.json). Reemplazan a la foto de referencia.",
             "modelos": dict(sorted(entradas.items()))}
    MANIFIESTO.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return datos["modelos"]


def quitar_fotos_reemplazadas(entradas: dict, fotos) -> list[str]:
    """Quita las fotos de Wikimedia de los modelos que ahora usan la imagen del modelo 3D (archivo, original y
    entrada de referencias.json) y rehace su tabla de creditos."""
    m = fotos.leer_manifiesto()
    quitadas, archivos = [], set()
    for id_ in entradas:
        e = m["modelos"].pop(id_, None)
        if e:
            archivos.add(Path(e["foto"]).name)
            quitadas.append(id_)
    # el archivo se borra solo si nadie mas lo usa (p. ej. la foto de una clase que salio de ese modelo)
    en_uso = {Path(e["foto"]).name for seccion in m.values() if isinstance(seccion, dict)
              for e in seccion.values() if isinstance(e, dict) and "foto" in e}
    for nombre in archivos - en_uso:
        (fotos.FOTOS / nombre).unlink(missing_ok=True)
        (fotos.ORIGINALES / nombre).unlink(missing_ok=True)
    if quitadas:
        fotos.escribir_manifiesto(m)
        fotos.escribir_creditos(m)
    return quitadas


def _md(texto: str) -> str:
    return texto.replace("|", "\\|")


def escribir_creditos(entradas: dict) -> None:
    """Tabla de las imagenes de los modelos 3D en CREDITOS.md (entre sus marcas; el resto no se toca)."""
    por_imagen = {}
    for id_, e in entradas.items():
        por_imagen.setdefault(e["foto"], (e, []))[1].append(id_)
    filas = ["| Archivo | Unidades | Modelo 3D | Autor | Licencia | Origen |", "|---|---|---|---|---|---|"]
    for foto, (e, ids) in sorted(por_imagen.items()):
        filas.append(f"| `{Path(foto).name}` | {', '.join(f'`{i}`' for i in sorted(ids))} | {_md(e['obra'])} | "
                     f"{_md(e['autor'])} ({e['plataforma']}) | [{e['licencia']}]({e['url_licencia']}) | {e['pagina']} |")
    bloque = "\n".join([INICIO_TABLA, "## Imágenes de los modelos 3D", "",
                        "Dibujadas por `tools/sprites3d/fichas.py` desde los modelos 3D con licencia libre "
                        "(`tools/sprites3d/modelos.json`), todas en la misma pose y sobre el mismo fondo. Son obras "
                        "derivadas de esos modelos y se distribuyen con la misma licencia y el crédito de su autor.",
                        "", *filas, FIN_TABLA])
    texto = CREDITOS.read_text(encoding="utf-8")
    if INICIO_TABLA in texto:
        antes, resto = texto.split(INICIO_TABLA, 1)
        texto = antes + bloque + resto.split(FIN_TABLA, 1)[1]
    else:
        texto = texto.rstrip("\n") + "\n\n" + bloque + "\n"
    CREDITOS.write_text(texto, encoding="utf-8")


def hoja_de_contactos(ids: list[str], ruta: Path = CONTACTOS, columnas: int = 8) -> Path:
    """Mosaico con todas las imagenes y su id, para revisarlas de un vistazo (al reves, cortadas, negras...)."""
    w, h, rotulo = 320, 180, 18
    filas = (len(ids) + columnas - 1) // columnas
    hoja = Image.new("RGB", (columnas * w, filas * (h + rotulo)), (24, 26, 30))
    d = ImageDraw.Draw(hoja)
    fuente = ImageFont.load_default()
    for n, i in enumerate(ids):
        x, y = (n % columnas) * w, (n // columnas) * (h + rotulo)
        ruta_img = FOTOS / f"3d_{i}.jpg"
        if ruta_img.is_file():
            hoja.paste(Image.open(ruta_img).convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
        d.text((x + 4, y + h + 3), i, fill=(230, 230, 230), font=fuente)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    hoja.save(ruta, "JPEG", quality=85)
    return ruta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*", help="ids de modelos.json (por defecto, todos los modelos del catalogo)")
    ap.add_argument("--modelos", default=str(MODELOS_3D), help="carpeta con los originales (una subcarpeta por id)")
    ap.add_argument("--componer", action="store_true", help="no dibujar: rehacer las JPG desde los PNG ya hechos")
    args = ap.parse_args()
    sys.stdout.reconfigure(errors="replace")
    modelos = leer_modelos()
    dest = destinos(modelos)
    pedidos = args.ids or list(dest)
    for i in pedidos:
        if i not in dest:
            raise SystemExit(f"{i}: no es un modelo del catalogo con modelo 3D en modelos.json"
                             + (f" ({SIN_IMAGEN[i]})" if i in SIN_IMAGEN else ""))
    fallos = [] if args.componer else renderizar(pedidos, modelos, Path(args.modelos))
    fotos = _herramienta_fotos()
    for i in pedidos:
        if i not in fallos and not componer(i, fotos):
            fallos.append(i)
    entradas = escribir_manifiesto(modelos, dest)
    quitadas = quitar_fotos_reemplazadas(entradas, fotos)
    escribir_creditos(entradas)
    hoja = hoja_de_contactos([i for i in dest if (FOTOS / f"3d_{i}.jpg").is_file()])
    print(f"\n{len(entradas)} modelos del catalogo con imagen 3D ({len(set(e['foto'] for e in entradas.values()))} "
          f"imagenes); fotos de Wikimedia quitadas: {', '.join(quitadas) or 'ninguna'}")
    print(f"Hoja de contactos: {hoja}")
    if fallos:
        print("Sin imagen: " + ", ".join(sorted(set(fallos))))
    print("Reinicie el servidor para ver las imagenes.")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
