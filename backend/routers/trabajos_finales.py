"""Registro de Trabajo Final / Tesis (RF-GRAD-001, BR-004: solo CPR modifica)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from database import get_db
from deps import require_roles
from models.enums import ESTADOS_CURSANDO, EstadoLegajo, Rol, TipoCarrera
from models.legajo import Legajo
from models.trabajo_final import TrabajoFinal
from models.usuario import Usuario
from routers.entregas_tf import entrega_a_dict, ultima_entrega
from schemas.graduacion import AvanceCreate, TrabajoFinalCreate, TrabajoFinalUpdate
from utils import hoy

router = APIRouter(prefix="/trabajos-finales", tags=["Trabajos finales (CPR)"])

solo_cpr = require_roles(Rol.CPR.value)
lectura = require_roles(Rol.CPR.value, Rol.COORDINADOR.value)


def _a_dict(tf: TrabajoFinal) -> dict:
    l = tf.legajo
    return {
        "id": tf.id,
        "legajoId": tf.legajo_id,
        "estudiante": f"{l.apellido}, {l.nombre}" if l else None,
        "numeroLegajo": l.numero_legajo if l else None,
        "carrera": (l.carrera.nombre if l and l.carrera else (l.carrera_elegida if l else None)),
        "tipo": tf.tipo,
        "titulo": tf.titulo,
        "director": tf.director,
        "codirector": tf.codirector,
        "fechaAprobacionCpr": tf.fecha_aprobacion_cpr.isoformat() if tf.fecha_aprobacion_cpr else None,
        "numeroResolucion": tf.numero_resolucion,
        "fechaUltimoAvance": tf.fecha_ultimo_avance.isoformat() if tf.fecha_ultimo_avance else None,
        "descripcionUltimoAvance": tf.descripcion_ultimo_avance,
        "actualizadoPor": tf.actualizado_por,
        "entregas": len(tf.entregas),
        "ultimaEntrega": entrega_a_dict(u) if (u := ultima_entrega(tf)) else None,
    }


def _validar_tipo(legajo: Legajo, tipo: str) -> None:
    tipo_carrera = legajo.carrera.tipo if legajo.carrera else legajo.tipo_carrera
    esperado = "TFI" if tipo_carrera == TipoCarrera.ESPECIALIZACION.value else "TESIS"
    if tipo_carrera and tipo != esperado:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Para esta carrera corresponde registrar un {esperado}.",
        )


def _validar_resolucion(body) -> None:
    if body.fechaAprobacionCpr and not body.numeroResolucion:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Si cargás la fecha de aprobación CPR, indicá también el número de resolución.",
        )


def _aplicar(tf: TrabajoFinal, body, usuario: Usuario) -> None:
    tf.tipo = body.tipo
    tf.titulo = body.titulo.strip()
    tf.director = body.director
    tf.codirector = body.codirector
    tf.fecha_aprobacion_cpr = body.fechaAprobacionCpr
    tf.numero_resolucion = body.numeroResolucion
    tf.actualizado_por = usuario.email


@router.get("")
def listar(db: Session = Depends(get_db), _: Usuario = Depends(lectura)):
    trabajos = (
        db.query(TrabajoFinal)
        .options(
            joinedload(TrabajoFinal.legajo).joinedload(Legajo.carrera),
            joinedload(TrabajoFinal.entregas),
        )
        .join(Legajo)
        .order_by(Legajo.apellido)
        .all()
    )
    return [_a_dict(tf) for tf in trabajos]


@router.get("/estudiantes")
def estudiantes_sin_trabajo(db: Session = Depends(get_db), _: Usuario = Depends(solo_cpr)):
    """Estudiantes activos que todavía no tienen trabajo final registrado."""
    legajos = (
        db.query(Legajo)
        .options(joinedload(Legajo.carrera), joinedload(Legajo.trabajo_final))
        .filter(Legajo.estado.in_(ESTADOS_CURSANDO))
        .order_by(Legajo.apellido)
        .all()
    )
    return [
        {
            "id": l.id,
            "nombre": f"{l.apellido}, {l.nombre}",
            "numeroLegajo": l.numero_legajo,
            "carrera": l.carrera.nombre if l.carrera else l.carrera_elegida,
            "tipoCarrera": l.carrera.tipo if l.carrera else l.tipo_carrera,
        }
        for l in legajos
        if l.trabajo_final is None
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def crear(body: TrabajoFinalCreate, db: Session = Depends(get_db), usuario: Usuario = Depends(solo_cpr)):
    legajo = db.get(Legajo, body.legajoId)
    if not legajo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el legajo indicado.")
    if legajo.estado not in (*ESTADOS_CURSANDO, EstadoLegajo.GRADUADO.value):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se registran trabajos finales de estudiantes matriculados.",
        )
    if legajo.trabajo_final:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El estudiante ya tiene un trabajo final registrado.")
    _validar_tipo(legajo, body.tipo)
    _validar_resolucion(body)
    tf = TrabajoFinal(legajo_id=legajo.id)
    _aplicar(tf, body, usuario)
    db.add(tf)
    db.commit()
    db.refresh(tf)
    return _a_dict(tf)


@router.put("/{trabajo_id}")
def actualizar(
    trabajo_id: str, body: TrabajoFinalUpdate, db: Session = Depends(get_db), usuario: Usuario = Depends(solo_cpr)
):
    tf = db.get(TrabajoFinal, trabajo_id)
    if not tf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el trabajo final.")
    _validar_tipo(tf.legajo, body.tipo)
    _validar_resolucion(body)
    _aplicar(tf, body, usuario)
    db.commit()
    db.refresh(tf)
    return _a_dict(tf)


@router.post("/{trabajo_id}/avances")
def registrar_avance(
    trabajo_id: str, body: AvanceCreate, db: Session = Depends(get_db), usuario: Usuario = Depends(solo_cpr)
):
    """Registra un avance (lo usa el semáforo de Doctorado)."""
    tf = db.get(TrabajoFinal, trabajo_id)
    if not tf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el trabajo final.")
    tf.fecha_ultimo_avance = body.fecha or hoy()
    tf.descripcion_ultimo_avance = body.descripcion.strip()
    tf.actualizado_por = usuario.email
    db.commit()
    db.refresh(tf)
    return _a_dict(tf)
