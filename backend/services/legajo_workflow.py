"""Máquina de estados del legajo (RF-CORE-003).

La tabla TRANSICIONES es la única fuente de verdad del workflow: el backend
valida contra ella y el frontend la consulta para armar las acciones.
"""
import secrets
from dataclasses import dataclass
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from config import settings
from models.auditoria import AuditoriaLegajo
from models.cohorte import Cohorte
from models.enums import EstadoLegajo as E
from models.enums import Rol
from models.legajo import Legajo
from services import cuenta_alumno, email_service, plantillas_email
from services.documentos_service import descripcion_faltantes, documentos_faltantes
from utils import ahora, hoy

ASPIRANTE = "ASPIRANTE"
SISTEMA = "SISTEMA"
COORDINADOR = Rol.COORDINADOR.value

DIAS_RESERVA_VACANTE = 30  # BR-005


@dataclass(frozen=True)
class Transicion:
    accion: str
    nombre: str
    desde: str
    hacia: str
    rol: str
    requiere_comentario: bool = False
    automatica: bool = False


TRANSICIONES: list[Transicion] = [
    Transicion("ENVIAR", "Enviar", E.BORRADOR, E.PENDIENTE, ASPIRANTE),
    Transicion("REVISAR", "Revisar", E.PENDIENTE, E.EN_REVISION, COORDINADOR),
    Transicion("OBSERVAR", "Observar", E.EN_REVISION, E.OBSERVADO, COORDINADOR, requiere_comentario=True),
    Transicion("CORREGIR", "Corregir", E.OBSERVADO, E.PENDIENTE, ASPIRANTE),
    Transicion("APROBAR", "Aprobar", E.EN_REVISION, E.COMPLETADO, COORDINADOR),
    Transicion("RECHAZAR", "Rechazar", E.EN_REVISION, E.RECHAZADO, COORDINADOR),
    Transicion("MATRICULAR", "Matricular", E.COMPLETADO, E.ACTIVO, COORDINADOR),
    Transicion("VENCER", "Vencer", E.COMPLETADO, E.VENCIDO, SISTEMA, automatica=True),
    Transicion("GRADUAR", "Graduar", E.ACTIVO, E.GRADUADO, SISTEMA, automatica=True),
    Transicion("DAR_BAJA", "Dar de baja", E.ACTIVO, E.BAJA, COORDINADOR, requiere_comentario=True),
    Transicion("DAR_BAJA", "Dar de baja", E.EN_RIESGO, E.BAJA, COORDINADOR, requiere_comentario=True),
    # Activo <-> En Riesgo: lo maneja el semáforo (RF-GRAD-002 / BR-008).
    Transicion("MARCAR_RIESGO", "Marcar en riesgo", E.ACTIVO, E.EN_RIESGO, SISTEMA, automatica=True),
    Transicion("NORMALIZAR", "Normalizar (semáforo verde)", E.EN_RIESGO, E.ACTIVO, COORDINADOR),
]


def _valor(estado) -> str:
    return estado.value if hasattr(estado, "value") else str(estado)


def buscar_transicion(desde: str, hacia: str) -> Transicion | None:
    for t in TRANSICIONES:
        if _valor(t.desde) == desde and _valor(t.hacia) == hacia:
            return t
    return None


def transiciones_disponibles(estado: str, rol: str) -> list[Transicion]:
    """Transiciones manuales que puede ejecutar el rol desde el estado dado."""
    return [
        t
        for t in TRANSICIONES
        if _valor(t.desde) == estado and t.rol == rol and not t.automatica
        # NORMALIZAR solo se hace desde el semáforo (asignando VERDE).
        and t.accion != "NORMALIZAR"
    ]


def serializar(t: Transicion) -> dict:
    return {
        "accion": t.accion,
        "nombre": t.nombre,
        "desde": _valor(t.desde),
        "hacia": _valor(t.hacia),
        "rol": t.rol,
        "requiereComentario": t.requiere_comentario,
        "automatica": t.automatica,
    }


