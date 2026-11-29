"""Cuenta de usuario del alumno (rol ALUMNO).

Se crea cuando el coordinador aprueba el legajo: el usuario es el email del
legajo y la contraseña provisoria se envía solo por email (nunca se guarda en
claro ni se devuelve por el API). En el primer ingreso hay que cambiarla.
"""
import secrets

from sqlalchemy.orm import Session

from models.enums import Rol
from models.legajo import Legajo
from models.usuario import Usuario
from security import get_password_hash
from services import email_service, plantillas_email

LARGO_PASSWORD = 12
# Sin caracteres ambiguos (0/O, 1/l/I) para que se pueda copiar a mano.
_MAYUSCULAS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
_MINUSCULAS = "abcdefghijkmnopqrstuvwxyz"
_DIGITOS = "23456789"
_SIMBOLOS = "!#$%*+-?@"


def generar_password_provisoria() -> str:
    obligatorios = [secrets.choice(c) for c in (_MAYUSCULAS, _MINUSCULAS, _DIGITOS, _SIMBOLOS)]
    todos = _MAYUSCULAS + _MINUSCULAS + _DIGITOS + _SIMBOLOS
    resto = [secrets.choice(todos) for _ in range(LARGO_PASSWORD - len(obligatorios))]
    caracteres = obligatorios + resto
    secrets.SystemRandom().shuffle(caracteres)
    return "".join(caracteres)


def usuario_de_legajo(db: Session, legajo: Legajo) -> Usuario | None:
    return db.query(Usuario).filter(Usuario.legajo_id == legajo.id).first()


def crear_o_resetear(db: Session, legajo: Legajo) -> tuple[Usuario, str] | None:
    """Crea (o resetea) la cuenta ALUMNO del legajo con una contraseña provisoria.

    Devuelve (usuario, contraseña en claro) para armar el email, o None si el
    email ya es de un usuario con otro rol (se avisa a la coordinación y la
    operación de negocio sigue su curso).
    """
    usuario = usuario_de_legajo(db, legajo) or (
        db.query(Usuario).filter(Usuario.email == legajo.email.lower()).first()
    )
    if usuario and usuario.rol != Rol.ALUMNO.value:
        estudiante = f"{legajo.nombre} {legajo.apellido}"
        asunto, cuerpo = plantillas_email.cuenta_vinculada_conflicto(
            estudiante, legajo.numero_legajo, legajo.email, usuario.rol
        )
        for destinatario in email_service.emails_coordinadores(db):
            email_service.enviar_tras_commit(
                db, destinatario, asunto, cuerpo, "CUENTA_ALUMNO_CONFLICTO", legajo.id
            )
        return None

    password = generar_password_provisoria()
    if not usuario:
        usuario = Usuario(email=legajo.email.lower(), rol=Rol.ALUMNO.value)
        db.add(usuario)
    usuario.nombre = f"{legajo.nombre} {legajo.apellido}"[:100]
    usuario.legajo_id = legajo.id
    usuario.password_hash = get_password_hash(password)
    usuario.debe_cambiar_password = True
    usuario.activo = True
    db.flush()
    return usuario, password


def desactivar(db: Session, legajo: Legajo) -> None:
    """Baja o vencimiento: el alumno ya no puede ingresar."""
    usuario = usuario_de_legajo(db, legajo)
    if usuario:
        usuario.activo = False


def reenviar_credenciales(db: Session, legajo: Legajo) -> Usuario | None:
    """Genera una nueva contraseña provisoria y la envía por email (tras el commit)."""
    resultado = crear_o_resetear(db, legajo)
    if not resultado:
        return None
    usuario, password = resultado
    nombre = f"{legajo.nombre} {legajo.apellido}"
    asunto, cuerpo = plantillas_email.credenciales_reenviadas(
        nombre, legajo.numero_legajo, usuario.email, password
    )
    _, registro = plantillas_email.credenciales_reenviadas(
        nombre, legajo.numero_legajo, usuario.email, plantillas_email.PASSWORD_OCULTA
    )
    email_service.enviar_tras_commit(
        db, legajo.email, asunto, cuerpo, "CREDENCIALES_ALUMNO", legajo.id, cuerpo_registro=registro
    )
    return usuario
