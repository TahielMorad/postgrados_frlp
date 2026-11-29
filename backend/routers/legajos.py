from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from config import settings
from database import get_db
from deps import get_legajo_token, require_roles
from models.enums import Rol
from models.legajo import Legajo
from models.usuario import Usuario
from rate_limit import limiter
from schemas.legajo import (
    LegajoCreate,
    LegajoCreateResponse,
    LegajoPagina,
    LegajoResponse,
    LegajoUpdateEstado,
)
from services import cuenta_alumno, inscripcion_service, legajo_workflow
from services.documentos_service import (
    descripcion_faltantes,
    documentos_faltantes,
    documentos_requeridos,
)
from services.legajo_query import FiltrosLegajo, a_response, construir_query, documento_a_dict

router = APIRouter(prefix="/legajos", tags=["Legajos"])

coordinacion = require_roles(Rol.COORDINADOR.value)

# Estados en los que el estudiante tiene (o puede tener) cuenta de alumno.
ESTADOS_CON_CUENTA = ("COMPLETADO", "ACTIVO", "EN_RIESGO", "GRADUADO")


def _obtener(db: Session, legajo_id: str) -> Legajo:
    legajo = (
        db.query(Legajo)
        .options(joinedload(Legajo.cohorte), joinedload(Legajo.carrera))
        .filter(Legajo.id == legajo_id)
        .first()
    )
    if not legajo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el legajo indicado.")
    return legajo


def _obtener_como_aspirante(db: Session, legajo_id: str, token: str | None) -> Legajo:
    legajo = _obtener(db, legajo_id)
    if not inscripcion_service.autorizar_aspirante(legajo, token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El enlace de tu inscripción no es válido. Revisá el email que te enviamos.",
        )
    return legajo


# ── Formulario público (aspirante) ─────────────────────────────────────────

