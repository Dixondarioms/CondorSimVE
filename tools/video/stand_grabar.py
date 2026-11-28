"""Video del stand (tools/video/video_stand.py), paso 2: graba cada escena del Cóndor funcionando.

Maneja Chrome por CDP (tools/manual/navegador.py, con la placa de video) a 1920x1536 sobre el servidor del video
(base de stand_preparar.py, por omision http://127.0.0.1:8131) y guarda los cuadros de cada escena en
dist/video/stand/escenas/<nombre>/ (JPEG + meta.json con el instante de cada cuadro).

Tras entrar, la pagina corre con el TIEMPO VIRTUAL de Chrome: cada cuadro avanza 1/30 s exacto, asi que los vuelos
del mapa y los desplazamientos salen fluidos aunque dibujar 1920x1536 sea lento. El servidor sigue en tiempo real:
como la captura va mas lenta que el reloj, las posiciones llegan mas seguido (en tiempo del video) que lo que dura
el deslizamiento de cada simbolo, y las unidades se mueven sin cortes (y algo mas rapido que en el aula).

    set SIMULADOR_DB=...\\dist\\video\\stand\\stand.db & set SIMULADOR_RESPALDO_HORAS=0
    backend\\venv\\Scripts\\python -m app.servidor --port 8131
    backend\\venv\\Scripts\\python tools/video/stand_grabar.py                 # todas
    backend\\venv\\Scripts\\python tools/video/stand_grabar.py teatro naval    # algunas
"""

import base64
import json
import os
import shutil
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tools" / "manual"))
from navegador import Navegador  # noqa: E402

BASE = os.environ.get("CONDOR_URL", "http://127.0.0.1:8131")
CARPETA = RAIZ / "dist" / "video" / "stand"
ESCENAS = CARPETA / "escenas"
ANCHO, ALTO, FPS = 1920, 1536, 30
LISTO = "!document.getElementById('app').hidden && document.querySelectorAll('#oob .oob-item').length > 0 && window.__mapa"
CUENTA = json.loads((CARPETA / "cuentas.json").read_text(encoding="utf-8"))
ESC = CUENTA["escenario"]
CENTRO = (9.3, -23.9)  # centro de la isla del teatro ficticio


