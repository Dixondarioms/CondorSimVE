import asyncio
import hashlib
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import auth as auth_mod
from app import candado, reloj, respaldo, state
from app import perfil as perfil_mod
from app.db import SessionLocal, init_db
from app.engine import plataformas
from app.routers import (
    auth,
    banco,
    catalogo,
    ciber,
    clima,
    escenarios,
    evaluacion,
    graficos,
    grupos,
    misiones,
    naciones,
    objetivos,
    ordenes,
    planes,
    plantillas,
    pmi,
    pmo,
    terreno,
    tiem,
    unidades,
    usuarios,
    ws,
    zonas,
)
from app.terreno import get_terreno

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
log = logging.getLogger("uvicorn.error")

# Todo se sirve desde el mismo origen (sin CDN): la CSP bloquea cualquier recurso externo.
CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; connect-src 'self' ws: wss:; media-src 'self' blob:; frame-ancestors 'none'; "
    "base-uri 'none'; form-action 'none'"
)
# media-src blob: el video del aguila de acceso se carga entero en memoria (js/aguila.js) para poder repetirlo.
# form-action 'none': ningun formulario se envia sin JavaScript (si se pulsa Ingresar antes de que cargue la pagina,
# el navegador no manda usuario y contrasena en la direccion); los dialogos (method="dialog") no navegan y siguen igual.


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        if auth_mod.crear_admin_si_no_hay_usuarios(db):
            log.warning(
                "Base sin usuarios: se creo el administrador '%s' con la contrasena inicial '%s'. "
                "Se pedira cambiarla al entrar por primera vez.",
                auth_mod.ADMIN_INICIAL, auth_mod.CLAVE_INICIAL,
            )
    if not get_terreno().disponible:
        log.warning("Sin datos de terreno: ejecute tools/preparar_terreno.py (todo sera 'llano').")

    tareas = [asyncio.create_task(reloj.correr()),
              # los planos de los aerodromos (mas de mil archivos) se leen ya, no en el primer mapa de la clase
              asyncio.create_task(asyncio.to_thread(plataformas.precargar))]
    horas = float(os.environ.get("SIMULADOR_RESPALDO_HORAS", "6"))
    if horas > 0:
        await asyncio.to_thread(respaldo.hacer_respaldo_configurado)
        tareas.append(asyncio.create_task(respaldo.respaldar_periodicamente(horas)))
    try:
        yield
    finally:
        for t in tareas:
            t.cancel()
        await asyncio.gather(*tareas, return_exceptions=True)


# La aplicacion se sirve desde el mismo origen que el frontend: no se habilita CORS.
# La documentacion interactiva de la API (/docs, /openapi.json) describe todas las rutas: sin sesion no se publica.
# Para desarrollar: SIMULADOR_DOCS=1.
_DOCS = os.environ.get("SIMULADOR_DOCS") == "1"
app = FastAPI(title="Simulador de Conduccion Militar (estilo Fenix)", lifespan=lifespan,
              docs_url="/docs" if _DOCS else None, redoc_url=None, openapi_url="/openapi.json" if _DOCS else None)


# Metodos que solo leen: una ventana en solo lectura puede usarlos.
_METODOS_DE_LECTURA = {"GET", "HEAD", "OPTIONS"}


# Se declara antes que cabeceras_de_seguridad para que su respuesta 403 tambien lleve esas cabeceras.
@app.middleware("http")
async def solo_lectura(request: Request, call_next):
    """Una ventana abierta en solo lectura (pantalla de una reparticion desde la PC del director, cabecera
    X-Solo-Lectura) no escribe nada en el ejercicio, aunque quien pida sea el director: se rechaza cualquier metodo
    que no sea de lectura. Entrar, salir o cambiar la clave (/api/auth/) no tocan el ejercicio y se permiten.
    Es un resguardo contra errores del director, no un limite de seguridad: el director puede todo desde su consola."""
    if (request.headers.get(auth_mod.CABECERA_SOLO_LECTURA) and request.method not in _METODOS_DE_LECTURA
            and not request.url.path.startswith("/api/auth/")):
        return JSONResponse(status_code=403, content={"detail": "Esta ventana esta en solo lectura"})
    return await call_next(request)


@app.middleware("http")
async def turno_del_motor(request: Request, call_next):
    """Lo que escribe en un ejercicio espera a que termine el paso del reloj en curso (y el reloj, a que termine la
    escritura): app/candado.py. Las lecturas no esperan."""
    if request.method in _METODOS_DE_LECTURA or not request.url.path.startswith("/api/escenarios/"):
        return await call_next(request)
    async with candado.motor():
        try:
            return await call_next(request)
        finally:
            state.hubo_escritura()  # el estado guardado de cada bando ya no sirve a quien solo mira


@app.middleware("http")
async def cabeceras_de_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers["Content-Security-Policy"] = CSP
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "no-referrer"
    ruta = request.url.path
    if ruta.startswith("/api/"):
        respuesta.headers["Cache-Control"] = "no-store"
    elif ruta == "/" or ruta.endswith((".js", ".css", ".html")):
        # el codigo de la interfaz se revalida siempre (ETag -> 304): tras actualizar el servidor nadie queda
        # con JavaScript viejo en cache. Las teselas e imagenes mantienen la cache normal del navegador.
        respuesta.headers["Cache-Control"] = "no-cache"
    if request.url.scheme == "https":
        respuesta.headers["Strict-Transport-Security"] = "max-age=31536000"
    return respuesta


app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(escenarios.router)
app.include_router(clima.router)
app.include_router(unidades.router)
app.include_router(ordenes.router)
app.include_router(misiones.router)
app.include_router(terreno.router)
app.include_router(graficos.router)
app.include_router(objetivos.router)
app.include_router(pmi.router)
app.include_router(zonas.router)
app.include_router(grupos.router)
app.include_router(pmo.router)
app.include_router(tiem.router)
app.include_router(naciones.router)
app.include_router(plantillas.router)
app.include_router(catalogo.router)
app.include_router(evaluacion.router)
app.include_router(ciber.router)
app.include_router(banco.router)
app.include_router(planes.router)
app.include_router(ws.router)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")


@app.get("/")
def index(request: Request):
    if not perfil_mod.operaciones():
        return FileResponse(FRONTEND_DIR / "index.html")
    # CondorVeOperaciones: la misma pagina con su nombre y sin lo de aula (app/perfil.py).
    # Lleva ETag como la de FileResponse: el navegador revalida y recibe 304 si no cambio.
    html = perfil_mod.pagina_inicio((FRONTEND_DIR / "index.html").read_text(encoding="utf-8"))
    etag = '"' + hashlib.sha256(html.encode("utf-8")).hexdigest()[:32] + '"'
    if etag in request.headers.get("if-none-match", ""):
        return Response(status_code=304, headers={"ETag": etag})
    return HTMLResponse(html, headers={"ETag": etag})


@app.get("/api/perfil")
def perfil():
    """Perfil de la instalacion (entrenamiento u operaciones) y su nombre: lo usan las paginas sueltas."""
    return perfil_mod.publico()
