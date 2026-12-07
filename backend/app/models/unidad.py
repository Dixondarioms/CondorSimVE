from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text, true
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Unidad(Base):
    __tablename__ = "unidades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    escenario_id: Mapped[int] = mapped_column(ForeignKey("escenarios.id"))

    nombre: Mapped[str] = mapped_column(String(120))
    # bando: "azul" (propio) | "rojo" (oponente)
    bando: Mapped[str] = mapped_column(String(10))
    # tipo: "terrestre" | "aerea" | "naval" | "base"
    tipo: Mapped[str] = mapped_column(String(20))
    # clase: ver engine/catalogo.py (infanteria, caza, fragata, deposito, ...)
    clase: Mapped[str] = mapped_column(String(30), default="")
    echelon: Mapped[str] = mapped_column(String(40), default="")
    # modelo de aeronave (ver engine/catalogo.py: f16, su30) y aeronaves que forman el grupo aereo
    modelo: Mapped[str] = mapped_column(String(30), default="")
    aeronaves: Mapped[int] = mapped_column(Integer, default=1)

    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)

    fuerza: Mapped[float] = mapped_column(Float, default=100.0)
    velocidad_kmh: Mapped[float] = mapped_column(Float, default=30.0)
    alcance_km: Mapped[float] = mapped_column(Float, default=10.0)
    # radio en el que la unidad detecta unidades enemigas (niebla de guerra)
    deteccion_km: Mapped[float] = mapped_column(Float, default=8.0)

    # logistica: porcentaje de combustible y municion, y distancia con tanque lleno
    combustible: Mapped[float] = mapped_column(Float, default=100.0)
    municion: Mapped[float] = mapped_column(Float, default=100.0)
    autonomia_km: Mapped[float] = mapped_column(Float, default=300.0)

    # suministros que lleva un convoy (%), y contadores de fidelidad de plataforma
    carga: Mapped[float] = mapped_column(Float, default=0.0)
    recarga_restante: Mapped[int] = mapped_column(Integer, default=0)  # turnos sin poder disparar
    despliegue_restante: Mapped[int] = mapped_column(Integer, default=0)  # turnos quieta para poder disparar

    # ciclo de vuelo: aeronave estacionada en una base (con turnos de espera para reabastecer y rearmar) y
    # mision persistente ("patrulla" sobre un punto)
    en_tierra: Mapped[bool] = mapped_column(Boolean, default=False)
    base_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    espera_restante: Mapped[int] = mapped_column(Integer, default=0)
    mision: Mapped[str] = mapped_column(String(20), default="")
    mision_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    mision_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    # misil de crucero en vuelo: unidad a la que se dirige (mision "impacto"; mision_lat/lon = ultimo punto conocido)
    blanco_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # bases aereas y portaaviones: daño por partes (0-100 %) y refugios reforzados (ver engine/bases.py)
    dano_pista: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    dano_plataforma: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    dano_combustible: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    # a bordo de un buque de desembarco o un helicoptero de transporte (ver engine/transporte.py)
    transporte_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    refugios: Mapped[int] = mapped_column(
        Integer, server_default="0",
        default=lambda ctx: 4 if ctx.get_current_parameters().get("clase") == "base_aerea" else 0,
    )

    # sensores y defensa aerea: radar emitiendo (control de emisiones) y fuego automatico de la antiaerea
    emitiendo: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    fuego_libre: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # sistemas de defensa aerea (engine/defensa_aerea.py): misiles listos de cada arma (JSON; None = lanzadores
    # llenos) y arma que fijo el operador (None = automatica)
    cargas_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # camino que recorrio en el ultimo turno ([[lat, lon], ...]; por la carretera si su ruta la seguia)
    recorrido_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    arma_elegida: Mapped[str | None] = mapped_column(String(30), nullable=True)
    # aeronaves: carga de armamento real ({"nombre", "por_aeronave", "quedan"}; engine/armas.py). None = municion en %
    armamento_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # bases aereas y buques que operan aeronaves: existencias de armas por codigo de la OTA (engine/armas.py)
    existencias_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # buques y unidades de tierra: % de daño de sensores, armas, propulsion y comunicaciones (engine/sistemas.py)
    sistemas_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # submarinos: "periscopica" (por defecto) | "profunda" (engine/asw.py)
    profundidad: Mapped[str | None] = mapped_column(String(12), nullable=True)

    # bases aereas: largo de la pista fijado por el instructor (None = el del plano del aerodromo o el por defecto)
    pista_m: Mapped[float | None] = mapped_column(Float, nullable=True)

    @property
    def pista_largo_m(self) -> float | None:
        from app.engine import plataformas

        return plataformas.largo_pista(self)

    @property
    def pista_util_m(self) -> float | None:
        from app.engine import plataformas

        return plataformas.pista_util(self)

    @property
    def recorrido(self) -> list | None:
        import json

        try:
            return json.loads(self.recorrido_json) if self.recorrido_json else None
        except ValueError:
            return None

    @property
    def sistema_da(self) -> dict | None:
        from app.engine import defensa_aerea

        return defensa_aerea.estado_dict(self)
    # aeronaves: perfil de vuelo "alto" | "medio" | "rasante" (None = el de su clase; ver engine/relieve.py)
    perfil_vuelo: Mapped[str | None] = mapped_column(String(10), nullable=True)

    @property
    def perfil_actual(self) -> str | None:
        """Perfil de vuelo efectivo (el elegido o el de su clase); None si no es una aeronave."""
        from app.engine import relieve

        return relieve.perfil_de(self)

    @property
    def velocidad_actual(self) -> str | None:
        """Velocidad elegida (aeronaves y buques); None si la unidad no la elige."""
        from app.engine import movimiento

        return movimiento.modo_velocidad(self)

    @property
    def perfiles_permitidos(self) -> list[str]:
        from app.engine import relieve

        return list(relieve.perfiles_permitidos(self))
    # bases: existencias de combustible y municion (puntos: 100 = llenar una unidad; ver engine/logistica.py)
    stock_combustible: Mapped[float] = mapped_column(Float, default=1000.0, server_default="1000")
    stock_municion: Mapped[float] = mapped_column(Float, default=1000.0, server_default="1000")
    # clases de abastecimiento (engine/abastecimiento.py): % de I, II, VI, VIII y IX que lleva la unidad, existencias
    # de las clases que no son III ni V en las bases y mezcla de clases que carga un convoy (la fija la A-4)
    clases_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    existencias_clases_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    mezcla_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # personal: dotacion inicial fijada por el instructor (None = la de engine/personal.py)
    personal: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # puentes: radio del tramo que corta su destruccion (None = el de engine/infraestructura.py)
    radio_km: Mapped[float | None] = mapped_column(Float, nullable=True)

    @property
    def personal_inicial(self) -> int:
        from app.engine import personal

        return personal.inicial(self)

    @property
    def personal_actual(self) -> int:
        from app.engine import personal

        return personal.actual(self)

    # codigo de simbolo (SIDC) para milsymbol.js
    sidc: Mapped[str] = mapped_column(String(20), default="")

    # tiempo real (engine/tiempo_real.py): waypoints que le faltan recorrer, orden que esta cumpliendo, rumbo (grados)
    # y segundos simulados en que termina la espera en tierra (rearme) y en que puede volver a disparar
    ruta_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    orden_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rumbo: Mapped[float | None] = mapped_column(Float, nullable=True)
    espera_hasta: Mapped[float | None] = mapped_column(Float, nullable=True)
    # apresto de una aeronave en tierra (engine/aeronaves.py): minutos de alerta (5, 15, 30, 60; 0 = en mantenimiento;
    # None = el de siempre) y segundos simulados en que despega la que ya recibio una orden de vuelo
    apresto_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # velocidad elegida de aeronaves y buques: "economica" | "crucero" | "maxima" (None = crucero; engine/movimiento.py)
    velocidad_modo: Mapped[str | None] = mapped_column(String(10), nullable=True)
    # bengalas y chaff de una aeronave o señuelos de un buque que le quedan (None = llenas; engine/contramedidas.py)
    contramedidas: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # IFF de una aeronave (engine/iff.py): encendido por defecto
    iff: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # componente de la FANB (engine/componentes.py): "ejercito" | "armada" | "aviacion" | "gnb" | "milicia";
    # vacio = el que corresponde a su clase
    componente: Mapped[str] = mapped_column(String(20), default="", server_default="")
    despega_hasta: Mapped[float | None] = mapped_column(Float, nullable=True)
    recarga_hasta: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Cóndor: doctrina propia de la unidad (lo que no fija, lo hereda de su bando; engine/doctrina.py)
    doctrina_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # mantenimiento de las aeronaves (engine/mantenimiento.py, con «Disponibilidad y fallas»): horas de vuelo del grupo
    # desde su ultima inspeccion; en mantenimiento hasta (segundos simulados; -1 = en la cola del taller) y por que
    # ("falla" | "inspeccion"); en una base, las aeronaves que estan en su taller (lista JSON)
    horas_vuelo: Mapped[float] = mapped_column(Float, default=0.0, server_default="0")
    mant_hasta: Mapped[float | None] = mapped_column(Float, nullable=True)
    mant_motivo: Mapped[str | None] = mapped_column(String(12), nullable=True)
    taller_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def doctrina(self) -> dict:
        """Lo que la unidad fija de su doctrina (lo demas lo hereda de su bando)."""
        from app.engine import doctrina

        return doctrina.propia(self)

    @property
    def clases(self) -> dict | None:
        """% de las clases de abastecimiento que lleva (engine/abastecimiento.py)."""
        from app.engine import abastecimiento

        return abastecimiento.publico_unidad(self)

    @property
    def existencias_clases(self) -> dict | None:
        from app.engine import abastecimiento, catalogo

        return abastecimiento.publico_base(self) if catalogo.obtener(self.clase, self.tipo).stock_max else None

    @property
    def mezcla(self) -> dict | None:
        from app.engine import abastecimiento, catalogo

        return abastecimiento.porcentajes(abastecimiento.mezcla(self)) if catalogo.obtener(self.clase, self.tipo).carga_max else None

    @property
    def ruta(self) -> list:
        import json

        try:
            return json.loads(self.ruta_json) if self.ruta_json else []
        except ValueError:
            return []

    # estado: "activa" | "destruida" | "replegada"
    estado: Mapped[str] = mapped_column(String(20), default="activa")