class Grabador(Navegador):
    def __init__(self):
        self.virtual = False
        self.ultimo = None
        self.nuevos = 0
        self.grabando = None  # lista de cuadros de la escena en curso
        super().__init__(ANCHO, ALTO, gpu=True)

    def cerrar(self):
        try:
            super().cerrar()
        except PermissionError:  # Windows: un proceso hijo de Chrome aun tiene abierto un archivo del perfil temporal
            pass

    # ------------------------------------------------------------ tiempo virtual
    def _evento(self, m: dict) -> None:
        if self.virtual and m.get("method") == "Page.screencastFrame":
            p = m["params"]
            self.ultimo = base64.b64decode(p["data"])
            self.nuevos += 1
            self._id += 1
            self.ws.send(json.dumps({"id": self._id, "method": "Page.screencastFrameAck", "params": {"sessionId": p["sessionId"]}}))
        else:
            super()._evento(m)

    def congelar(self):
        """Desde aqui la pagina solo avanza cuando se le da tiempo (correr)."""
        self.enviar("Emulation.setVirtualTimePolicy", {"policy": "pause"})
        self.virtual = True
        self.enviar("Page.startScreencast", {"format": "jpeg", "quality": 88, "everyNthFrame": 1})

    def paso(self, ms: float) -> bytes:
        """Avanza `ms` de tiempo virtual y devuelve el ultimo cuadro de la pantalla."""
        self.nuevos = 0
        self._id += 1
        mio = self._id
        self.ws.send(json.dumps({"id": mio, "method": "Emulation.setVirtualTimePolicy",
                                 "params": {"policy": "advance", "budget": ms, "maxVirtualTimeTaskStarvationCount": 100000}}))
        ok = expiro = False
        limite = time.time() + 5
        extra = None
        while time.time() < limite:
            espera = max(0.01, (extra if extra else limite) - time.time())
            try:
                m = json.loads(self.ws.recv(timeout=espera))
            except TimeoutError:
                if extra:
                    break
                continue
            if m.get("id") == mio:
                ok = True
            elif m.get("method") == "Emulation.virtualTimeBudgetExpired":
                expiro = True
            else:
                self._evento(m)
            if ok and expiro:
                if self.nuevos:
                    break
                extra = extra or time.time() + 0.25  # un momento por si llega el cuadro; si nada cambio, sigue el anterior
        if self.ultimo is None:
            self.ultimo = base64.b64decode(self.enviar("Page.captureScreenshot", {"format": "jpeg", "quality": 88})["data"])
        return self.ultimo

    def pausa(self, segundos: float) -> None:
        """En tiempo virtual, deja correr ese tiempo (y lo graba si hay una escena en curso)."""
        if not self.virtual:
            return super().pausa(segundos)
        if self.grabando is None:  # preparando: pasos largos, sin guardar
            for _ in range(max(1, round(segundos / 0.2))):
                self.paso(200)
            return
        for _ in range(round(segundos * FPS)):
            self.grabando.append(self.paso(1000 / FPS))

    # ------------------------------------------------------------ utilidades
    def entrar(self):
        super().ir(f"{BASE}/", "document.readyState === 'complete'", 1)
        cuerpo = json.dumps({"username": CUENTA["usuario"], "password": CUENTA["clave"]})
        estado = self.js(f"fetch('/api/auth/login', {{method:'POST', headers:{{'Content-Type':'application/json'}}, "
                         f"body:{json.dumps(cuerpo)}}}).then(r => r.status)")
        if estado != 200:
            raise RuntimeError(f"no se pudo entrar ({estado})")
        self.js("localStorage.clear()")
        self.enviar("Page.navigate", {"url": f"{BASE}/?escenario={ESC}"})
        self.esperar(LISTO, 150)
        super().pausa(4)
        # pantalla limpia: sin el panel de graficos tacticos
        self.js("(() => { const b = document.getElementById('btn-plegar-graficos'); "
                "if (b && b.getAttribute('aria-expanded') === 'true') b.click(); })()")
        # solo en este navegador: sin el desenfoque detras de los paneles (obliga a redibujar el mapa en cada cuadro),
        # sin los rombos de informes (se amontonan sobre el frente), sin los anillos de alcance de
        # todas las unidades ni las bases aereas de America (el teatro es ficticio)
        self.js("(() => { const st = document.createElement('style'); st.textContent = '.informe-marca{display:none!important} *{backdrop-filter:none!important}';"
                " document.head.appendChild(st);"
                " for (const c of ['alcances', 'bases_ven']) { const i = document.querySelector(`input[data-capa=${c}]`);"
                " if (i && i.checked) i.click(); } })()")
        super().pausa(1)
        self.congelar()
        self.pausa(1)

    def precargar(self, *vistas):
        """Recorre las vistas (lat, lon, zoom) sin grabar, para que las imagenes del mapa ya esten cargadas al grabar."""
        for lat, lon, zoom in vistas:
            self.ver(lat, lon, zoom, 1.5)
            super(Grabador, self).pausa(2.5)  # tiempo real para que lleguen las teselas
            self.pausa(1)

    def reloj(self, en_marcha: bool, velocidad: int | None = None):
        if velocidad:
            self.js(f"document.querySelector('[data-vel=\"{velocidad}\"]').click()")
            self.pausa(0.4)
        marcha = self.js("document.getElementById('btn-marcha-texto').textContent.includes('DETENER')")
        if marcha != en_marcha:
            self.clic("#btn-marcha")
            self.pausa(0.6)

    def pestana(self, nombre):
        self.js(f"document.querySelector('[data-pestana={nombre}]').click()")
        self.pausa(0.6)

    def deseleccionar(self):
        self.js("(() => { const b = document.getElementById('btn-cerrar-unidad'); b && b.offsetParent && b.click(); })()")
        self.pausa(0.4)

    def seleccionar(self, texto):
        self.pestana("fuerzas")
        i = self.js(f"(() => {{ const it = [...document.querySelectorAll('#oob .oob-item')]"
                    f".find(b => b.textContent.includes({json.dumps(texto)})); return it ? it.dataset.id : null }})()")
        if i is None:
            raise RuntimeError(f"no esta la unidad {texto}")
        self.clic(f'#oob .oob-item[data-id="{i}"]')
        self.pausa(2.5)

    def ver(self, lat, lon, zoom, espera=2.5):
        self.js(f"void __mapa.setView([{lat}, {lon}], {zoom}, {{animate: false}})")
        self.pausa(espera)

    def volar(self, lat, lon, zoom, segundos):
        self.js(f"void __mapa.flyTo([{lat}, {lon}], {zoom}, {{duration: {segundos}}})")
        self.pausa(segundos + 0.4)

    def vista(self, valor):
        self.js(f"(() => {{ const s = document.getElementById('cfg-vista'); s.value = {json.dumps(valor)}; "
                "s.dispatchEvent(new Event('change')); })()")
        self.pausa(1.2)

    def aeronaves_en_vuelo(self):
        self.js(f"fetch('/api/escenarios/{ESC}').then(r => r.json()).then(d => {{ window.__vuelo = d.unidades"
                ".filter(u => u.tipo === 'aerea' && !u.en_tierra && u.estado === 'activa').map(u => [u.lat, u.lon]); })"
                ".catch(() => { window.__vuelo = []; }); void 0")
        for _ in range(50):
            self.pausa(0.2)
            v = self.js("window.__vuelo || null")
            if v is not None:
                self.js("window.__vuelo = null")
                return v
        return []

    def catalogo(self, clase):
        self.pestana("consola")
        self.js(f"(() => {{ const s = document.getElementById('u-clase'); s.value = {json.dumps(clase)}; "
                "s.dispatchEvent(new Event('change')); })()")
        self.pausa(0.4)
        self.clic("#btn-elegir-modelo")
        self.esperar("document.getElementById('dlg-aeronaves').open && document.querySelectorAll('#aer-tarjetas img').length > 2", 20)
        self.pausa(3)  # que carguen las fotos

    def filtrar_catalogo(self, clase):
        self.js(f"(() => {{ const s = document.getElementById('aer-filtro-clase'); s.value = {json.dumps(clase)}; "
                "s.dispatchEvent(new Event('change')); document.getElementById('aer-tarjetas').scrollTop = 0; })()")

    def desplazar_catalogo(self, px, segundos):
        """Desplaza las tarjetas del catalogo suavemente (lo anima la pagina: con el tiempo virtual sale fluido)."""
        self.js(f"""(() => {{ const el = document.getElementById('aer-tarjetas'); const y0 = el.scrollTop, t0 = performance.now();
          const paso = (t) => {{ const k = Math.min(1, (t - t0) / {segundos * 1000}); const e = k < .5 ? 2*k*k : 1 - Math.pow(-2*k + 2, 2) / 2;
            el.scrollTop = y0 + {px} * e; if (k < 1) requestAnimationFrame(paso); }}; requestAnimationFrame(paso); }})()""")
        self.pausa(segundos + 0.2)

    def cerrar_catalogo(self):
        self.js("document.getElementById('dlg-aeronaves').open && document.getElementById('aer-cancelar').click()")
        self.pausa(0.5)
        self.pestana("fuerzas")

    # ------------------------------------------------------------ grabacion
    def escena(self, nombre, accion):
        """Graba lo que hace `accion` y guarda los cuadros de la escena."""
        destino = ESCENAS / nombre
        shutil.rmtree(destino, ignore_errors=True)
        destino.mkdir(parents=True)
        t0 = time.time()
        if self.virtual:
            self.grabando = []
            accion()
            cuadros = [(k / FPS, jpg) for k, jpg in enumerate(self.grabando)]
            duracion = len(cuadros) / FPS
            self.grabando = None
        else:  # antes de entrar (pantalla de acceso): grabacion en tiempo real
            self.grabar(calidad=88)
            accion()
            duracion = self.detener_grabacion()
            cuadros = self.cuadros
            self.cuadros = []
        tiempos = []
        for i, (t, jpg) in enumerate(cuadros):
            (destino / f"{i:05d}.jpg").write_bytes(jpg)
            tiempos.append(round(t, 4))
        (destino / "meta.json").write_text(json.dumps({"duracion": duracion, "tiempos": tiempos}), encoding="utf-8")
        real = time.time() - t0
        print(f"  {nombre}: {duracion:.1f} s de video en {real:.0f} s ({len(tiempos)} cuadros)", flush=True)


