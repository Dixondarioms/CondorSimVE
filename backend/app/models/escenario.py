import secrets
from datetime import datetime, timezone

from sqlalchemy import false, true, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _ahora() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Escenario(Base):
    __tablename__ = "escenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    turno_actual: Mapped[int] = mapped_column(Integer, default=1)
    # fase: "decision" (los alumnos emiten ordenes) | "resolucion" (el motor resuelve)
    fase: Mapped[str] = mapped_column(String(20), default="decision")
    # estado: "activo" | "pausado" | "finalizado"
    estado: Mapped[str] = mapped_column(String(20), default="pausado")
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=_ahora)

    # clima: "despejado" | "nublado" | "lluvia" | "tormenta"
    clima: Mapped[str] = mapped_column(String(20), default="despejado")
    # azar: los combates incluyen variacion aleatoria reproducible (semilla + turno + unidades)
    azar: Mapped[bool] = mapped_column(Boolean, default=False)
    semilla: Mapped[int] = mapped_column(Integer, default=lambda: secrets.randbelow(2**31))

    # mecanica de turnos
    auto_resolver: Mapped[bool] = mapped_column(Boolean, default=False)
    limite_decision_seg: Mapped[int | None] = mapped_column(Integer, nullable=True)
    decision_termina_en: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    listo_azul: Mapped[bool] = mapped_column(Boolean, default=False)
    listo_rojo: Mapped[bool] = mapped_column(Boolean, default=False)

    archivado: Mapped[bool] = mapped_column(Boolean, default=False)

    # comunicaciones simuladas (chat): demora base, variacion y probabilidad de perdida por interferencia
    com_latencia_ms: Mapped[int] = mapped_column(Integer, default=0)
    com_jitter_ms: Mapped[int] = mapped_column(Integer, default=0)
    com_perdida_pct: Mapped[int] = mapped_column(Integer, default=0)
    # % de ordenes que no llegan a tiempo y se cumplen el turno siguiente (+40 dentro de una interferencia enemiga)
    com_ordenes_pct: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    # hora simulada del turno 1, en minutos desde medianoche (cada turno dura 1 h)
    hora_inicio_min: Mapped[int] = mapped_column(Integer, default=360)
    # tiempo real (engine/tiempo_real.py): segundos simulados desde el inicio del ejercicio (el turno es la hora en
    # curso: turno_actual = sim_segundos // 3600 + 1) y cuantos segundos simulados pasan por cada segundo real
    sim_segundos: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    # pausa automatica (engine/tiempo_real.py): causas que detienen el reloj {"contacto": true, ...} y la ultima que lo
    # detuvo (se borra al reanudar)
    pausa_auto_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    pausa_motivo: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # doctrina y reglas de enfrentamiento de cada bando {"azul": {...}, "rojo": {...}} (engine/doctrina.py)
    doctrina_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    velocidad: Mapped[int] = mapped_column(Integer, default=60, server_default="60")
    # trafico civil que genero el director: cantidades, zona y aerovias (engine/trafico.py)
    trafico_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # eventos automaticos del director: reglas disparador -> acciones y puntos otorgados (engine/eventos_auto.py)
    eventos_auto_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # interruptores del motor (herramientas de direccion): niebla de guerra, consumo/reabastecimiento, efectos del
    # clima y fuego automatico (patrullas y antiaerea). Apagarlos simplifica el ejercicio para fines didacticos.
    niebla: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    logistica: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    efectos_clima: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    fuego_automatico: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # imagen comun por enlace de datos (engine/enlace.py): solo comparte lo que ve una unidad conectada a la red
    enlace_datos: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # ejercicio de practica: el alumno maneja el reloj (pone en marcha, detiene, cambia la velocidad), como en el Tutorial
    practica: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # reproduccion historica (engine/historicas.py): ficha de la operacion real {fecha, resumen, resultado_real,
    # fuentes, incertidumbres}. Con ella, nadie da ordenes: ambos bandos siguen la cronologia (eventos automaticos)
    historia_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # ciberdefensa (engine/ciber.py): posturas, ataques lanzados y efectos vigentes de cada bando
    ciber_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # tipo de operacion de la FANB (engine/operaciones.py) y cambios de la Comandancia en Jefe al plan de sus componentes
    tipo_operacion: Mapped[str] = mapped_column(String(30), default="", server_default="")
    plan_operacion_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # estado del mar (engine/mar.py): calmo | moderado | grueso | muy_grueso
    estado_mar: Mapped[str] = mapped_column(String(12), default="calmo", server_default="calmo")
    # fuego amigo e IFF (engine/iff.py): la defensa aerea propia con armas libres tira a las aeronaves con el IFF apagado
    fuego_amigo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # adversario automatico: el simulador da las ordenes de ese bando al abrirse cada turno (ver app/adversario.py)
    ia_azul: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    ia_rojo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # prudente | normal | agresiva: cuanto riesgo toma el adversario automatico (ver app/adversario.py)
    ia_nivel: Mapped[str] = mapped_column(String(10), default="normal", server_default="normal")
    # ciclo de dia y noche: de noche se detecta menos a simple vista (ver engine/clima.py, periodo_del_dia)
    dia_noche: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # disponibilidad y fallas de las aeronaves (engine/disponibilidad.py), plantilla de personal de cada bando
    # (engine/toe.py: cobertura, reservas activas, milicianos, tripulaciones por aeronave) y esfuerzo aereo
    fallas: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    personal_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    derribados_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # engine/rescate.py
    inteligencia_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # engine/inteligencia.py
    transmisiones_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # engine/transmisiones.py
    apresto_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # engine/apresto.py (grado y PCAO)
    esfuerzo_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # identidad nacional de cada bando (ver engine/naciones.py); "" = sin especificar (se muestra "Azul"/"Rojo")
    nacion_azul: Mapped[str] = mapped_column(String(20), default="venezuela")
    nacion_rojo: Mapped[str] = mapped_column(String(20), default="")
    # perfil del adversario (engine/perfil_adversario.py): estado_real | imaginario | no_estatal ("" = sin definir)
    # y el nombre del pais imaginario o del actor no estatal
    perfil_rojo: Mapped[str] = mapped_column(String(12), default="", server_default="")
    nombre_rojo: Mapped[str] = mapped_column(String(80), default="", server_default="")

    # quien conduce cada bando (a eleccion del instructor): "alumnos" | "instructor"; el adversario automatico se
    # enciende aparte con ia_azul / ia_rojo y tiene prioridad (ver la propiedad `conduccion`)
    conduce_azul: Mapped[str] = mapped_column(String(12), default="alumnos", server_default="alumnos")
    conduce_rojo: Mapped[str] = mapped_column(String(12), default="alumnos", server_default="alumnos")

    # calendario de la operacion (TIEM, ver engine/calendario.py): fecha del turno 1 ("AAAA-MM-DD"), turno en que
    # cae la hora H (el dia D es la fecha de ese turno), ultimo turno previsto y fases de la operacion
    # [{"nombre", "desde", "hasta"}] en turnos. Todo opcional: sin fecha no se muestra el calendario.
    fecha_inicio: Mapped[str | None] = mapped_column(String(10), nullable=True)
    turno_h: Mapped[int | None] = mapped_column(Integer, nullable=True)
    turno_final: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fases_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # juego de guerra (TIEM): esta es la copia de ensayo de una F/A del escenario `ensayo_de`, para el bando
    # `ensayo_bando`, creada en el turno `ensayo_desde` (ver app/ensayos.py)
    ensayo_de: Mapped[int | None] = mapped_column(ForeignKey("escenarios.id"), nullable=True)
    ensayo_bando: Mapped[str | None] = mapped_column(String(10), nullable=True)
    ensayo_fa: Mapped[str] = mapped_column(String(300), default="", server_default="")
    ensayo_desde: Mapped[int | None] = mapped_column(Integer, nullable=True)

    @property
    def trafico(self) -> dict | None:
        """Trafico civil pedido por el director (engine/trafico.py)."""
        from app.engine.trafico import zona_publica  # importacion tardia

        return zona_publica(self)

    @property
    def historica(self) -> bool:
        """Reproduccion de una operacion real: los bandos siguen la cronologia y nadie da ordenes."""
        return bool(self.historia_json)

    @property
    def historia(self) -> dict | None:
        import json

        try:
            return json.loads(self.historia_json) if self.historia_json else None
        except ValueError:
            return None

    @property
    def pausa_auto(self) -> dict:
        """Causas de pausa automatica activas (engine/tiempo_real.py, CAUSAS_PAUSA)."""
        from app.engine.tiempo_real import pausa_auto  # importacion tardia: el motor importa los modelos

        return pausa_auto(self)

    def conduccion(self, bando: str) -> str:
        """alumnos | instructor | ia: quien da las ordenes de ese bando."""
        if getattr(self, f"ia_{bando}", False):
            return "ia"
        return "instructor" if getattr(self, f"conduce_{bando}", "") == "instructor" else "alumnos"

    @property
    def personal(self) -> dict:
        """Configuracion de personal de cada bando (engine/toe.py)."""
        from app.engine import toe

        return {b: toe.config(self, b) for b in ("azul", "rojo")}

    @property
    def apresto(self) -> dict:
        """Grado de Apresto Operacional y PCAO de cada bando (engine/apresto.py)."""
        from app.engine import apresto

        return {b: apresto.config(self, b) for b in ("azul", "rojo")}

    @property
    def inteligencia(self) -> dict:
        """Satelites de cada bando (engine/inteligencia.py)."""
        from app.engine import inteligencia

        return {b: inteligencia.config(self, b) for b in ("azul", "rojo")}

    @property
    def periodo(self) -> str:
        """dia | crepusculo | noche del turno en curso ("dia" si el ciclo de dia y noche esta apagado)."""
        from app.engine.clima import periodo_de  # importacion tardia: el motor importa los modelos

        return periodo_de(self)

    @property
    def conduccion_azul(self) -> str:
        return self.conduccion("azul")

    @property
    def conduccion_rojo(self) -> str:
        return self.conduccion("rojo")

    @property
    def calendario(self) -> dict | None:
        """Dia D, hora H, fases y referencia del turno en curso (ver engine/calendario.py); None si no hay."""
        from app.engine.calendario import resumen  # importacion tardia: el motor importa los modelos

        return resumen(self)
