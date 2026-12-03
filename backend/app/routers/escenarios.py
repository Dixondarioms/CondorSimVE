import asyncio
import json
import re
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from sqlalchemy.orm import Session

from app import adversario, auth, diapositivas_html, informe_docx, informe_html, reloj, schemas, state
from app.db import get_db
from app.engine import toe
from app.engine import inteligencia
from app.engine import transmisiones
from app.engine import apresto
from app.engine import aar, calendario, catalogo, clock, geo, naciones, plantillas, puestos, tiempo_real, timeline
from app.engine import doctrina as doctrina_mod
from app.engine import componentes, operaciones, perfil_adversario
from app.models.aar import Instantanea
from app.models.objetivo import Objetivo
from app.models.problema_militar import ProblemaMilitar
from app.models.documento_tiem import DocumentoTiem
from app.models.asignacion import Asignacion
from app.models.escenario import Escenario
from app.models.evento import Evento
from app.models.unidad import Unidad
from app.models.usuario import Usuario
from app.ws_manager import manager

router = APIRouter(prefix="/api/escenarios", tags=["escenarios"])
solo_instructor = auth.requiere_roles("instructor")


async def _difundir_y_estado(db: Session, esc: Escenario, usuario: Usuario, vista: str | None = None):
    await manager.difundir_estado(db, esc)
    return state.estado_para(db, esc, _rol_vista(usuario, vista))


def _rol_vista(usuario: Usuario, vista: str | None) -> str:
    """Solo un instructor puede pedir la vista de un bando ("ver como")."""
    return vista if usuario.rol == "instructor" and vista in state.BANDOS else usuario.rol


@router.post("", response_model=schemas.EscenarioOut)
def crear_escenario(
    payload: schemas.EscenarioCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(solo_instructor),
):
    escenario = Escenario(nombre=payload.nombre)
    db.add(escenario)
    db.commit()
    db.refresh(escenario)
    return escenario


