"""Tareas diarias del módulo Docente (RF-DOC-004)."""
from datetime import timedelta

from sqlalchemy.orm import Session

from config import settings
from models.inscripcion_seminario import InscripcionSeminario
from models.seminario import Seminario
from services import email_service
from utils import hoy

HORAS_ANTICIPACION = 48


def seminarios_con_actas_pendientes(db: Session) -> list[tuple[Seminario, int]]:
    """Seminarios cuya fecha límite de actas está a <= 48 hs y tienen notas sin cargar."""
    hoy_ = hoy()
    limite = hoy_ + timedelta(hours=HORAS_ANTICIPACION)
    seminarios = (
        db.query(Seminario)
        .filter(
            Seminario.fecha_limite_actas.isnot(None),
            Seminario.fecha_limite_actas >= hoy_,
            Seminario.fecha_limite_actas <= limite,
        )
        .all()
    )
    resultado = []
    for s in seminarios:
        pendientes = (
            db.query(InscripcionSeminario.id)
            .filter(InscripcionSeminario.seminario_id == s.id, InscripcionSeminario.nota.is_(None))
            .count()
        )
        if pendientes:
            resultado.append((s, pendientes))
    return resultado


def recordar_actas(db: Session) -> dict:
    """Email diario al docente hasta que complete las notas."""
    enviados = 0
    for seminario, pendientes in seminarios_con_actas_pendientes(db):
        if not seminario.docente:
            continue
        referencia = f"{seminario.id}:{hoy().isoformat()}"
        if email_service.ya_notificado(db, "RECORDATORIO_ACTAS", referencia):
            continue
        email_service.enviar_email(
            db,
            seminario.docente.email,
            f"Recordatorio: notas pendientes en {seminario.nombre}",
            f"Hola {seminario.docente.nombre}:\n\nFaltan cargar {pendientes} notas del seminario "
            f"'{seminario.nombre}'. La fecha límite de actas es "
            f"{seminario.fecha_limite_actas.strftime('%d/%m/%Y')}.\n\n"
            f"Cargalas desde: {settings.FRONTEND_URL}/docente/{seminario.token_acceso}",
            tipo="RECORDATORIO_ACTAS",
            referencia=referencia,
        )
        enviados += 1
    return {"recordatorios": enviados}


JOBS = {"recordar_actas": recordar_actas}
