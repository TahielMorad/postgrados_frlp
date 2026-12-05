"""Alta de preinscripciones y borradores del formulario público (RF-CORE-001)."""
import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from config import settings
from models.borrador import BorradorInscripcion
from models.carrera import Carrera
from models.cohorte import Cohorte
from models.enums import EstadoLegajo
from models.legajo import Legajo
from models.notificacion import Notificacion
from schemas.legajo import LegajoCreate
from services import email_service, plantillas_email
from services.legajo_workflow import generar_numero_seguimiento
from utils import ahora

MENSAJE_DNI_DUPLICADO = "Ya existe una preinscripción con este DNI para la cohorte actual"
MENSAJE_EMAIL_DUPLICADO = "Ya existe una preinscripción con este email para la cohorte actual"

TIPO_LINK_BORRADOR = "LINK_BORRADOR"
TIPO_LINK_ACCESO = "LINK_ACCESO"
# Mínimo entre dos emails con enlace de acceso a la misma casilla.
MINUTOS_ENTRE_LINKS = 5


def cohorte_con_inscripcion_abierta(db: Session) -> Cohorte:
    """BR-009: solo se puede inscribir si el coordinador abrió el período."""
    cohorte = (
        db.query(Cohorte)
        .filter(Cohorte.inscripcion_abierta.is_(True))
        .order_by(Cohorte.anio.desc())
        .first()
    )
    if not cohorte:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El período de inscripción está cerrado. Consultá las fechas en la coordinación.",
        )
    return cohorte


def _link_continuar(legajo: Legajo) -> str:
    return (
        f"{settings.FRONTEND_URL}/inscripcion/documentos"
        f"?legajo={legajo.id}&token={legajo.token_aspirante}"
    )


def crear_preinscripcion(db: Session, data: LegajoCreate) -> Legajo:
    cohorte = cohorte_con_inscripcion_abierta(db)

    carreras = db.query(Carrera).filter(Carrera.id.in_(data.carreras), Carrera.activa.is_(True)).all()
    por_id = {c.id: c for c in carreras}
    if len(por_id) != len(data.carreras):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Alguna de las carreras elegidas no existe o no está disponible.",
        )
    principal = por_id[data.carreras[0]]
    secundaria = por_id[data.carreras[1]] if len(data.carreras) > 1 else None

    existente = (
        db.query(Legajo)
        .filter(Legajo.cohorte_id == cohorte.id, Legajo.dni == data.numeroDocumento)
        .first()
    )
    if existente:
        if existente.estado == EstadoLegajo.BORRADOR.value and existente.email == data.emailPrincipal:
            # El aspirante ya empezó y no envió: le reenviamos el link por email
            # (no lo devolvemos en la respuesta para no exponer el token).
            email_service.enviar_tras_commit(
                db,
                existente.email,
                "Continuá tu preinscripción - Posgrado UTN FRLP",
                f"Hola {existente.nombre}:\n\nPodés continuar tu preinscripción desde: "
                f"{_link_continuar(existente)}",
                tipo="LINK_CONTINUAR",
                referencia=existente.id,
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Ya iniciaste una preinscripción con este DNI. Te enviamos un email "
                    "con el enlace para continuarla."
                ),
            )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=MENSAJE_DNI_DUPLICADO)

    if (
        db.query(Legajo.id)
        .filter(Legajo.cohorte_id == cohorte.id, Legajo.email == data.emailPrincipal)
        .first()
    ):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=MENSAJE_EMAIL_DUPLICADO)

    legajo = Legajo(
        cohorte_id=cohorte.id,
        carrera_id=principal.id,
        carrera_secundaria_id=secundaria.id if secundaria else None,
        carrera_elegida=principal.nombre,
        tipo_carrera=principal.tipo,
        dni=data.numeroDocumento,
        tipo_documento=data.tipoDocumento,
        nacionalidad=data.nacionalidad,
        apellido=data.apellido,
        nombre=data.nombre,
        email=data.emailPrincipal,
        email_alternativo=data.emailAlternativo,
        telefono_movil=data.telefonoMovil,
        telefono_fijo=data.telefonoFijo,
        domicilio=data.direccion,
        ciudad=data.ciudad,
        provincia=data.provincia,
        pais=data.pais,
        titulo_grado=data.tituloGrado,
        titulo_posgrado=data.tituloPosgrado,
        medio_conocimiento=data.medioConocimiento,
        motivacion=data.motivacion,
        solicita_beca=data.solicitaBeca,
        tipo_beca=f"{data.porcentajeBeca}%" if data.porcentajeBeca else None,
        estado=EstadoLegajo.BORRADOR.value,
        token_aspirante=secrets.token_urlsafe(32),
        numero_seguimiento=generar_numero_seguimiento(db, cohorte.anio),
    )
    db.add(legajo)
    # El borrador del formulario ya no hace falta.
    db.query(BorradorInscripcion).filter(
        BorradorInscripcion.email == data.emailPrincipal
    ).delete()
    db.commit()
    db.refresh(legajo)
    return legajo