@router.get("", response_model=list[schemas.EscenarioOut])
def listar_escenarios(
    archivados: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    q = db.query(Escenario)
    if usuario.rol != "instructor":
        q = q.join(Asignacion, Asignacion.escenario_id == Escenario.id).filter(
            Asignacion.usuario_id == usuario.id
        )
    if not (archivados and usuario.rol == "instructor"):
        q = q.filter(Escenario.archivado.is_(False))
    return q.order_by(Escenario.id.desc()).all()


@router.get("/{escenario_id}")
def obtener_escenario(
    vista: str | None = None,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    # quien solo mira recibe el ultimo estado armado si es reciente y nadie escribio desde entonces (app/state.py)
    return state.estado_compartido(db, esc, _rol_vista(usuario, vista), tolerancia_s=reloj.intervalo_estado(esc.id))


MAX_TURNOS_DE_UNA_VEZ = 24


@router.post("/{escenario_id}/avanzar_turno")
async def avanzar_turno(
    n: int = 1,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    """Adelanta el reloj `n` horas simuladas de una vez (para saltar los periodos tranquilos de un ejercicio largo):
    todo se mueve, combate y consume como si el reloj hubiera corrido. Se puede con el reloj detenido."""
    _exigir_reloj(esc, usuario)
    if esc.estado == "finalizado":
        raise HTTPException(status_code=400, detail="El escenario ya finalizo")
    if not 1 <= n <= tiempo_real.MAX_ADELANTO_H:
        raise HTTPException(status_code=400, detail=f"Se adelantan entre 1 y {tiempo_real.MAX_ADELANTO_H} horas de una vez")
    # en un hilo aparte (hasta 24 h simuladas): el servidor sigue atendiendo; el turno del motor ya lo tiene este
    # pedido (app/candado.py), asi el reloj no corre a la vez
    informe = await asyncio.to_thread(tiempo_real.paso, db, esc, n * 3600.0)
    db.commit()
    await manager.difundir_alertas(esc.id, informe.alertas)
    await manager.difundir_chats(esc.id, informe.chats)
    reloj.marcar_cambios(esc.id)
    await manager.difundir_estado(db, esc)
    return state.estado_para(db, esc, usuario.rol)


MOTIVO_SIN_TURNOS = "En el Cóndor el tiempo avanza solo: use la pausa y la velocidad del reloj."


def _exigir_reloj(esc: Escenario, usuario: Usuario) -> None:
    """El reloj lo maneja el director; en un ensayo (juego de guerra del TIEM), el Comandante o el JEM del bando que
    ensaya, que juega solo contra el enemigo; en un ejercicio de practica (como el Tutorial), el Comandante o el JEM de
    cada bando (con toda la clase en el Tutorial, cualquier alumno podia detener o adelantar el reloj de todos)."""
    if usuario.rol == "instructor":
        return
    manda = usuario.rol in puestos.BANDOS and puestos.puede(usuario.puesto, "listo")
    if getattr(esc, "practica", False) and manda:
        return
    if esc.ensayo_de is not None and usuario.rol == esc.ensayo_bando and manda and not usuario.componente:
        return
    raise HTTPException(status_code=403, detail="El reloj lo maneja el director del ejercicio (en un ensayo o en un "
                                                "ejercicio de práctica, el Comandante o el JEM del bando)")


@router.post("/{escenario_id}/reloj")
async def ajustar_reloj(
    payload: schemas.RelojIn,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    """El director pone en marcha o detiene el reloj y elige su velocidad (1x, 10x o 60x)."""
    _exigir_reloj(esc, usuario)
    if esc.estado == "finalizado":
        raise HTTPException(status_code=400, detail="El escenario ya finalizo")
    if payload.velocidad is not None:
        if payload.velocidad not in tiempo_real.VELOCIDADES:
            raise HTTPException(status_code=400, detail="Velocidades posibles: 1x, 10x y 60x")
        esc.velocidad = payload.velocidad
    if payload.estado == "activo":
        clock.reanudar(db, esc)
    elif payload.estado == "pausado":
        clock.pausar(db, esc)
    db.commit()
    reloj.marcar_cambios(esc.id)
    return await _difundir_y_estado(db, esc, usuario)



@router.put("/{escenario_id}/doctrina/{bando}")
async def cambiar_doctrina(
    bando: str,
    payload: dict,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    """Doctrina y reglas de enfrentamiento de un bando (engine/doctrina.py). La fijan el director o el Comandante y el
    JEM del bando; cada unidad puede tener la suya (PUT /unidades/{id}/doctrina)."""
    if bando not in ("azul", "rojo"):
        raise HTTPException(status_code=404, detail="Bando desconocido")
    if usuario.rol != "instructor":
        if usuario.rol != bando:
            raise HTTPException(status_code=403, detail="Solo puede fijar la doctrina de su bando")
        auth.exigir_funcion(usuario, "listo")
    problemas = doctrina_mod.errores(payload)
    if problemas:
        raise HTTPException(status_code=400, detail=" ".join(problemas))
    nueva = doctrina_mod.fijar_bando(esc, bando, payload)
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino=bando,
                  descripcion=f"[{tiempo_real.hora_del_dia(esc)}] Doctrina del bando: {doctrina_mod.texto(nueva)}"))
    db.commit()
    await manager.difundir_estado(db, esc)
    return {"bando": bando, "doctrina": nueva, "texto": doctrina_mod.texto(nueva)}


@router.put("/{escenario_id}/adversario")
async def fijar_adversario(
    payload: dict,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    _: Usuario = Depends(solo_instructor),
):
    """Quien es el adversario (bando rojo) y como lo conduce la IA (engine/perfil_adversario.py; solo el director).

    `{"perfil": "estado_real", "nacion": "colombia"}`, `{"perfil": "imaginario", "nombre": "República de Ostrania"}` o
    `{"perfil": "no_estatal", "nombre": "Frente armado del sur"}`; `ia` (bool) enciende o apaga el adversario
    automatico y `nivel` (prudente | normal | agresiva) fija el riesgo que toma."""
    desconocidos = set(payload) - {"perfil", "nacion", "nombre", "ia", "nivel"}
    if desconocidos:
        raise HTTPException(status_code=400, detail=f"Campos desconocidos: {', '.join(sorted(desconocidos))}")
    partes = []
    if "perfil" in payload:
        perfil, nacion, nombre = payload["perfil"], payload.get("nacion") or "", payload.get("nombre") or ""
        if not all(isinstance(x, str) for x in (perfil, nacion, nombre)):
            raise HTTPException(status_code=400, detail="Perfil, nacion y nombre son textos")
        problemas = perfil_adversario.errores(perfil, nacion, nombre, esc.nacion_azul or "")
        if problemas:
            raise HTTPException(status_code=400, detail=" ".join(problemas))
        perfil_adversario.fijar(esc, perfil, nacion, nombre)
        partes.append(f"el adversario es {perfil_adversario.nombre(esc)} ({perfil_adversario.PERFILES[perfil].lower()})")
    if "nivel" in payload:
        if payload["nivel"] not in adversario.NIVELES:
            raise HTTPException(status_code=400, detail="Nivel desconocido: prudente, normal o agresiva")
        if payload["nivel"] != esc.ia_nivel:
            esc.ia_nivel = payload["nivel"]
            partes.append(f"nivel del adversario automatico: {esc.ia_nivel}")
    encendida = False
    if "ia" in payload:
        if not isinstance(payload["ia"], bool):
            raise HTTPException(status_code=400, detail="ia es verdadero o falso")
        if payload["ia"] != esc.ia_rojo:
            esc.ia_rojo = payload["ia"]
            encendida = esc.ia_rojo
            partes.append(f"adversario automatico del bando Rojo {'activado' if esc.ia_rojo else 'desactivado'}")
            if not esc.ia_rojo:
                esc.listo_rojo = False
    if not partes:
        return {"perfil": perfil_adversario.perfil_de(esc), "nombre": perfil_adversario.nombre(esc),
                "ia": esc.ia_rojo, "nivel": esc.ia_nivel}
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                  descripcion=f"[{tiempo_real.hora_del_dia(esc)}] Direccion del ejercicio: " + "; ".join(partes) + "."))
    aar.registrar_ajuste(db, esc, "Adversario: " + ", ".join(partes))
    if encendida and esc.estado != "finalizado":
        db.flush()
        adversario.jugar_turno(db, esc, bandos=["rojo"])  # juega ya
    db.commit()
    await manager.difundir_estado(db, esc)
    return {"perfil": perfil_adversario.perfil_de(esc), "nombre": perfil_adversario.nombre(esc),
            "ia": esc.ia_rojo, "nivel": esc.ia_nivel}


@router.put("/{escenario_id}/operacion")
async def fijar_operacion(
    payload: dict,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    """Tipo de operación y responsabilidades de los componentes de la FANB (engine/operaciones.py).

    `{"tipo": "antiguerrilla"}` aplica el tipo (plan por defecto, reglas de enfrentamiento y fases; solo el director) y
    `{"plan": {"armada": {"rol": "apoyo", "modo": "individual", "cometido": "…"}}}` cambia lo que la Comandancia en
    Jefe decide para un componente (el director, o el Comandante y el JEM del bando azul)."""
    if usuario.rol != "instructor":
        if usuario.rol != "azul":
            raise HTTPException(status_code=403, detail="Solo la Comandancia en Jefe (bando azul) o el director")
        if usuario.componente:
            # aula de un componente: su Comandante o su JEM precisan el cometido propio; el tipo de operación, el rol
            # y el modo los decide la Comandancia en Jefe (el aula del Estado Mayor Conjunto)
            if puestos.normalizar(usuario.puesto) not in puestos.GENERALES:
                raise HTTPException(status_code=403, detail="El cometido del componente lo precisan su Comandante o su JEM")
            plan = payload.get("plan")
            propio = plan.get(usuario.componente) if isinstance(plan, dict) else None
            if set(payload) != {"plan"} or set(plan) != {usuario.componente} or not isinstance(propio, dict) \
                    or set(propio) != {"cometido"}:
                raise HTTPException(status_code=403, detail=(
                    "Desde el aula del componente solo se precisa el cometido propio; el tipo de operación, el rol y "
                    "el modo los decide la Comandancia en Jefe"))
        else:
            auth.exigir_funcion(usuario, "listo")
    desconocidos = set(payload) - {"tipo", "plan"}
    if desconocidos:
        raise HTTPException(status_code=400, detail=f"Campos desconocidos: {', '.join(sorted(desconocidos))}")
    partes = []
    if "tipo" in payload:
        if usuario.rol != "instructor":
            raise HTTPException(status_code=403, detail="Solo el director cambia el tipo de operación")
        if payload["tipo"] not in operaciones.OPERACIONES:
            raise HTTPException(status_code=400, detail="Tipo de operación desconocido")
        op = operaciones.aplicar(esc, payload["tipo"])
        partes.append(f"operación: {op.nombre}")
        if not esc.ia_rojo:  # en las operaciones conjuntas el adversario lo conduce la IA
            esc.ia_rojo = True
            partes.append("el bando Rojo lo conduce el adversario automático")
    if "plan" in payload:
        problemas = operaciones.errores_plan(payload["plan"])
        if problemas:
            raise HTTPException(status_code=400, detail=" ".join(problemas))
        operaciones.fijar_plan(esc, payload["plan"])
        quien = (f"el Estado Mayor de {componentes.FANB[usuario.componente].siglas} precisó su cometido"
                 if usuario.rol == "azul" and usuario.componente else
                 "la Comandancia en Jefe cambió el cometido de " + ", ".join(
                     componentes.FANB[c].siglas for c in payload["plan"]))
        partes.append(quien)
    if not partes:
        raise HTTPException(status_code=400, detail="Indique el tipo de operación o el plan")
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                  descripcion=f"[{tiempo_real.hora_del_dia(esc)}] " + "; ".join(partes)))
    db.commit()
    await manager.difundir_estado(db, esc)
    return {"tipo_operacion": esc.tipo_operacion, "plan": operaciones.plan_de(esc)}