# ---------------------------------------------------------------- escenas (en orden)
def acceso(g: Grabador):
    g.enviar("Network.clearBrowserCookies")
    Navegador.ir(g, f"{BASE}/", "!document.getElementById('login').hidden", 2.5)
    g.escena("acceso", lambda: g.pausa(6))


def teatro(g: Grabador):
    g.reloj(False)
    g.deseleccionar()
    g.vista("completa")
    g.precargar((10.5, -26.2, 10), (9.9, -25.2, 9), (CENTRO[0], CENTRO[1] - 0.2, 8))
    g.ver(10.5, -26.2, 10, 3)
    g.escena("teatro", lambda: (g.pausa(0.6), g.volar(CENTRO[0], CENTRO[1] - 0.2, 8, 4.5), g.pausa(1.2)))


def tiempo_real(g: Grabador):
    g.precargar((9.6, -24.2, 9), (9.45, -24.0, 9))
    g.ver(CENTRO[0], CENTRO[1] - 0.2, 8, 2)

    def accion():
        g.pausa(0.8)
        g.reloj(True, 10)
        g.volar(9.45, -24.0, 9, 3.5)
        g.pausa(6)
    g.escena("tiempo_real", accion)


def combate_aereo(g: Grabador):
    g.pausa(3)
    av = g.aeronaves_en_vuelo()
    if av:
        lat = sum(a[0] for a in av) / len(av)
        lon = sum(a[1] for a in av) / len(av)
    else:
        lat, lon = 9.5, -23.8
    g.ver(lat, lon, 9, 1.5)
    g.escena("combate_aereo", lambda: g.pausa(7))