def _token_valido(esperado: str | None, recibido: str | None) -> bool:
    return bool(recibido and esperado and secrets.compare_digest(recibido, esperado))


def _link_enviado_hace_poco(db: Session, tipo: str, destinatario: str) -> bool:
    """Evita usar los endpoints públicos para llenar de emails una casilla ajena."""
    desde = ahora() - timedelta(minutes=MINUTOS_ENTRE_LINKS)
    return (
        db.query(Notificacion.id)
        .filter(
            Notificacion.tipo == tipo,
            Notificacion.destinatario == destinatario,
            Notificacion.created_at >= desde,
        )
        .first()
        is not None
    )


def guardar_borrador(db: Session, email: str, datos: dict, token: str | None) -> bool:
    """Guarda el borrador del formulario (RF-CORE-001: recuperación de borrador).

    Con el token del enlace que se envió a ese correo, actualiza los datos y
    devuelve True. Sin token válido nunca pisa un borrador existente: si no
    había borrador lo crea, y en ambos casos envía el enlace al correo (solo
    quien lo recibe puede retomarlo). Devuelve False.
    """
    borrador = db.get(BorradorInscripcion, email)
    if borrador and _token_valido(borrador.token, token):
        borrador.datos = datos
        db.commit()
        return True

    if borrador is None:
        borrador = BorradorInscripcion(email=email, datos=datos)
        db.add(borrador)
    elif _link_enviado_hace_poco(db, TIPO_LINK_BORRADOR, email):
        return False
    if not borrador.token:
        borrador.token = secrets.token_urlsafe(32)
    asunto, cuerpo = plantillas_email.link_borrador(borrador.token)
    _, registro = plantillas_email.link_borrador(plantillas_email.PASSWORD_OCULTA)
    email_service.enviar_tras_commit(
        db, email, asunto, cuerpo, tipo=TIPO_LINK_BORRADOR, cuerpo_registro=registro
    )
    db.commit()
    return False


def obtener_borrador(db: Session, token: str | None) -> BorradorInscripcion | None:
    """El borrador se lee solo con el token del enlace, nunca por email."""
    if not token:
        return None
    borrador = db.query(BorradorInscripcion).filter(BorradorInscripcion.token == token).first()
    return borrador if borrador and _token_valido(borrador.token, token) else None


# Estados en los que la preinscripción ya terminó: no se reenvía el enlace.
ESTADOS_FINALES = (
    EstadoLegajo.RECHAZADO.value,
    EstadoLegajo.VENCIDO.value,
    EstadoLegajo.BAJA.value,
    EstadoLegajo.GRADUADO.value,
)


def reenviar_acceso(db: Session, email: str, numero_documento: str) -> None:
    """Envía un enlace de acceso nuevo al email REGISTRADO del legajo vigente
    que coincide con email + documento. No informa si existe: el router
    responde siempre lo mismo y el token nunca sale en la respuesta.

    Se genera un token nuevo (el enlace anterior deja de funcionar) y el email
    sale después del commit, para no mandar un enlace que no quedó guardado.
    """
    legajos = (
        db.query(Legajo)
        .filter(
            func.lower(Legajo.email) == email,
            Legajo.dni == numero_documento,
            Legajo.estado.notin_(ESTADOS_FINALES),
        )
        .all()
    )
    if not legajos or _link_enviado_hace_poco(db, TIPO_LINK_ACCESO, legajos[0].email):
        return
    for legajo in legajos:
        legajo.token_aspirante = secrets.token_urlsafe(32)
        datos = (legajo.nombre, legajo.numero_seguimiento, legajo.id)
        asunto, cuerpo = plantillas_email.link_acceso_aspirante(*datos, legajo.token_aspirante)
        _, registro = plantillas_email.link_acceso_aspirante(*datos, plantillas_email.PASSWORD_OCULTA)
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            asunto,
            cuerpo,
            tipo=TIPO_LINK_ACCESO,
            referencia=legajo.id,
            cuerpo_registro=registro,
        )
    db.commit()


def autorizar_aspirante(legajo: Legajo, token: str | None) -> bool:
    return bool(
        token and legajo.token_aspirante and secrets.compare_digest(token, legajo.token_aspirante)
    )