@router.post("/{escenario_id}/pcao")
async def ordenar_pcao(
    payload: schemas.PcaoIn,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    """Ordena la Puesta en Completo Apresto Operacional: el comandante o el JEM del bando, o el instructor. Si el
    bando tiene un Plan de PCAO con los plazos de los 5 eventos, rigen esos plazos."""
    if usuario.rol in ("azul", "rojo"):
        if (usuario.puesto or "comandante") not in ("comandante", "jem"):
            raise HTTPException(status_code=403, detail="La PCAO la ordena el Comandante o el Jefe de Estado Mayor")
        bando = usuario.rol
    elif usuario.rol == "instructor" and payload.bando:
        bando = payload.bando
    else:
        raise HTTPException(status_code=403, detail="Solo el comandante del bando o el instructor ordenan la PCAO")
    c = apresto.config(esc, bando)
    if c["grado"] == "completo":
        raise HTTPException(status_code=400, detail="El bando ya está en Completo Apresto Operacional")
    if c.get("pcao_inicio") is not None:
        raise HTTPException(status_code=400, detail="La PCAO ya está en marcha")
    doc = db.query(DocumentoTiem).filter(DocumentoTiem.escenario_id == esc.id, DocumentoTiem.bando == bando,
                                         DocumentoTiem.tipo == "plan_pcao").one_or_none()
    plazos = apresto.plazos_del_plan(json.loads(doc.contenido_json)) if doc is not None else None
    apresto.iniciar_pcao(esc, bando, esc.turno_actual, plazos)
    p = apresto.progreso(esc, bando, esc.turno_actual)
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino=bando,
                  descripcion=f"Se ordenó la Puesta en Completo Apresto Operacional (PCAO): {p['total']} turnos en 5 "
                              f"eventos{' según el Plan de PCAO' if plazos else ''}; termina en el turno "
                              f"{esc.turno_actual + p['total']}."))
    db.commit()
    await manager.difundir_estado(db, esc)
    return apresto.resumen(esc, bando, db.query(Unidad).filter(Unidad.escenario_id == esc.id).all())


@router.put("/{escenario_id}/transmisiones")
async def guardar_transmisiones(
    payload: schemas.PlanTransmisionesIn,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    """Plan de transmisiones del bando: cada alumno, el de su bando; el instructor, el que indique."""
    if usuario.rol in ("azul", "rojo"):
        bando = usuario.rol
    elif usuario.rol == "instructor" and payload.bando:
        bando = payload.bando
    else:
        raise HTTPException(status_code=403, detail="Solo los alumnos de un bando o el instructor editan el plan")
    transmisiones.guardar(esc, bando, [r.model_dump() for r in payload.redes], esc.turno_actual)
    errores = transmisiones.errores(transmisiones.plan(esc, bando), esc.turno_actual)
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="comunicaciones", bando_destino=bando,
                  descripcion=f"Plan de transmisiones actualizado por {usuario.username}"
                              + (f" con {len(errores)} observación(es)." if errores else ": sin observaciones.")))
    db.commit()
    await manager.difundir_estado(db, esc)
    return transmisiones.resumen(esc, bando, esc.turno_actual)


@router.post("/{escenario_id}/pausar")
async def pausar(
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    _exigir_reloj(esc, usuario)
    clock.pausar(db, esc)
    return await _difundir_y_estado(db, esc, usuario)


@router.post("/{escenario_id}/reanudar")
async def reanudar(
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.usuario_actual),
):
    _exigir_reloj(esc, usuario)
    if esc.estado == "finalizado":
        raise HTTPException(status_code=400, detail="El escenario ya finalizo")
    clock.reanudar(db, esc)
    return await _difundir_y_estado(db, esc, usuario)


@router.put("/{escenario_id}/trafico")
async def generar_trafico(
    payload: schemas.TraficoIn,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_instructor),
):
    """El director pide trafico civil (aviones por aerovias, mercantes y pesqueros) en una zona (la vista del mapa);
    el motor lo mantiene mientras corre el reloj (engine/trafico.py)."""
    from app.engine import trafico

    z = payload.zona
    if not (-90 <= z[0] <= 90 and -90 <= z[2] <= 90 and abs(z[2] - z[0]) > 0.05 and abs(z[3] - z[1]) > 0.05):
        raise HTTPException(status_code=400, detail="La zona del tráfico no es válida: acerque o aleje el mapa")
    d = trafico.configurar(esc, payload.aviones, payload.mercantes, payload.pesqueros, list(z))
    tiempo_real.mundo_de(esc.id).trafico_en = -1e9  # aparece en el proximo paso del reloj
    db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                  sim_segundos=esc.sim_segundos,
                  descripcion=f"[{tiempo_real.hora_del_dia(esc)}] Tráfico civil en la zona: {d['aviones']} aviones, "
                              f"{d['mercantes']} mercantes y {d['pesqueros']} pesqueros. Con las armas libres se les puede "
                              "tirar por error (daño colateral): conviene restringirlas."))
    db.commit()
    return await _difundir_y_estado(db, esc, usuario)