def _link_aspirante(legajo: Legajo) -> str:
    return (
        f"{settings.FRONTEND_URL}/inscripcion/documentos"
        f"?legajo={legajo.id}&token={legajo.token_aspirante}"
    )


def generar_numero_legajo(db: Session, legajo: Legajo) -> str:
    """Formato AÑO-COHORTE-SECUENCIAL, ej. 26-001-045 (RF-CORE-003)."""
    cohorte = (
        db.query(Cohorte).filter(Cohorte.id == legajo.cohorte_id).with_for_update().one()
    )
    while True:
        cohorte.ultimo_secuencial = (cohorte.ultimo_secuencial or 0) + 1
        numero = f"{cohorte.anio % 100:02d}-{cohorte.numero or 1:03d}-{cohorte.ultimo_secuencial:03d}"
        if not db.query(Legajo.id).filter(Legajo.numero_legajo == numero).first():
            return numero


def generar_numero_seguimiento(db: Session, anio: int) -> str:
    while True:
        numero = f"PRE-{anio}-{secrets.token_hex(3).upper()}"
        if not db.query(Legajo.id).filter(Legajo.numero_seguimiento == numero).first():
            return numero


def _nombre(legajo: Legajo) -> str:
    return f"{legajo.nombre} {legajo.apellido}"


def _efectos(db: Session, legajo: Legajo, t: Transicion, comentario: str | None) -> None:
    """Efectos secundarios de cada transición (numeración, fechas, emails).

    Los emails se envían recién tras el commit: si la transición falla no sale
    ninguno y el SMTP no se espera con la transacción abierta."""
    accion = t.accion
    if accion in ("ENVIAR", "CORREGIR"):
        faltantes = documentos_faltantes(legajo)
        if faltantes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "mensaje": "Faltan documentos obligatorios. Adjuntalos antes de enviar a revisión.",
                    "faltantes": descripcion_faltantes(faltantes),
                },
            )
        legajo.fecha_envio = ahora()
        if not legajo.numero_seguimiento:
            legajo.numero_seguimiento = generar_numero_seguimiento(db, hoy().year)
        asunto = (
            "Recibimos tu preinscripción"
            if accion == "ENVIAR"
            else "Recibimos la corrección de tu preinscripción"
        )
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            f"{asunto} - Posgrado UTN FRLP",
            f"Hola {_nombre(legajo)}:\n\n{asunto}. Tu número de seguimiento es "
            f"{legajo.numero_seguimiento}.\nTe avisaremos por este medio cuando sea revisada.\n\n"
            f"Podés consultar el estado en: {_link_aspirante(legajo)}",
            tipo="CONFIRMACION_INSCRIPCION" if accion == "ENVIAR" else "CORRECCION_RECIBIDA",
            referencia=legajo.id,
        )
    elif accion == "OBSERVAR":
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            "Tu preinscripción tiene observaciones - Posgrado UTN FRLP",
            f"Hola {_nombre(legajo)}:\n\nLa coordinación revisó tu preinscripción y dejó "
            f"la siguiente observación:\n\n\"{comentario}\"\n\n"
            f"Corregí lo indicado desde: {_link_aspirante(legajo)}",
            tipo="OBSERVACION",
            referencia=legajo.id,
        )
    elif accion == "APROBAR":
        legajo.numero_legajo = legajo.numero_legajo or generar_numero_legajo(db, legajo)
        legajo.fecha_completado = ahora()
        # Cuenta ALUMNO: usuario y contraseña provisoria viajan en este mismo
        # email, junto al número de legajo. Se envía recién tras el commit.
        cuenta = cuenta_alumno.crear_o_resetear(db, legajo)
        password = cuenta[1] if cuenta else None
        datos = (_nombre(legajo), legajo.numero_legajo, DIAS_RESERVA_VACANTE, legajo.email)
        asunto, cuerpo = plantillas_email.aprobacion_con_credenciales(*datos, password)
        _, registro = plantillas_email.aprobacion_con_credenciales(
            *datos, plantillas_email.PASSWORD_OCULTA if password else None
        )
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            asunto,
            cuerpo,
            tipo="APROBACION",
            referencia=legajo.id,
            cuerpo_registro=registro,
        )
    elif accion == "RECHAZAR":
        motivo = f"\n\nMotivo: {comentario}" if comentario else ""
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            "Resultado de tu preinscripción - Posgrado UTN FRLP",
            f"Hola {_nombre(legajo)}:\n\nLamentamos informarte que tu preinscripción no fue "
            f"aceptada.{motivo}",
            tipo="RECHAZO",
            referencia=legajo.id,
        )
    elif accion == "MATRICULAR":
        inicio_cohorte = legajo.cohorte.fecha_inicio if legajo.cohorte else None
        legajo.fecha_inicio_cursada = legajo.fecha_inicio_cursada or inicio_cohorte or hoy()
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            "Ya sos estudiante del posgrado - UTN FRLP",
            f"Hola {_nombre(legajo)}:\n\nTu matrícula quedó registrada. Número de legajo: "
            f"{legajo.numero_legajo}.",
            tipo="MATRICULA",
            referencia=legajo.id,
        )
    elif accion == "VENCER":
        cuenta_alumno.desactivar(db, legajo)
        email_service.notificar_coordinadores(
            db,
            f"Venció la reserva de vacante de {_nombre(legajo)}",
            f"El legajo {legajo.numero_legajo or legajo.id} ({_nombre(legajo)}) pasó a "
            f"'Vencido': superó los {DIAS_RESERVA_VACANTE} días en 'Completado' sin matricularse.",
            tipo="VENCIMIENTO_RESERVA",
            referencia=legajo.id,
            tras_commit=True,
        )
    elif accion == "GRADUAR":
        legajo.fecha_graduacion = hoy()
        email_service.enviar_tras_commit(
            db,
            legajo.email,
            "¡Felicitaciones por tu graduación! - Posgrado UTN FRLP",
            f"Hola {_nombre(legajo)}:\n\nCompletaste todos los requisitos de graduación.",
            tipo="GRADUACION",
            referencia=legajo.id,
        )
    elif accion == "DAR_BAJA":
        legajo.fecha_baja = hoy()
        cuenta_alumno.desactivar(db, legajo)