@router.post("", response_model=LegajoCreateResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
def crear_preinscripcion(request: Request, data: LegajoCreate, db: Session = Depends(get_db)):
    """RF-CORE-001: crea el legajo en Borrador. Pasa a Pendiente al enviarlo
    con la documentación completa (POST /legajos/{id}/enviar)."""
    legajo = inscripcion_service.crear_preinscripcion(db, data)
    return LegajoCreateResponse(
        id=legajo.id,
        token=legajo.token_aspirante,
        numeroSeguimiento=legajo.numero_seguimiento,
        mensaje="Datos guardados. Ahora adjuntá la documentación para enviar tu preinscripción.",
    )


@router.get("/{legajo_id}/seguimiento")
def seguimiento_aspirante(
    legajo_id: str, db: Session = Depends(get_db), token: str | None = Depends(get_legajo_token)
):
    """Estado del legajo para el aspirante (con su token secreto)."""
    legajo = _obtener_como_aspirante(db, legajo_id, token)
    return {
        "id": legajo.id,
        "nombre": legajo.nombre,
        "apellido": legajo.apellido,
        "estado": legajo.estado,
        "numeroSeguimiento": legajo.numero_seguimiento,
        "numeroLegajo": legajo.numero_legajo,
        "carrera": legajo.carrera.nombre if legajo.carrera else legajo.carrera_elegida,
        "solicitaBeca": bool(legajo.solicita_beca),
        "tituloPosgrado": legajo.titulo_posgrado,
        "observacion": legajo_workflow.ultima_observacion(legajo),
        "editable": legajo.estado in ("BORRADOR", "OBSERVADO"),
        "documentosRequeridos": documentos_requeridos(legajo),
        "documentos": [documento_a_dict(d) for d in legajo.documentos],
        "faltantes": descripcion_faltantes(documentos_faltantes(legajo)),
    }


def _accion_aspirante(db: Session, legajo: Legajo, hacia: str) -> dict:
    legajo_workflow.aplicar_transicion(db, legajo, hacia, legajo_workflow.ASPIRANTE, legajo.email)
    db.commit()
    return {
        "estado": legajo.estado,
        "numeroSeguimiento": legajo.numero_seguimiento,
        "mensaje": (
            "Tu preinscripción fue enviada a revisión. Te enviamos un email de confirmación "
            f"con el número de seguimiento {legajo.numero_seguimiento}."
        ),
    }


@router.post("/{legajo_id}/enviar")
@limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
def enviar_a_revision(
    request: Request,
    legajo_id: str,
    db: Session = Depends(get_db),
    token: str | None = Depends(get_legajo_token),
):
    """Transición Enviar (Borrador -> Pendiente). Bloquea si faltan documentos."""
    legajo = _obtener_como_aspirante(db, legajo_id, token)
    return _accion_aspirante(db, legajo, "PENDIENTE")


@router.post("/{legajo_id}/corregir")
@limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
def reenviar_correccion(
    request: Request,
    legajo_id: str,
    db: Session = Depends(get_db),
    token: str | None = Depends(get_legajo_token),
):
    """Transición Corregir (Observado -> Pendiente)."""
    legajo = _obtener_como_aspirante(db, legajo_id, token)
    if legajo.estado != "OBSERVADO":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Tu legajo no tiene observaciones pendientes.")
    return _accion_aspirante(db, legajo, "PENDIENTE")


# ── Coordinación ───────────────────────────────────────────────────────────

@router.get("/workflow/transiciones")
def tabla_workflow(_: Usuario = Depends(coordinacion)):
    """La tabla completa de transiciones (para documentar el workflow en la UI).
    Se declara antes de /{legajo_id} para que no la capture esa ruta."""
    return [legajo_workflow.serializar(t) for t in legajo_workflow.TRANSICIONES]


@router.get("", response_model=LegajoPagina)
def listar_legajos(
    busqueda: Optional[str] = Query(None),
    estado: Optional[str] = Query(None),
    cohorte: Optional[str] = Query(None, description="ID de cohorte"),
    carrera: Optional[str] = Query(None, description="ID de carrera"),
    beca: Optional[str] = Query(None, description="SI | NO"),
    semaforo: Optional[str] = Query(None),
    pagina: int = Query(1, ge=1),
    tamanio: int = Query(25, ge=1, le=200),
    db: Session = Depends(get_db),
    _: Usuario = Depends(coordinacion),
):
    """RF-CORE-004: búsqueda y filtros combinados, paginado."""
    filtros = FiltrosLegajo(busqueda, estado, cohorte, carrera, beca, semaforo)
    query = construir_query(db, filtros)
    total = query.order_by(None).count()
    legajos = query.offset((pagina - 1) * tamanio).limit(tamanio).all()
    return LegajoPagina(
        items=[a_response(l) for l in legajos], total=total, pagina=pagina, tamanio=tamanio
    )


@router.get("/{legajo_id}")
def obtener_legajo(
    legajo_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(coordinacion)
):
    """Detalle completo del legajo, con documentos, historial y acciones."""
    l = _obtener(db, legajo_id)
    tf = l.trabajo_final
    cuenta = cuenta_alumno.usuario_de_legajo(db, l)
    return {
        **a_response(l).model_dump(),
        "tipoDocumento": l.tipo_documento,
        "nacionalidad": l.nacionalidad,
        "emailAlternativo": l.email_alternativo,
        "telefonoMovil": l.telefono_movil,
        "telefonoFijo": l.telefono_fijo,
        "domicilio": l.domicilio,
        "ciudad": l.ciudad,
        "provincia": l.provincia,
        "pais": l.pais,
        "tituloGrado": l.titulo_grado,
        "tituloPosgrado": l.titulo_posgrado,
        "carreraSecundaria": l.carrera_secundaria.nombre if l.carrera_secundaria else None,
        "medioConocimiento": l.medio_conocimiento,
        "motivacion": l.motivacion,
        "tipoBeca": l.tipo_beca,
        "fechaCompletado": l.fecha_completado.isoformat() if l.fecha_completado else None,
        "fechaInicioCursada": l.fecha_inicio_cursada.isoformat() if l.fecha_inicio_cursada else None,
        "fechaGraduacion": l.fecha_graduacion.isoformat() if l.fecha_graduacion else None,
        "semaforoManual": bool(l.semaforo_manual),
        "documentos": [documento_a_dict(d) for d in l.documentos],
        "faltantes": descripcion_faltantes(documentos_faltantes(l)),
        "historial": [
            {
                "estadoAnterior": a.estado_anterior,
                "estadoNuevo": a.estado_nuevo,
                "comentario": a.comentario,
                "usuario": a.usuario_email,
                "fecha": a.created_at.isoformat() if a.created_at else None,
            }
            for a in l.auditorias
        ],
        "trabajoFinal": (
            {
                "tipo": tf.tipo,
                "titulo": tf.titulo,
                "director": tf.director,
                "codirector": tf.codirector,
                "fechaAprobacionCpr": tf.fecha_aprobacion_cpr.isoformat() if tf.fecha_aprobacion_cpr else None,
                "numeroResolucion": tf.numero_resolucion,
            }
            if tf
            else None
        ),
        "transiciones": [
            legajo_workflow.serializar(t)
            for t in legajo_workflow.transiciones_disponibles(l.estado, usuario.rol)
        ],
        "cuentaAlumno": (
            {
                "email": cuenta.email,
                "activa": bool(cuenta.activo),
                "debeCambiarPassword": bool(cuenta.debe_cambiar_password),
            }
            if cuenta
            else None
        ),
        "puedeEnviarCredenciales": l.estado in ESTADOS_CON_CUENTA,
    }


@router.get("/{legajo_id}/transiciones")
def transiciones(legajo_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(coordinacion)):
    legajo = _obtener(db, legajo_id)
    return [
        legajo_workflow.serializar(t)
        for t in legajo_workflow.transiciones_disponibles(legajo.estado, usuario.rol)
    ]


@router.patch("/{legajo_id}/estado", response_model=LegajoResponse)
def cambiar_estado_legajo(
    legajo_id: str,
    body: LegajoUpdateEstado,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(coordinacion),
):
    """RF-CORE-003: aplica una transición válida para el rol y la audita."""
    legajo = _obtener(db, legajo_id)
    if (body.estado or "").upper() == "ACTIVO" and legajo.estado == "EN_RIESGO":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Para normalizar a un estudiante en riesgo asignale semáforo VERDE desde el panel de alertas.",
        )
    legajo_workflow.aplicar_transicion(db, legajo, body.estado, usuario.rol, usuario.email, body.comentario)
    db.commit()
    db.refresh(legajo)
    return a_response(legajo)


@router.post("/{legajo_id}/acceso-alumno")
def reenviar_credenciales_alumno(
    legajo_id: str, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)
):
    """Genera una nueva contraseña provisoria para la cuenta ALUMNO del legajo
    (la crea si falta) y la envía por email. La contraseña nunca se devuelve."""
    legajo = _obtener(db, legajo_id)
    if legajo.estado not in ESTADOS_CON_CUENTA:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo los legajos aprobados tienen cuenta de alumno.",
        )
    usuario = cuenta_alumno.reenviar_credenciales(db, legajo)
    if not usuario:
        db.commit()  # registra el aviso a la coordinación
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El email del legajo ya pertenece a otro usuario del sistema que no es alumno.",
        )
    db.commit()
    return {"mensaje": f"Enviamos usuario y contraseña provisoria a {legajo.email}."}