@router.get("/{escenario_id}/eventos_auto")
def ver_eventos_auto(
    esc: Escenario = Depends(auth.escenario_dep),
    _: Usuario = Depends(solo_instructor),
):
    from app.engine import eventos_auto

    d = eventos_auto.config(esc)
    return {"reglas": d["reglas"], "puntos": d["puntos"], "disparadores": eventos_auto.DISPARADORES,
            "acciones": eventos_auto.ACCIONES}


@router.put("/{escenario_id}/eventos_auto")
async def guardar_eventos_auto(
    payload: dict,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_instructor),
):
    """El director reemplaza la lista de reglas (se conserva cuantas veces se disparo cada una)."""
    from app.engine import eventos_auto

    reglas = payload.get("reglas")
    errores = eventos_auto.validar(reglas)
    if errores:
        raise HTTPException(status_code=400, detail=" ".join(errores[:3]))
    d = eventos_auto.config(esc)
    d["reglas"] = eventos_auto.normalizar(reglas, d["reglas"])
    eventos_auto.guardar(esc, d)
    db.commit()
    await manager.difundir_estado(db, esc)
    return {"reglas": d["reglas"]}


@router.delete("/{escenario_id}/trafico")
async def quitar_trafico(
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_instructor),
):
    from app.engine import trafico

    esc.trafico_json = None
    trafico.retirar_todo(db, esc)
    db.commit()
    return await _difundir_y_estado(db, esc, usuario)


@router.post("/{escenario_id}/finalizar")
async def finalizar(
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_instructor),
):
    clock.finalizar(db, esc)
    return await _difundir_y_estado(db, esc, usuario)


@router.patch("/{escenario_id}/config")
async def configurar(
    payload: schemas.EscenarioConfig,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_instructor),
):
    cambios = []
    if payload.pausa_auto is not None:
        desconocidas = set(payload.pausa_auto) - set(tiempo_real.CAUSAS_PAUSA)
        if desconocidas:
            raise HTTPException(status_code=400, detail=f"Causas de pausa desconocidas: {', '.join(sorted(desconocidas))}")
        actual = tiempo_real.pausa_auto(esc)
        actual.update(payload.pausa_auto)
        esc.pausa_auto_json = json.dumps(actual)
        elegidas = [tiempo_real.CAUSAS_PAUSA[c].lower() for c, v in actual.items() if v]
        cambios.append("pausa automática: " + (", ".join(elegidas) if elegidas else "ninguna"))
    if payload.clima is not None and payload.clima != esc.clima:
        esc.clima = payload.clima
        db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="clima", bando_destino="todos",
                      descripcion=f"El clima cambia a {payload.clima}."))
    if payload.azar is not None and payload.azar != esc.azar:
        esc.azar = payload.azar
        cambios.append(f"azar {'activado' if payload.azar else 'desactivado'}")
    if payload.auto_resolver is not None and payload.auto_resolver != esc.auto_resolver:
        esc.auto_resolver = payload.auto_resolver
        cambios.append(f"resolucion automatica {'activada' if payload.auto_resolver else 'desactivada'}")
    if payload.limite_decision_seg is not None:
        esc.limite_decision_seg = payload.limite_decision_seg or None
        clock.programar_limite(esc)
        cambios.append(f"limite de decision {esc.limite_decision_seg or 'sin limite'} s")
    for campo, etiqueta in (("com_latencia_ms", "latencia de radio"), ("com_jitter_ms", "variacion de latencia"),
                            ("com_perdida_pct", "perdida de mensajes"), ("com_ordenes_pct", "ordenes demoradas")):
        nuevo = getattr(payload, campo)
        if nuevo is not None and nuevo != getattr(esc, campo):
            setattr(esc, campo, nuevo)
            cambios.append(f"{etiqueta} {nuevo}" + (" %" if campo.endswith("pct") else " ms"))
    if payload.hora_inicio is not None:
        h, m = payload.hora_inicio.split(":")
        nueva = int(h) * 60 + int(m)
        if nueva != esc.hora_inicio_min:
            esc.hora_inicio_min = nueva
            cambios.append(f"hora simulada inicial {payload.hora_inicio}")
    for campo, etiqueta in (("niebla", "niebla de guerra"), ("logistica", "consumo y reabastecimiento"),
                            ("efectos_clima", "efectos del clima"), ("fuego_automatico", "fuego automatico (patrullas y antiaerea)"),
                            ("enlace_datos", "imagen comun por enlace de datos"),
                            ("practica", "ejercicio de practica (el alumno maneja el reloj)"),
                            ("fuego_amigo", "fuego amigo e IFF")):
        nuevo = getattr(payload, campo)
        if nuevo is not None and nuevo != getattr(esc, campo):
            setattr(esc, campo, nuevo)
            cambios.append(f"{etiqueta} {'activado' if nuevo else 'desactivado'}")
            db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                          descripcion=f"Direccion del ejercicio: {etiqueta} {'activado' if nuevo else 'desactivado'}."))
    if payload.ia_nivel is not None and payload.ia_nivel != esc.ia_nivel:
        esc.ia_nivel = payload.ia_nivel
        cambios.append(f"nivel del adversario automatico: {payload.ia_nivel}")
    if payload.fallas is not None and payload.fallas != esc.fallas:
        esc.fallas = payload.fallas
        cambios.append(f"disponibilidad y fallas de las aeronaves {'activadas' if payload.fallas else 'desactivadas'}")
        db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                      descripcion="Direccion del ejercicio: disponibilidad y fallas de las aeronaves "
                                  f"{'activadas' if payload.fallas else 'desactivadas'}."))
    if payload.personal is not None:
        actual = {b: toe.config(esc, b) for b in ("azul", "rojo")}
        for bando, datos in payload.personal.items():
            nuevos = {k: v for k, v in datos.model_dump().items() if v is not None}
            if nuevos:
                actual[bando] = {**actual[bando], **nuevos}
                cambios.append(f"personal del bando {bando.capitalize()}: " + ", ".join(f"{k} {v}" for k, v in nuevos.items()))
        esc.personal_json = json.dumps(actual)
    if payload.apresto is not None:
        for bando, datos in payload.apresto.items():
            d = datos.model_dump(exclude_none=True)
            reiniciar = d.pop("reiniciar_pcao", False)
            if reiniciar or d.get("grado") in ("paz", "elevado"):
                d["pcao_inicio"] = None
            c = apresto.guardar(esc, bando, **d)
            cambios.append(f"apresto del bando {bando.capitalize()}: {apresto.NOMBRE_GRADO[c['grado']]}"
                           + (f", fase {apresto.FASES[int(c['fase'])]}" if c["grado"] == "elevado" else ""))
            db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino=bando,
                          descripcion=f"El bando pasa a {apresto.NOMBRE_GRADO[c['grado']]}"
                                      + (f" (fase {apresto.FASES[int(c['fase'])]})." if c["grado"] == "elevado" else ".")))
    if payload.inteligencia is not None:
        for bando, datos in payload.inteligencia.items():
            c = inteligencia.configurar(esc, bando, datos.satelites, datos.tipo)
            cambios.append(f"satélites del bando {bando.capitalize()}: {c['satelites']} ({c['tipo']})")
    if payload.estado_mar is not None and payload.estado_mar != esc.estado_mar:
        from app.engine import mar  # importacion tardia

        esc.estado_mar = payload.estado_mar
        mar.fijar(esc)
        cambios.append(f"estado del mar: {mar.ESTADOS[payload.estado_mar].lower()}")
        db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="clima", bando_destino="todos",
                      descripcion=f"Estado del mar: {mar.ESTADOS[payload.estado_mar].lower()}."))
    if payload.dia_noche is not None and payload.dia_noche != esc.dia_noche:
        esc.dia_noche = payload.dia_noche
        cambios.append(f"ciclo de dia y noche {'activado' if payload.dia_noche else 'desactivado'}")
        db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                      descripcion=f"Direccion del ejercicio: ciclo de dia y noche {'activado' if payload.dia_noche else 'desactivado'}."))
    for bando in ("azul", "rojo"):
        pedida = getattr(payload, f"conduccion_{bando}")
        if pedida is None or pedida == esc.conduccion(bando):
            continue
        # "ia" enciende el adversario automatico; "alumnos" o "instructor" lo apagan
        setattr(payload, f"ia_{bando}", pedida == "ia")
        if pedida != "ia":
            setattr(esc, f"conduce_{bando}", pedida)
            if not getattr(esc, f"ia_{bando}"):
                cambios.append(f"bando {bando.capitalize()} conducido por {'el instructor' if pedida == 'instructor' else 'los alumnos'}")
                db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                              descripcion=f"Direccion del ejercicio: el bando {bando.capitalize()} lo conduce "
                                          f"{'el instructor' if pedida == 'instructor' else 'el grupo de alumnos'}."))
    _aplicar_calendario(payload, esc, cambios)
    ia_encendida = []
    for campo, etiqueta in (("ia_azul", "adversario automatico del bando Azul"), ("ia_rojo", "adversario automatico del bando Rojo")):
        nuevo = getattr(payload, campo)
        if nuevo is not None and nuevo != getattr(esc, campo):
            setattr(esc, campo, nuevo)
            cambios.append(f"{etiqueta} {'activado' if nuevo else 'desactivado'}")
            db.add(Evento(escenario_id=esc.id, turno=esc.turno_actual, tipo="direccion", bando_destino="todos",
                          descripcion=f"Direccion del ejercicio: {etiqueta} {'activado' if nuevo else 'desactivado'}."))
            if nuevo:
                ia_encendida.append(campo[3:])
            else:
                setattr(esc, f"listo_{campo[3:]}", False)
    if ia_encendida and esc.estado != "finalizado":
        db.flush()
        adversario.jugar_turno(db, esc, bandos=ia_encendida)  # juega ya el turno en curso
    for campo, etiqueta in (("nacion_azul", "Azul"), ("nacion_rojo", "Rojo")):
        nueva_nacion = getattr(payload, campo)
        if nueva_nacion is None or nueva_nacion == getattr(esc, campo):
            continue
        if nueva_nacion and naciones.obtener(nueva_nacion) is None:
            raise HTTPException(status_code=400, detail=f"Nacion desconocida: {nueva_nacion}")
        setattr(esc, campo, nueva_nacion)
        cambios.append(f"bando {etiqueta} representa a {naciones.obtener(nueva_nacion).nombre}" if nueva_nacion else f"bando {etiqueta} sin identidad nacional")
    if cambios:
        aar.registrar_ajuste(db, esc, "Configuracion: " + ", ".join(cambios))
    db.commit()
    return await _difundir_y_estado(db, esc, usuario)