def naval(g: Grabador):
    g.precargar((11.35, -23.6, 8.5), (11.3, -23.0, 9))
    g.ver(11.4, -24.3, 8, 2.5)
    g.escena("naval", lambda: (g.volar(11.3, -23.0, 9, 3.5), g.pausa(3.5)))


def ficha(nombre, unidad, arma=False):
    def escena(g: Grabador):
        g.reloj(False)
        g.seleccionar(unidad)
        g.pausa(2)

        def accion():
            g.pausa(5)
            if arma:
                g.js("(() => { const b = document.querySelector('#detalle-contenido .arma-mini'); b && b.click(); })()")
                g.pausa(4.5)
        g.escena(nombre, accion)
        g.js("document.getElementById('dlg-arma').open && document.getElementById('dlg-arma').close()")
    return escena


def catalogo(nombre, clases, px=900):
    def escena(g: Grabador):
        g.reloj(False)
        g.deseleccionar()
        g.catalogo(clases[0])

        def accion():
            g.pausa(1.2)
            for i, c in enumerate(clases):
                if i:
                    g.filtrar_catalogo(c)
                    g.pausa(1.8)
                g.desplazar_catalogo(px, 3.2)
                g.pausa(0.6)
        g.escena(nombre, accion)
        g.cerrar_catalogo()
    return escena


