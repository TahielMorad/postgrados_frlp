"""Tareas diarias del módulo Graduación (RF-GRAD-002)."""
from sqlalchemy.orm import Session

from services import semaforo_service


def recalcular_semaforo(db: Session) -> dict:
    return semaforo_service.recalcular_todos(db)


JOBS = {"recalcular_semaforo": recalcular_semaforo}