def _aplicar_calendario(payload: schemas.EscenarioConfig, esc: Escenario, cambios: list[str]) -> None:
    """Fecha de inicio, hora H, ultimo turno y fases de la operacion (ver engine/calendario.py)."""
    if payload.fecha_inicio is not None and (payload.fecha_inicio or None) != esc.fecha_inicio:
        if payload.fecha_inicio:
            try:
                date.fromisoformat(payload.fecha_inicio)
            except ValueError:
                raise HTTPException(status_code=400, detail="Fecha de inicio invalida") from None
        esc.fecha_inicio = payload.fecha_inicio or None
        cambios.append(f"fecha del turno 1: {esc.fecha_inicio or 'sin fecha'}")
    if payload.turno_h is not None and (payload.turno_h or None) != esc.turno_h:
        esc.turno_h = payload.turno_h or None
        cambios.append(f"hora H en el turno {esc.turno_h}" if esc.turno_h else "sin hora H")
    if payload.turno_final is not None and (payload.turno_final or None) != esc.turno_final:
        esc.turno_final = payload.turno_final or None
        cambios.append(f"ultimo turno previsto {esc.turno_final}" if esc.turno_final else "sin ultimo turno previsto")
    if esc.turno_h and esc.turno_final and esc.turno_final < esc.turno_h:
        raise HTTPException(status_code=400, detail="El ultimo turno previsto no puede ser anterior a la hora H")
    if payload.fases is not None:
        try:
            fases = calendario.validar_fases([f.model_dump() for f in payload.fases])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        esc.fases_json = json.dumps(fases, ensure_ascii=False) if fases else None
        cambios.append("fases de la operacion " + (", ".join(f["nombre"] for f in fases) if fases else "por defecto"))


@router.post("/{escenario_id}/listo")
async def marcar_listo(
    payload: schemas.ListoIn,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(auth.conductor),
):
    raise HTTPException(status_code=400, detail=MOTIVO_SIN_TURNOS)


