import asyncio
import time
from dataclasses import dataclass

from fastapi import WebSocket
from sqlalchemy.orm import Session

from app import state
from app.models.escenario import Escenario

# Cuanto vale una consulta de la repeticion 3D en vivo como "alguien esta mirando" (segundos reales). La pagina
# consulta cada 4 s: con 15 s de margen, un sondeo perdido no detiene el reloj, y al cerrarla se detiene enseguida.
PRESENCIA_S = 15.0


@dataclass(eq=False)
class Conexion:
    websocket: WebSocket
    usuario_id: int
    rol: str
    vista: str | None = None  # solo instructores: "azul" | "rojo" para "ver como" ese bando

    @property
    def rol_efectivo(self) -> str:
        return self.vista or self.rol


class ConnectionManager:
    """Conexiones WebSocket agrupadas por escenario. Cada conexion recibe el
    estado filtrado segun su rol (niebla de guerra), nunca el estado completo."""

    def __init__(self) -> None:
        self._conexiones: dict[int, list[Conexion]] = {}
        self._tareas: set = set()
        # ultima consulta de la repeticion 3D en vivo de cada escenario (time.monotonic): esa pagina no abre WebSocket
        self._presencia: dict[int, float] = {}

    def conexiones(self, escenario_id: int) -> list[Conexion]:
        return list(self._conexiones.get(escenario_id, []))

    def marcar_presencia(self, escenario_id: int) -> None:
        """Alguien sigue el escenario sin WebSocket (la repeticion 3D en vivo): cuenta como abierto PRESENCIA_S."""
        self._presencia[escenario_id] = time.monotonic()

    def escenarios_con_conexiones(self) -> list[int]:
        """Escenarios que alguien esta mirando: con un WebSocket abierto (la pantalla principal) o con la repeticion 3D
        en vivo consultada hace menos de PRESENCIA_S. Solo esos avanzan con el reloj (app/reloj.py)."""
        ahora = time.monotonic()
        for eid in [e for e, t in self._presencia.items() if ahora - t > PRESENCIA_S]:
            del self._presencia[eid]
        ids = [eid for eid, lista in self._conexiones.items() if lista]
        return ids + [eid for eid in self._presencia if eid not in ids]

    async def conectar(self, escenario_id: int, websocket: WebSocket, usuario) -> Conexion:
        await websocket.accept()
        c = Conexion(websocket, usuario.id, usuario.rol)
        self._conexiones.setdefault(escenario_id, []).append(c)
        return c

    def desconectar(self, escenario_id: int, conexion: Conexion) -> None:
        lista = self._conexiones.get(escenario_id, [])
        if conexion in lista:
            lista.remove(conexion)

    def difundir_tras_accion(self, db: Session, escenario: Escenario, usuario) -> asyncio.Task:
        """Despues de lo que hace un usuario: si es un alumno, a su bando al instante (difundir_estado con solo_bando);
        si es el director, a todos. Se hace aparte, con su propia sesion, cuando el pedido ya respondio: asi el pedido
        suelta enseguida el turno del motor (app/candado.py) y el reloj no espera detras del reenvio. Devuelve la
        tarea (las pruebas la esperan)."""
        rol = getattr(usuario, "rol", None)
        bando = rol if state.es_bando(rol) else None
        motor, escenario_id = db.get_bind(), escenario.id

        async def reenviar() -> None:
            with Session(bind=motor) as sesion:
                esc = sesion.get(Escenario, escenario_id)
                if esc is not None:
                    await self.difundir_estado(sesion, esc, bando)

        tarea = asyncio.create_task(reenviar())
        self._tareas.add(tarea)  # referencia hasta que termine (si no, el recolector la puede cortar)
        tarea.add_done_callback(self._tareas.discard)
        return tarea

    async def enviar_estado(self, db: Session, escenario: Escenario, conexion: Conexion) -> None:
        await conexion.websocket.send_json(state.estado_compartido(db, escenario, conexion.rol_efectivo))

    async def difundir_estado(self, db: Session, escenario: Escenario, solo_bando: str | None = None) -> None:
        """Estado completo a cada conexion, en su vista. Con `solo_bando` (la accion de un alumno: una orden, una
        mision...), al instante solo a ese bando, que necesita ver su orden ya; a los demas (el otro bando no ve las
        ordenes ajenas, el director y el observador) se lo manda el reloj en su proxima vuelta (menos de 2 s): con
        un aula llena y un ejercicio grande, recalcular la vista de todos con cada orden saturaba el servidor."""
        if solo_bando is not None:
            from app import reloj  # importacion tardia: el reloj usa este modulo

            reloj.marcar_cambios(escenario.id)
        vistas: dict[str, dict] = {}
        for c in self.conexiones(escenario.id):
            rol = c.rol_efectivo
            if solo_bando is not None and rol != solo_bando:
                continue
            # una vista por rol: el observador ve todo pero no lo que es solo del director (asistente, comunicaciones
            # simuladas, inteligencia); antes compartian la copia del primero que se conectaba
            clave = rol
            if clave not in vistas:
                vistas[clave] = state.estado_compartido(db, escenario, rol)  # lo reusan los GET del mismo segundo
            try:
                await c.websocket.send_json(vistas[clave])
            except Exception:
                self.desconectar(escenario.id, c)

    async def difundir_posiciones(self, db: Session, escenario: Escenario) -> None:
        """Reloj y posiciones de las unidades (tiempo real), filtradas por la niebla de guerra de cada vista."""
        from app.engine import tiempo_real  # importacion tardia: el motor importa los modelos

        vistas: dict[str, dict] = {}
        for c in self.conexiones(escenario.id):
            rol = c.rol_efectivo
            clave = rol if state.es_bando(rol) else "completa"
            if clave not in vistas:
                vistas[clave] = tiempo_real.posiciones_para(db, escenario, rol)
            try:
                await c.websocket.send_json(vistas[clave])
            except Exception:
                self.desconectar(escenario.id, c)

    async def difundir_alertas(self, escenario_id: int, alertas: list[dict]) -> None:
        """Alertas del tiempo real: cada bando recibe las suyas al instante; el director y el observador, todas."""
        if not alertas:
            return
        for c in self.conexiones(escenario_id):
            rol = c.rol_efectivo
            for a in alertas:
                if state.es_bando(rol) and a["bando"] not in (rol, "todos"):
                    continue
                try:
                    await c.websocket.send_json({"tipo": "alerta", **a})
                except Exception:
                    self.desconectar(escenario_id, c)
                    break

    async def difundir_chats(self, escenario_id: int, mensajes: list) -> None:
        """Mensajes que el director automatico escribio en el chat (eventos_auto): a su canal, al instante."""
        if not mensajes:
            return
        from app import comunicaciones  # importacion tardia: comunicaciones usa este modulo

        for c in self.conexiones(escenario_id):
            for m in mensajes:
                if c.rol == "instructor" or (state.es_bando(c.rol) and m.canal in (c.rol, "todos")):
                    try:
                        await c.websocket.send_json(comunicaciones.payload_de(m))
                    except Exception:
                        self.desconectar(escenario_id, c)
                        break

    async def difundir_grafico(self, escenario_id: int, mensaje: dict, bando: str) -> None:
        """Envia un cambio de graficos tacticos solo a quienes pueden ver los del `bando`."""
        for c in self.conexiones(escenario_id):
            if not state.grafico_visible(bando, c.rol_efectivo):
                continue
            try:
                await c.websocket.send_json(mensaje)
            except Exception:
                self.desconectar(escenario_id, c)

    async def expulsar(self, usuario_id: int) -> None:
        for escenario_id, lista in list(self._conexiones.items()):
            for c in list(lista):
                if c.usuario_id == usuario_id:
                    self.desconectar(escenario_id, c)
                    try:
                        await c.websocket.close(code=4401)
                    except Exception:
                        pass


manager = ConnectionManager()