def aplicar_transicion(
    db: Session,
    legajo: Legajo,
    hacia: str,
    rol_actor: str,
    actor: str | None,
    comentario: str | None = None,
) -> Transicion:
    """Valida y aplica una transición. `rol_actor` es un rol de usuario,
    ASPIRANTE o SISTEMA. No hace commit."""
    hacia = (hacia or "").upper()
    t = buscar_transicion(legajo.estado, hacia)
    if not t:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"No se puede pasar un legajo de '{legajo.estado}' a '{hacia}'.",
        )
    if t.rol != rol_actor:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"La acción '{t.nombre}' no puede realizarla tu rol.",
        )
    comentario = (comentario or "").strip() or None
    if t.requiere_comentario and not comentario:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"La acción '{t.nombre}' requiere un comentario.",
        )

    estado_anterior = legajo.estado
    _efectos(db, legajo, t, comentario)
    legajo.estado = _valor(t.hacia)
    db.add(
        AuditoriaLegajo(
            legajo_id=legajo.id,
            estado_anterior=estado_anterior,
            estado_nuevo=legajo.estado,
            comentario=comentario,
            usuario_email=actor,
        )
    )
    db.flush()
    return t


def reservas_vencidas(db: Session) -> list[Legajo]:
    limite = ahora() - timedelta(days=DIAS_RESERVA_VACANTE)
    return (
        db.query(Legajo)
        .filter(
            Legajo.estado == E.COMPLETADO.value,
            Legajo.fecha_completado.isnot(None),
            Legajo.fecha_completado < limite,
        )
        .all()
    )


def ultima_observacion(legajo: Legajo) -> str | None:
    for a in reversed(legajo.auditorias):
        if a.estado_nuevo == E.OBSERVADO.value:
            return a.comentario
    return None