@router.post("/{escenario_id}/eventos", response_model=schemas.EventoOut)
async def inyectar_evento(
    payload: schemas.EventoCreate,
    esc: Escenario = Depends(auth.escenario_dep),
    db: Session = Depends(get_db),
    _: Usuario = Depends(solo_instructor),
):
    con_posicion = payload.lat is not None and payload.lon is not None
    evento = Evento(
        escenario_id=esc.id, turno=esc.turno_actual, tipo=payload.tipo,
        descripcion=payload.descripcion, bando_destino=payload.bando_destino,
        lat=payload.lat if con_posicion else None, lon=payload.lon if con_posicion else None,
        hasta_turno=(esc.turno_actual + (payload.turnos or 3)) if con_posicion else None, fuente=payload.fuente.strip(),
    )
    db.add(evento)
    db.commit()
    db.refresh(evento)
    await manager.difundir_estado(db, esc)
    return evento


# ---------- administracion de escenarios ----------
@router.post("/{escenario_id}/archivar")
def archivar(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
             _: Usuario = Depends(solo_instructor)):
    esc.archivado = True
    db.commit()
    return {"ok": True}


@router.post("/{escenario_id}/desarchivar")
def desarchivar(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                _: Usuario = Depends(solo_instructor)):
    esc.archivado = False
    db.commit()
    return {"ok": True}


# configuracion del ejercicio que la copia conserva (lo demas es estado de la partida: reloj, turno, listos, pausas...)
_CONFIG_A_COPIAR = (
    "clima", "azar", "auto_resolver", "limite_decision_seg", "hora_inicio_min", "com_latencia_ms", "com_jitter_ms",
    "com_perdida_pct", "com_ordenes_pct", "dia_noche", "ia_azul", "ia_rojo", "ia_nivel", "nacion_azul", "nacion_rojo",
    "conduce_azul", "conduce_rojo", "fecha_inicio", "turno_h", "turno_final", "fases_json", "doctrina_json",
    "trafico_json", "historia_json", "niebla", "logistica", "efectos_clima", "fuego_automatico", "fuego_amigo",
    "enlace_datos", "practica", "estado_mar", "fallas", "velocidad",
    "perfil_rojo", "nombre_rojo", "tipo_operacion", "plan_operacion_json",
)
_UNIDAD_A_COPIAR = ("nombre", "bando", "tipo", "clase", "echelon", "modelo", "aeronaves", "velocidad_kmh", "alcance_km",
                    "deteccion_km", "autonomia_km", "sidc", "perfil_vuelo", "personal", "radio_km", "pista_m",
                    "profundidad", "iff", "doctrina_json")


@router.post("/{escenario_id}/duplicar", response_model=schemas.EscenarioOut)
def duplicar(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
             _: Usuario = Depends(solo_instructor)):
    """Copia el ejercicio para jugarlo de nuevo (otra clase, o comparar dos partidas): el despliegue inicial (las unidades
    de la primera instantanea en sus posiciones, o las actuales si aun no empezo) con toda la fuerza, combustible,
    municion y carga; los aviones en su base; la configuracion (doctrina, trafico civil, eventos automaticos,
    interruptores, comunicaciones, identidad nacional); los objetivos, el PMO, las zonas y los campos minados de la
    preparacion; y los alumnos asignados. No copia lo que nacio durante la partida (misiles, salidas, trafico civil:
    el motor lo vuelve a generar)."""
    from app.engine import eventos_auto
    from app.models.mina import CampoMinas
    from app.models.zona import Zona

    base = db.query(Instantanea).filter(Instantanea.escenario_id == esc.id).order_by(Instantanea.turno).first()
    inicial = {u["id"]: u for u in json.loads(base.datos_json)["unidades"]} if base else None

    # "X (copia)", "X (copia 2)"...: dos ejercicios con el mismo nombre se confunden en la lista de los alumnos
    raiz = re.sub(r" \(copia(?: \d+)?\)$", "", esc.nombre)
    usados = {n for (n,) in db.query(Escenario.nombre).filter(Escenario.nombre.like(f"{raiz} (copia%"))}
    nombre, n = f"{raiz} (copia)", 2
    while nombre in usados:
        nombre, n = f"{raiz} (copia {n})", n + 1
    copia = Escenario(nombre=nombre, **{c: getattr(esc, c) for c in _CONFIG_A_COPIAR})
    reglas = eventos_auto.config(esc).get("reglas") or []
    if reglas:  # las reglas del director automatico, sin lo que ya disparo
        eventos_auto.guardar(copia, {"reglas": [dict(r, disparos=0) for r in reglas], "puntos": []})
    db.add(copia)
    db.flush()
    nuevas: dict[int, Unidad] = {}
    originales_u = [u for u in db.query(Unidad).filter(Unidad.escenario_id == esc.id).order_by(Unidad.id)
                    if not catalogo.obtener(u.clase, u.tipo).civil and (inicial is None or u.id in inicial)]
    for u in originales_u:
        lat, lon = (inicial[u.id]["lat"], inicial[u.id]["lon"]) if inicial else (u.lat, u.lon)
        nuevas[u.id] = Unidad(escenario_id=copia.id, lat=lat, lon=lon, carga=catalogo.obtener(u.clase, u.tipo).carga_max,
                              **{c: getattr(u, c) for c in _UNIDAD_A_COPIAR})
        if inicial and inicial[u.id].get("aeronaves"):  # los aviones del comienzo (las instantaneas nuevas los guardan)
            nuevas[u.id].aeronaves = inicial[u.id]["aeronaves"]
        db.add(nuevas[u.id])
    db.flush()
    for u in originales_u:  # los aviones que estaban en su base siguen alli
        if u.base_id not in nuevas:
            continue
        if inicial is None:
            en_base = bool(u.en_tierra)
        else:
            b = inicial[u.base_id]
            en_base = geo.distancia_km(inicial[u.id]["lat"], inicial[u.id]["lon"], b["lat"], b["lon"]) < 1.0
        if en_base:
            nuevas[u.id].en_tierra, nuevas[u.id].base_id = True, nuevas[u.base_id].id
    copias: dict[int, Objetivo] = {}
    originales = db.query(Objetivo).filter(Objetivo.escenario_id == esc.id).order_by(Objetivo.id).all()
    for o in originales:
        if o.unidad_id is not None and o.unidad_id not in nuevas:
            continue
        copias[o.id] = Objetivo(
            escenario_id=copia.id, bando=o.bando, tipo=o.tipo, nombre=o.nombre, puntos=o.puntos, lat=o.lat, lon=o.lon,
            radio_km=o.radio_km, turnos_requeridos=o.turnos_requeridos, hasta_turno=o.hasta_turno,
            unidad_id=nuevas[o.unidad_id].id if o.unidad_id is not None else None,
            nivel=o.nivel, efecto=o.efecto, indicador=o.indicador, umbral=o.umbral,
        )
        db.add(copias[o.id])
    db.flush()
    for o in originales:  # la cadena de objetivos apunta a las copias
        if o.id in copias and o.padre_id in copias:
            copias[o.id].padre_id = copias[o.padre_id].id
    for pm in db.query(ProblemaMilitar).filter(ProblemaMilitar.escenario_id == esc.id):
        db.add(ProblemaMilitar(escenario_id=copia.id, bando=pm.bando, contenido_json=pm.contenido_json, origen=pm.origen))
    for z in db.query(Zona).filter(Zona.escenario_id == esc.id):  # las de la preparacion, no las de la partida
        if (z.creada_seg or 0) > 0 or (z.unidad_id is not None and z.unidad_id not in nuevas):
            continue
        nueva = Zona(escenario_id=copia.id, bando=z.bando, tipo=z.tipo, nombre=z.nombre, puntos_json=z.puntos_json,
                     armas=z.armas, autor=z.autor, creada_seg=z.creada_seg)
        if z.unidad_id is not None:
            nueva.unidad_id, nueva.ancla_lat, nueva.ancla_lon = nuevas[z.unidad_id].id, nuevas[z.unidad_id].lat, nuevas[z.unidad_id].lon
        db.add(nueva)
    for c in db.query(CampoMinas).filter(CampoMinas.escenario_id == esc.id):
        if (c.creado_seg or 0) > 0:
            continue  # sembrado durante la partida
        db.add(CampoMinas(escenario_id=copia.id, bando=c.bando, lat=c.lat, lon=c.lon, radio_km=c.radio_km,
                          densidad=c.densidad, conocido_por="[]", creado_seg=0.0))
    for a in db.query(Asignacion).filter(Asignacion.escenario_id == esc.id):
        db.add(Asignacion(usuario_id=a.usuario_id, escenario_id=copia.id))
    db.commit()
    db.refresh(copia)
    if copia.ia_azul or copia.ia_rojo:
        adversario.jugar_turno(db, copia)  # como al crear desde una plantilla: el simulador da sus primeras ordenes
        db.commit()
        db.refresh(copia)
    return copia


