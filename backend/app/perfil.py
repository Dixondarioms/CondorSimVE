"""Perfil de la instalacion: «entrenamiento» (el Cóndor de siempre, para el aula) u «operaciones» (CondorVeOperaciones:
planificacion y prueba de planes para la operacion real, sin lo de aula).

Se elige con CONDOR_PERFIL y el nombre con CONDOR_NOMBRE, en el entorno o en backend/perfil.env (lo trae el repositorio
de CondorVeOperaciones; el del Cóndor no lo tiene). El motor es el mismo: el perfil solo cambia la pagina de inicio
(nombre, textos y la clase «perfil-operaciones», que oculta con CSS lo marcado «solo-aula»).
"""

import os

from app import db  # noqa: F401 - carga backend/.env y backend/perfil.env en el entorno


def operaciones() -> bool:
    return os.environ.get("CONDOR_PERFIL", "").strip().lower() == "operaciones"


def nombre() -> str:
    return (os.environ.get("CONDOR_NOMBRE") or "").strip() or ("CondorVeOperaciones" if operaciones() else "Cóndor")


def descripcion() -> str:
    return ("Planificación y prueba de planes de operaciones" if operaciones()
            else "Simulador de entrenamiento táctico y estratégico en tiempo real")


def reemplazos() -> list[tuple[str, str]]:
    """Cambios de la pagina de inicio en el perfil de operaciones (si un texto ya no esta, se omite)."""
    nombre_, desc = nombre(), descripcion()
    return [
        ('<html lang="es">', '<html lang="es" class="perfil-operaciones">'),
        ("<title>Cóndor · Simulador de entrenamiento táctico y estratégico en tiempo real</title>",
         f"<title>{nombre_} · {desc}</title>"),
        ("<h2>CÓNDOR</h2>", f"<h2>{nombre_.upper()}</h2>"),
        (("Simulador de entrenamiento táctico y estratégico en tiempo real. Ingrese con su cuenta; si no tiene una, "
          "solicítela y el instructor la aprobará."),
         f"{desc}. Ingrese con su cuenta; si no tiene una, solicítela y el director la aprobará."),
        ('<h1 title="Cóndor · Simulador de entrenamiento táctico y estratégico en tiempo real">CÓNDOR - SIMULADOR EN TIEMPO REAL</h1>',
         f'<h1 title="{nombre_} · {desc}">{nombre_.upper()} - PLANIFICACIÓN DE OPERACIONES</h1>'),
        ("Alumno · bando azul", "Estado Mayor · bando azul"), ("Alumno · bando rojo", "Estado Mayor · bando rojo"),
        ("Alumno Azul", "Estado Mayor Azul"), ("Alumno Rojo", "Estado Mayor Rojo"),
        ("Grupo de alumnos", "El Estado Mayor del bando"),
        ("<h3 id=\"ayuda-titulo\">Ayuda del Cóndor</h3>", f"<h3 id=\"ayuda-titulo\">Ayuda de {nombre_}</h3>"),
    ]


def pagina_inicio(html: str) -> str:
    if not operaciones():
        return html
    for viejo, nuevo in reemplazos():
        html = html.replace(viejo, nuevo)
    return html


def publico() -> dict:
    return {"perfil": "operaciones" if operaciones() else "entrenamiento", "nombre": nombre(), "descripcion": descripcion()}