def catalogo_tiras(nombre, clases, alto_max=2600):
    """Catalogo largo: en lugar de grabar el desplazamiento cuadro a cuadro (dibujar decenas de fotos por cuadro es muy
    lento), guarda por cada clase la pantalla y la columna entera de tarjetas; stand_montar.py la desplaza."""
    def escena(g: Grabador):
        g.reloj(False)
        g.deseleccionar()
        g.catalogo(clases[0])
        destino = ESCENAS / nombre
        shutil.rmtree(destino, ignore_errors=True)
        destino.mkdir(parents=True)
        from io import BytesIO
        from PIL import Image
        meta = {"tiras": True, "clases": []}
        for i, c in enumerate(clases):
            g.filtrar_catalogo(c)
            g.js("document.getElementById('dlg-aeronaves').scrollTop = 0")
            g.pausa(3)
            # el que se desplaza es el dialogo; la franja visible de tarjetas va desde su borde de arriba hasta el pie fijo
            r = g.js("(() => { const t = document.getElementById('aer-tarjetas').getBoundingClientRect();"
                     " const p = document.querySelector('#dlg-aeronaves .aer-pie').getBoundingClientRect();"
                     " return [Math.round(t.left), Math.round(t.top), Math.round(t.width), Math.round(Math.min(p.top, innerHeight) - t.top),"
                     " Math.round(t.height)]; })()")
            x, y, w, h, total = r
            pantalla = Image.open(BytesIO(g.paso(1000 / FPS))).convert("RGB")
            pantalla.save(destino / f"pantalla_{i}.jpg", quality=92)
            total = max(h, min(total, alto_max))
            tira = Image.new("RGB", (w, total))
            hecho = 0
            while hecho < total:
                g.js(f"document.getElementById('dlg-aeronaves').scrollTop = {min(hecho, total - h)}")
                g.pausa(1.5)
                real = round(g.js("document.getElementById('dlg-aeronaves').scrollTop"))
                cuadro = Image.open(BytesIO(g.paso(1000 / FPS))).convert("RGB").crop((x, y, x + w, y + h))
                tira.paste(cuadro, (0, real))
                if real + h >= total or real < min(hecho, total - h):  # llego al final (o el dialogo no baja mas)
                    total = real + h
                    break
                hecho = real + h
            tira = tira.crop((0, 0, w, total))
            tira.save(destino / f"tira_{i}.jpg", quality=92)
            meta["clases"].append({"recuadro": [x, y, w, h], "alto": total})
            g.js("document.getElementById('dlg-aeronaves').scrollTop = 0")
        (destino / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        print(f"  {nombre}: {len(clases)} tiras", flush=True)
        g.cerrar_catalogo()
    return escena


def niebla(g: Grabador):
    g.deseleccionar()
    g.vista("completa")
    g.ver(CENTRO[0], CENTRO[1] - 0.2, 8, 2.5)
    g.reloj(True)

    def accion():
        g.pausa(2.5)
        g.vista("azul")
        g.pausa(4.5)
    g.escena("niebla", accion)
    g.vista("completa")


def relieve(g: Grabador):
    g.reloj(False)
    g.precargar((9.75, -24.9, 9.5), (9.6, -24.6, 10))
    g.ver(9.9, -25.2, 9, 2.5)

    def accion():
        g.pausa(1.5)
        g.js("[...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Relieve').click()")
        g.pausa(2)
        g.volar(9.6, -24.6, 10, 3)
        g.pausa(1)
    g.escena("relieve", accion)
    g.js("[...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Satélite').click()")
    g.pausa(1)


def tiem(g: Grabador):
    g.reloj(False)

    def accion():
        g.pausa(0.5)
        g.pestana("pmo")
        g.pausa(2.5)
        g.js("(() => { const b = [...document.querySelectorAll('button')]"
             ".find(b => b.textContent.trim() === 'Abrir' && b.offsetParent); b && b.click(); })()")
        g.pausa(4)
    g.escena("tiem", accion)
    g.js("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    g.pestana("fuerzas")


def videowall(g: Grabador):
    g.deseleccionar()
    g.ver(CENTRO[0], CENTRO[1] - 0.2, 8, 1.5)
    g.reloj(True)

    def accion():
        g.pausa(0.6)
        g.clic("#btn-videowall")
        g.pausa(7)
    g.escena("videowall", accion)
    g.js("document.getElementById('btn-vw-salir').click()")
    g.pausa(1)


ORDEN = [
    ("acceso", acceso),
    ("teatro", teatro),
    ("tiempo_real", tiempo_real),
    ("combate_aereo", combate_aereo),
    ("naval", naval),
    ("ficha_buque", ficha("ficha_buque", "Fragata «Centinela»", arma=True)),
    ("ficha_tanque", ficha("ficha_tanque", "Brigada Blindada azul")),
    ("ficha_antiaerea", ficha("ficha_antiaerea", "Defensa antiaérea de Capital Azul")),
    ("ficha_radar", ficha("ficha_radar", "Radar de vigilancia azul")),
    ("cat_aeronaves", catalogo_tiras("cat_aeronaves", ["caza", "ataque"])),
    ("cat_helicopteros", catalogo_tiras("cat_helicopteros", ["helicoptero"])),
    ("cat_buques", catalogo_tiras("cat_buques", ["fragata", "destructor", "submarino"])),
    ("cat_terrestres", catalogo_tiras("cat_terrestres", ["blindado", "antiaerea", "radar"])),
    ("niebla", niebla),
    ("relieve", relieve),
    ("tiem", tiem),
    ("videowall", videowall),
]


def main():
    pedidas = set(sys.argv[1:])
    g = Grabador()
    try:
        if "acceso" in pedidas or not pedidas:
            acceso(g)
        g.entrar()
        for nombre, escena in ORDEN[1:]:
            if pedidas and nombre not in pedidas:
                continue
            escena(g)
    finally:
        g.cerrar()


if __name__ == "__main__":
    main()
