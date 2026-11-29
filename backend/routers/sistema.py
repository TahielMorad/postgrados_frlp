"""Operación del sistema (coordinación): ejecutar tareas programadas a mano,
ver los emails enviados y probar la configuración de email."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from deps import require_roles
from jobs import JOBS
from models.enums import Rol
from models.notificacion import Notificacion
from models.usuario import Usuario
from services import email_service
from services.scheduler import ejecutar_job

router = APIRouter(prefix="/sistema", tags=["Sistema"])

coordinacion = require_roles(Rol.COORDINADOR.value)


@router.get("/jobs")
def listar_jobs(_: Usuario = Depends(coordinacion)):
    return [{"nombre": n, "descripcion": (f.__doc__ or "").strip()} for n, f in JOBS.items()]


@router.post("/jobs/{nombre}/run")
def correr_job(nombre: str, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    if nombre not in JOBS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No existe la tarea '{nombre}'.")
    return {"tarea": nombre, "resultado": ejecutar_job(nombre, db)}


@router.get("/notificaciones")
def notificaciones(
    limite: int = Query(50, ge=1, le=500), db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)
):
    filas = db.query(Notificacion).order_by(Notificacion.created_at.desc()).limit(limite).all()
    return [
        {
            "id": n.id,
            "tipo": n.tipo,
            "destinatario": n.destinatario,
            "asunto": n.asunto,
            "cuerpo": n.cuerpo,
            "estado": n.estado,
            "fecha": n.created_at.isoformat() if n.created_at else None,
        }
        for n in filas
    ]


class EmailPruebaRequest(BaseModel):
    destinatario: EmailStr | None = None


@router.get("/email")
def configuracion_email(_: Usuario = Depends(coordinacion)):
    """Configuración de envío vigente (sin secretos)."""
    return {
        "backend": settings.EMAIL_BACKEND,
        "servidor": f"{settings.SMTP_HOST}:{settings.SMTP_PORT}",
        "remitente": settings.SMTP_FROM,
        "tls": settings.SMTP_TLS,
        "autenticado": bool(settings.SMTP_USER),
    }


@router.post("/email-prueba")
def email_prueba(
    body: EmailPruebaRequest, db: Session = Depends(get_db), usuario: Usuario = Depends(coordinacion)
):
    """Envía un email de prueba (por defecto, al coordinador que lo pide)."""
    destinatario = body.destinatario or usuario.email
    notificacion = email_service.enviar_prueba(db, destinatario)
    db.commit()
    return {"destinatario": destinatario, "estado": notificacion.estado}