@router.post("/{escenario_id}/guardar_plantilla")
def guardar_plantilla(payload: schemas.PlantillaGuardarIn, esc: Escenario = Depends(auth.escenario_dep),
                      db: Session = Depends(get_db), _: Usuario = Depends(solo_instructor)):
    """Guarda las unidades ACTUALES del escenario (con sus objetivos, clima e identidad nacional) como una
    plantilla del instructor, en backend/data/plantillas_usuario/<id>.json; queda en GET /api/plantillas."""
    try:
        p = plantillas.guardar_desde_escenario(db, esc, payload.nombre, payload.descripcion,
                                               payload.con_estado, payload.reemplazar)
    except plantillas.PlantillaInvalida as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=f"Ya existe una plantilla con el identificador '{exc}': "
                                                    "cambie el nombre o marque 'reemplazar'") from exc
    return plantillas.plantilla_dict(p)


@router.get("/{escenario_id}/usuarios")
def usuarios_asignados(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                       _: Usuario = Depends(solo_instructor)):
    return {"usuario_ids": [a.usuario_id for a in db.query(Asignacion).filter(Asignacion.escenario_id == esc.id)]}


@router.put("/{escenario_id}/usuarios")
def asignar_usuarios(payload: schemas.AsignacionIn, esc: Escenario = Depends(auth.escenario_dep),
                     db: Session = Depends(get_db), _: Usuario = Depends(solo_instructor)):
    ids = set(payload.usuario_ids)
    validos = {
        u.id for u in db.query(Usuario).filter(Usuario.id.in_(ids), Usuario.rol != "instructor")
    } if ids else set()
    db.query(Asignacion).filter(Asignacion.escenario_id == esc.id).delete()
    for uid in validos:
        db.add(Asignacion(usuario_id=uid, escenario_id=esc.id))
    db.commit()
    return {"usuario_ids": sorted(validos)}


# ---------- informe posterior (AAR) ----------
def _informe_permitido(esc: Escenario, usuario: Usuario) -> None:
    """Instructores y observadores ven el informe siempre; los alumnos, solo al finalizar
    (el informe muestra ambos bandos sin niebla de guerra)."""
    if usuario.rol in ("azul", "rojo") and esc.estado != "finalizado":
        raise HTTPException(status_code=403, detail="El informe estara disponible al finalizar el escenario")


@router.get("/{escenario_id}/aar")
def informe_json(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                 usuario: Usuario = Depends(auth.usuario_actual)):
    _informe_permitido(esc, usuario)
    return aar.construir_informe(db, esc)


@router.get("/{escenario_id}/aar/timeline")
def informe_timeline(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                     usuario: Usuario = Depends(auth.usuario_actual)):
    """Linea de tiempo que cruza la logistica (caidas de combustible/municion) con los combates."""
    _informe_permitido(esc, usuario)
    return timeline.construir_timeline(db, esc)


@router.get("/{escenario_id}/aar/replay")
def informe_replay(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                   usuario: Usuario = Depends(auth.usuario_actual)):
    """Datos para el replay animado del informe: por turno, posiciones de todas las unidades, combates con su
    lugar, novedades publicas y marcador acumulado (mismos permisos que el informe)."""
    _informe_permitido(esc, usuario)
    return aar.construir_replay(db, esc)


@router.get("/{escenario_id}/aar/replay/ahora")
def informe_replay_ahora(desde: float | None = None, esc: Escenario = Depends(auth.escenario_dep),
                         db: Session = Depends(get_db), usuario: Usuario = Depends(auth.usuario_actual)):
    """Repeticion 3D en vivo: posiciones de este momento y combates desde `desde` (mismos permisos que el informe:
    el director y los observadores durante el ejercicio, los alumnos al finalizar)."""
    _informe_permitido(esc, usuario)
    # la repeticion en vivo cuenta como tener el ejercicio abierto: con ella sola, el reloj sigue corriendo
    manager.marcar_presencia(esc.id)
    return aar.replay_ahora(db, esc, desde)


