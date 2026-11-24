"""Registro de tareas diarias. Cada módulo expone su diccionario JOBS
(nombre -> función(db) -> dict) en su propio archivo."""
from typing import Any, Callable

from sqlalchemy.orm import Session

from jobs import core, docente, graduacion, reportes

JOBS: dict[str, Callable[[Session], dict[str, Any]]] = {
    **core.JOBS,
    **docente.JOBS,
    **graduacion.JOBS,
    **reportes.JOBS,
}
