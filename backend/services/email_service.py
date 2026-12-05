"""Envío de emails (A-004: SMTP institucional).

EMAIL_BACKEND=console (desarrollo) solo loguea el mensaje; EMAIL_BACKEND=smtp
lo envía por SMTP (ver "Activar el envío real de emails" en
onboarding/SETUP_LOCAL.md). En ambos casos queda registrado en la tabla
`notificaciones`, que además sirve para no repetir recordatorios.

Dos formas de enviar:
- enviar_email: envía en el momento (dentro de la transacción en curso).
- enviar_tras_commit: registra la notificación y envía recién cuando la
  transacción hace commit; si hay rollback, no se envía nada. Es la que usan
  las transiciones del legajo, los jobs y los avisos de credenciales y entregas
  para no avisar algo que no quedó guardado ni esperar al SMTP con la
  transacción abierta.
"""
import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy import event, update
from sqlalchemy.orm import Session

from config import settings
from models.enums import Rol
from models.notificacion import Notificacion
from models.usuario import Usuario

logger = logging.getLogger("email")
# En modo consola el email se lee en el log del backend: el proceso de uvicorn
# no configura un handler para este logger (y sin handler se pierden los INFO).
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(levelname)s [email] %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

_CLAVE_PENDIENTES = "emails_tras_commit"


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


def _despachar(destinatario: str, asunto: str, cuerpo: str) -> str:
    """Envía según EMAIL_BACKEND y devuelve el estado a registrar. Nunca lanza."""
    if settings.EMAIL_BACKEND.lower() == "smtp":
        try:
            _enviar_smtp(destinatario, asunto, cuerpo)
            return "ENVIADO"
        except Exception:  # noqa: BLE001
            logger.exception("No se pudo enviar el email a %s", destinatario)
            return "ERROR"
    logger.info("[EMAIL] Para: %s | Asunto: %s\n%s", destinatario, asunto, cuerpo)
    return "CONSOLA"


def _registrar(
    db: Session,
    destinatario: str,
    asunto: str,
    cuerpo_registro: str,
    tipo: str,
    referencia: str | None,
    estado: str,
) -> Notificacion:
    notificacion = Notificacion(
        tipo=tipo,
        destinatario=destinatario,
        asunto=asunto,
        cuerpo=cuerpo_registro,
        referencia=referencia,
        estado=estado,
    )
    db.add(notificacion)
    db.flush()
    return notificacion


def enviar_email(
    db: Session,
    destinatario: str,
    asunto: str,
    cuerpo: str,
    tipo: str,
    referencia: str | None = None,
    cuerpo_registro: str | None = None,
) -> Notificacion:
    """Envía un email y lo registra. Nunca lanza: un fallo de SMTP no debe
    romper la operación de negocio que lo disparó.

    `cuerpo_registro` es el texto que se guarda en la BD cuando el email
    lleva datos que no deben persistirse (por ejemplo, una contraseña).
    """
    estado = _despachar(destinatario, asunto, cuerpo)
    return _registrar(
        db, destinatario, asunto, cuerpo_registro or cuerpo, tipo, referencia, estado
    )


def enviar_tras_commit(
    db: Session,
    destinatario: str,
    asunto: str,
    cuerpo: str,
    tipo: str,
    referencia: str | None = None,
    cuerpo_registro: str | None = None,
) -> Notificacion:
    """Registra la notificación como PENDIENTE y la envía después del commit."""
    notificacion = _registrar(
        db, destinatario, asunto, cuerpo_registro or cuerpo, tipo, referencia, "PENDIENTE"
    )
    db.info.setdefault(_CLAVE_PENDIENTES, []).append(
        (notificacion.id, destinatario, asunto, cuerpo)
    )
    return notificacion


@event.listens_for(Session, "after_commit")
def _enviar_pendientes(session: Session) -> None:
    pendientes = session.info.pop(_CLAVE_PENDIENTES, [])
    if not pendientes:
        return
    resultados = [
        (nid, _despachar(destinatario, asunto, cuerpo))
        for nid, destinatario, asunto, cuerpo in pendientes
    ]
    # La sesión ya no tiene una transacción activa: el estado final se guarda
    # con una conexión propia.
    try:
        with session.get_bind().begin() as conexion:
            for nid, estado in resultados:
                conexion.execute(
                    update(Notificacion).where(Notificacion.id == nid).values(estado=estado)
                )
    except Exception:  # noqa: BLE001
        logger.exception("No se pudo actualizar el estado de las notificaciones enviadas")


@event.listens_for(Session, "after_rollback")
def _descartar_pendientes(session: Session) -> None:
    if session.info.pop(_CLAVE_PENDIENTES, None):
        logger.info("Rollback: se descartan los emails pendientes de la transacción.")


def ya_notificado(db: Session, tipo: str, referencia: str) -> bool:
    return (
        db.query(Notificacion.id)
        .filter(Notificacion.tipo == tipo, Notificacion.referencia == referencia)
        .first()
        is not None
    )


def emails_por_rol(db: Session, rol: str) -> list[str]:
    filas = db.query(Usuario.email).filter(Usuario.rol == rol, Usuario.activo.is_(True)).all()
    return [f[0] for f in filas]


def emails_coordinadores(db: Session) -> list[str]:
    return emails_por_rol(db, Rol.COORDINADOR.value)


def notificar_rol(
    db: Session,
    rol: str,
    asunto: str,
    cuerpo: str,
    tipo: str,
    referencia: str | None = None,
    tras_commit: bool = False,
) -> int:
    enviar = enviar_tras_commit if tras_commit else enviar_email
    destinatarios = emails_por_rol(db, rol)
    for email in destinatarios:
        enviar(db, email, asunto, cuerpo, tipo, referencia)
    return len(destinatarios)


def notificar_coordinadores(
    db: Session,
    asunto: str,
    cuerpo: str,
    tipo: str,
    referencia: str | None = None,
    tras_commit: bool = False,
) -> int:
    return notificar_rol(db, Rol.COORDINADOR.value, asunto, cuerpo, tipo, referencia, tras_commit)


def enviar_prueba(db: Session, destinatario: str) -> Notificacion:
    """Email de prueba para verificar la configuración SMTP desde la pantalla Sistema."""
    return enviar_email(
        db,
        destinatario,
        "Prueba de envío - Posgrado UTN FRLP",
        "Este es un email de prueba del Sistema de Posgrados UTN FRLP.\n\n"
        f"Backend de email: {settings.EMAIL_BACKEND} · "
        f"Servidor: {settings.SMTP_HOST}:{settings.SMTP_PORT}",
        tipo="PRUEBA_EMAIL",
    )
