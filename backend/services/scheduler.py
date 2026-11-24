"""Tareas programadas diarias.

Cada módulo registra sus tareas en `jobs/<modulo>.py` (diccionario JOBS);
este archivo no necesita cambios para agregar una tarea nueva.
"""
import logging
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from config import settings
from database import SessionLocal
from jobs import JOBS

logger = logging.getLogger("scheduler")


def ejecutar_job(nombre: str, db: Session | None = None) -> dict[str, Any]:
    """Ejecuta una tarea por nombre. Si no recibe sesión, abre y cierra una."""
    if nombre not in JOBS:
        raise KeyError(nombre)
    propia = db is None
    sesion = db or SessionLocal()
    try:
        resultado = JOBS[nombre](sesion)
        sesion.commit()
        logger.info("Tarea %s ejecutada: %s", nombre, resultado)
        return resultado
    except Exception:
        sesion.rollback()
        logger.exception("Falló la tarea %s", nombre)
        raise
    finally:
        if propia:
            sesion.close()


def iniciar_scheduler() -> BackgroundScheduler | None:
    if not settings.SCHEDULER_ENABLED:
        logger.info("Scheduler deshabilitado (SCHEDULER_ENABLED=false).")
        return None
    scheduler = BackgroundScheduler(timezone="America/Argentina/Buenos_Aires")
    for indice, nombre in enumerate(JOBS):
        scheduler.add_job(
            ejecutar_job,
            "cron",
            hour=settings.SCHEDULER_HORA,
            minute=indice * 5,
            args=[nombre],
            id=nombre,
            replace_existing=True,
            misfire_grace_time=3600,
        )
    scheduler.start()
    logger.info("Scheduler iniciado con %d tareas diarias.", len(JOBS))
    return scheduler