@router.get("/{escenario_id}/aar/comparar/{otro_id}")
def informe_comparar(otro_id: int, esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                     usuario: Usuario = Depends(auth.usuario_actual)):
    """Dos ejercicios lado a lado (por ejemplo, el mismo escenario jugado dos veces): cifras de cada bando y curva
    del marcador. Mismos permisos que el informe, en los dos."""
    otro = auth.escenario_accesible(db, otro_id, usuario)
    _informe_permitido(esc, usuario)
    _informe_permitido(otro, usuario)
    return {"a": aar.comparable(db, esc), "b": aar.comparable(db, otro)}


@router.get("/{escenario_id}/aar/rubrica")
def informe_rubrica(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                    usuario: Usuario = Depends(auth.usuario_actual)):
    """Rubrica de evaluacion por bando y por puesto responsable (ordenes, turnos pasivos, logistica, perdidas,
    objetivos, misiones y observaciones automaticas)."""
    _informe_permitido(esc, usuario)
    return aar.construir_rubrica(db, esc)


@router.get("/{escenario_id}/aar/rubrica.csv")
def informe_rubrica_csv(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                        usuario: Usuario = Depends(auth.usuario_actual)):
    """Evaluacion por alumno de la rubrica, como CSV (mismos permisos que el informe)."""
    _informe_permitido(esc, usuario)
    contenido = informe_html.render_rubrica_csv(aar.construir_rubrica(db, esc))
    return Response(contenido, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="rubrica_alumnos_{esc.id}.csv"'})


@router.get("/{escenario_id}/aar/diapositivas.html", response_class=HTMLResponse)
def informe_diapositivas(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                         usuario: Usuario = Depends(auth.usuario_actual)):
    """Presentacion automatica para la sesion de analisis posterior (una diapositiva por turno, resumen y rubrica)."""
    _informe_permitido(esc, usuario)
    return HTMLResponse(diapositivas_html.render_diapositivas(aar.construir_informe(db, esc), aar.construir_rubrica(db, esc)))


@router.get("/{escenario_id}/aar.html", response_class=HTMLResponse)
def informe_html_(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                  usuario: Usuario = Depends(auth.usuario_actual)):
    _informe_permitido(esc, usuario)
    return HTMLResponse(informe_html.render_html(aar.construir_informe(db, esc), aar.construir_rubrica(db, esc)))


@router.get("/{escenario_id}/aar.csv")
def informe_csv(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                usuario: Usuario = Depends(auth.usuario_actual)):
    _informe_permitido(esc, usuario)
    contenido = informe_html.render_csv(aar.construir_informe(db, esc))
    return Response(contenido, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="combates_{esc.id}.csv"'})


@router.get("/{escenario_id}/aar.docx")
def informe_word(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
                 usuario: Usuario = Depends(auth.usuario_actual)):
    """Informe posterior en Word con el formato institucional de la DIDA (app/informe_docx.py)."""
    from app.engine import disponibilidad

    _informe_permitido(esc, usuario)
    unidades = db.query(Unidad).filter(Unidad.escenario_id == esc.id).all()
    esfuerzo = {b: disponibilidad.resumen(esc, b, unidades) for b in ("azul", "rojo")}
    extra = {}
    for b in ("azul", "rojo"):
        n = naciones.obtener(getattr(esc, f"nacion_{b}", None))
        extra[b] = f"{b.capitalize()} ({n.nombre})" if n is not None else b.capitalize()
    contenido = informe_docx.construir(aar.construir_informe(db, esc), aar.construir_rubrica(db, esc), esfuerzo, extra)
    return Response(contenido, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="Informe_DIDA_ejercicio_{esc.id}.docx"'})


@router.get("/{escenario_id}/exportar")
def exportar(esc: Escenario = Depends(auth.escenario_dep), db: Session = Depends(get_db),
             _: Usuario = Depends(solo_instructor)):
    """Definicion del escenario (unidades y configuracion) mas su informe, como JSON."""
    unidades = [
        {c.name: getattr(u, c.name) for c in Unidad.__table__.columns if c.name not in ("id", "escenario_id")}
        for u in db.query(Unidad).filter(Unidad.escenario_id == esc.id).order_by(Unidad.id)
    ]
    cuerpo = {
        "version": 1,
        "exportado_en": datetime.now(timezone.utc).isoformat(),
        "escenario": {
            "nombre": esc.nombre, "clima": esc.clima, "azar": esc.azar, "semilla": esc.semilla,
            "auto_resolver": esc.auto_resolver, "limite_decision_seg": esc.limite_decision_seg,
            "nacion_azul": esc.nacion_azul, "nacion_rojo": esc.nacion_rojo,
            "perfil_rojo": esc.perfil_rojo, "nombre_rojo": esc.nombre_rojo,
            "conduccion_azul": esc.conduccion_azul, "conduccion_rojo": esc.conduccion_rojo,
            "calendario": esc.calendario,
        },
        "problema_militar": {
            pm.bando: json.loads(pm.contenido_json)
            for pm in db.query(ProblemaMilitar).filter(ProblemaMilitar.escenario_id == esc.id)
        },
        "documentos_tiem": [
            {"bando": d.bando, "tipo": d.tipo, "estado": d.estado, "observaciones": d.observaciones,
             "editado_por": d.editado_por, "presentado_turno": d.presentado_turno, "revisado_turno": d.revisado_turno,
             "contenido": json.loads(d.contenido_json)}
            for d in db.query(DocumentoTiem).filter(DocumentoTiem.escenario_id == esc.id).order_by(DocumentoTiem.id)
        ],
        "unidades": unidades,
        "objetivos": [
            {c.name: getattr(o, c.name) for c in Objetivo.__table__.columns if c.name not in ("id", "escenario_id")}
            for o in db.query(Objetivo).filter(Objetivo.escenario_id == esc.id).order_by(Objetivo.id)
        ],
        "informe": aar.construir_informe(db, esc),
        "timeline": timeline.construir_timeline(db, esc),
        "rubrica": aar.construir_rubrica(db, esc),
    }
    return JSONResponse(cuerpo, headers={"Content-Disposition": f'attachment; filename="escenario_{esc.id}.json"'})
