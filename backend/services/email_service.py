"""Envío de emails (A-004: SMTP institucional).

EMAIL_BACKEND=console (desarrollo) solo loguea el mensaje; EMAIL_BACKEND=smtp
lo envía por SMTP. En ambos casos queda registrado en la tabla
`notificaciones`, que además sirve para no repetir recordatorios.
"""
import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session

from config import settings
from models.enums import Rol
from models.notificacion import Notificacion
from models.usuario import Usuario

logger = logging.getLogger("email")


def _enviar_smtp(destinatario: str, asunto: str, cuerpo: str) -> None:
    mensaje = EmailMessage()
    mensaje["From"] = settings.SMTP_FROM
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto
    mensaje.set_content(cuerpo)
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
        if settings.SMTP_TLS:
            smtp.starttls()
        if settings.SMTP_USER:
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        smtp.send_message(mensaje)


def enviar_email(
    db: Session,
    destinatario: str,
    asunto: str,
    cuerpo: str,
    tipo: str,
    referencia: str | None = None,
) -> Notificacion:
    """Envía un email y lo registra. Nunca lanza: un fallo de SMTP no debe
    romper la operación de negocio que lo disparó."""
    estado = "ENVIADO"
    if settings.EMAIL_BACKEND.lower() == "smtp":
        try:
            _enviar_smtp(destinatario, asunto, cuerpo)
        except Exception:  # noqa: BLE001
            logger.exception("No se pudo enviar el email a %s", destinatario)
            estado = "ERROR"
    else:
        estado = "CONSOLA"
        logger.info("[EMAIL] Para: %s | Asunto: %s\n%s", destinatario, asunto, cuerpo)

    notificacion = Notificacion(
        tipo=tipo,
        destinatario=destinatario,
        asunto=asunto,
        cuerpo=cuerpo,
        referencia=referencia,
        estado=estado,
    )
    db.add(notificacion)
    db.flush()
    return notificacion


def ya_notificado(db: Session, tipo: str, referencia: str) -> bool:
    return (
        db.query(Notificacion.id)
        .filter(Notificacion.tipo == tipo, Notificacion.referencia == referencia)
        .first()
        is not None
    )


def emails_coordinadores(db: Session) -> list[str]:
    filas = (
        db.query(Usuario.email)
        .filter(Usuario.rol == Rol.COORDINADOR.value, Usuario.activo.is_(True))
        .all()
    )
    return [f[0] for f in filas]


def notificar_coordinadores(
    db: Session, asunto: str, cuerpo: str, tipo: str, referencia: str | None = None
) -> int:
    destinatarios = emails_coordinadores(db)
    for email in destinatarios:
        enviar_email(db, email, asunto, cuerpo, tipo, referencia)
    return len(destinatarios)
