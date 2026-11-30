import json

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app import auth, comunicaciones
from app.db import get_db
from app.models.usuario import Usuario
from app.ws_manager import manager

router = APIRouter()


@router.websocket("/ws/{escenario_id}")
async def websocket_escenario(
    websocket: WebSocket, escenario_id: int, db: Session = Depends(get_db)
):
    """Una conexion por alumno abierta toda la clase: la sesion de base se cierra despues de cada uso (asi devuelve su
    conexion al grupo) y se vuelve a abrir con el mensaje siguiente. Con una conexion tomada por cada alumno el grupo se
    agotaba en un aula llena y los pedidos fallaban por tiempo de espera."""
    usuario = auth.usuario_ws(websocket, db)
    if usuario is None:
        db.close()
        await websocket.close(code=4401)
        return
    try:
        escenario = auth.escenario_accesible(db, escenario_id, usuario)
    except HTTPException:
        db.close()
        await websocket.close(code=4404)
        return

    conexion = await manager.conectar(escenario_id, websocket, usuario)
    try:
        await manager.enviar_estado(db, escenario, conexion)
        await websocket.send_json({"tipo": "chat_historial", "mensajes": comunicaciones.historial_para(db, escenario, usuario)})
        db.close()
        while True:
            texto = await websocket.receive_text()
            if not texto.startswith("{"):
                continue  # keep-alive
            try:
                datos = json.loads(texto)
            except ValueError:
                continue
            if not isinstance(datos, dict):
                continue
            try:
                usuario = db.get(Usuario, conexion.usuario_id)
                escenario = db.get(type(escenario), escenario_id)
                if usuario is None or not usuario.activo or escenario is None:
                    break
                if datos.get("tipo") == "chat":
                    error = await comunicaciones.procesar(manager, db, escenario, usuario, datos)
                    if error:
                        await websocket.send_json({"tipo": "chat_error", "detalle": error})
                elif usuario.rol == "instructor" and "vista" in datos:
                    # "Ver como": el instructor elige que bando quiere ver (o la vista completa).
                    if datos["vista"] in ("azul", "rojo", "completa"):
                        conexion.vista = None if datos["vista"] == "completa" else datos["vista"]
                        await manager.enviar_estado(db, escenario, conexion)
            finally:
                db.close()
    except WebSocketDisconnect:
        pass
    finally:
        manager.desconectar(escenario_id, conexion)
        db.close()
