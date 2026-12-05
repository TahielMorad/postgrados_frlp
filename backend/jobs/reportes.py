"""Notificaciones automáticas a la conducción (RF-REP-003).

Triggers:
- Docente sin cargar asistencia en más de 2 semanas lectivas.
- Fecha límite de actas a menos de 48 hs con notas sin cargar.
"""
from datetime import timedelta

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from jobs.docente import seminarios_con_actas_pendientes
from models.clase import Clase
from models.seminario import Seminario
from services import email_service
from utils import hoy

DIAS_SIN_ASISTENCIA = 14  # 2 semanas lectivas


def seminarios_sin_asistencia(db: Session) -> list[Seminario]:
    hoy_ = hoy()
    limite = hoy_ - timedelta(days=DIAS_SIN_ASISTENCIA)
    en_curso = (
        db.query(Seminario)
        .filter(
            Seminario.fecha_inicio.isnot(None),
            Seminario.fecha_inicio <= limite,
            or_(Seminario.fecha_fin.is_(None), Seminario.fecha_fin >= hoy_),
        )
        .all()
    )
    atrasados = []
    for s in en_curso:
        # Solo cuentan las clases ya dictadas: una clase con fecha futura no es asistencia cargada.
        ultima = (
            db.query(func.max(Clase.fecha))
            .filter(Clase.seminario_id == s.id, Clase.fecha <= hoy_)
            .scalar()
        )
        if (ultima or s.fecha_inicio) < limite:
            atrasados.append(s)
    return atrasados


def notificar_asistencia_atrasada(db: Session) -> dict:
    semana = hoy().isocalendar()
    enviados = 0
    for s in seminarios_sin_asistencia(db):
        referencia = f"{s.id}:{semana.year}-W{semana.week}"
        if email_service.ya_notificado(db, "ASISTENCIA_ATRASADA", referencia):
            continue
        docente = s.docente.nombre if s.docente else "sin docente asignado"
        cuerpo = (
            f"El seminario '{s.nombre}' ({docente}) no registra asistencia hace más de "
            f"{DIAS_SIN_ASISTENCIA // 7} semanas."
        )
        email_service.notificar_coordinadores(
            db,
            f"Asistencia sin cargar: {s.nombre}",
            cuerpo,
            "ASISTENCIA_ATRASADA",
            referencia,
            tras_commit=True,
        )
        if s.docente:
            email_service.enviar_tras_commit(
                db,
                s.docente.email,
                f"Asistencia pendiente en {s.nombre}",
                f"Hola {s.docente.nombre}:\n\n{cuerpo} Por favor, registrá las clases dictadas.",
                "ASISTENCIA_ATRASADA_DOCENTE",
                referencia,
            )
        enviados += 1
    return {"seminariosAtrasados": enviados}


def notificar_actas_a_coordinacion(db: Session) -> dict:
    referencia_dia = hoy().isoformat()
    enviados = 0
    # RF-REP-003: "fecha límite de actas a <48hs" (estricto, a diferencia del <= de RF-DOC-004).
    for s, pendientes in seminarios_con_actas_pendientes(db, incluir_48hs=False):
        referencia = f"{s.id}:{referencia_dia}"
        if email_service.ya_notificado(db, "ACTAS_PROXIMAS", referencia):
            continue
        email_service.notificar_coordinadores(
            db,
            f"Actas próximas a vencer: {s.nombre}",
            f"El seminario '{s.nombre}' tiene {pendientes} notas sin cargar y su fecha límite "
            f"de actas es {s.fecha_limite_actas.strftime('%d/%m/%Y')}.",
            "ACTAS_PROXIMAS",
            referencia,
            tras_commit=True,
        )
        enviados += 1
    return {"actasProximas": enviados}


JOBS = {
    "notificar_asistencia_atrasada": notificar_asistencia_atrasada,
    "notificar_actas_a_coordinacion": notificar_actas_a_coordinacion,
}
