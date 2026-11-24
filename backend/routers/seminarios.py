"""Seminarios y planilla del docente (RF-DOC-001/002)."""
import secrets
from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from config import settings
from database import get_db
from deps import get_current_user, require_roles, tiene_rol
from models.asistencia import Asistencia
from models.carrera import Carrera
from models.clase import Clase
from models.cohorte import Cohorte
from models.enums import Rol
from models.inscripcion_seminario import InscripcionSeminario
from models.legajo import Legajo
from models.seminario import Seminario
from models.usuario import Usuario
from schemas.seminario import ClaseCreate, SeminarioCreate, SeminarioUpdate
from services import asistencia_service
from services.seminario_acceso import obtener_seminario_autorizado
from utils import hoy

router = APIRouter(prefix="/seminarios", tags=["Seminarios (docente)"])

coordinacion = require_roles(Rol.COORDINADOR.value)


def _link(seminario: Seminario) -> str:
    return f"{settings.FRONTEND_URL}/docente/{seminario.token_acceso}"


def _a_dict(s: Seminario, incluir_link: bool) -> dict:
    datos = {
        "id": s.id,
        "nombre": s.nombre,
        "codigo": s.codigo,
        "horasCatedra": s.horas_catedra,
        "obligatorio": s.obligatorio,
        "carreraId": s.carrera_id,
        "carrera": s.carrera.nombre if s.carrera else None,
        "cohorteId": s.cohorte_id,
        "cohorte": s.cohorte.nombre if s.cohorte else None,
        "docente": (
            {"id": s.docente.id, "nombre": s.docente.nombre, "email": s.docente.email}
            if s.docente
            else None
        ),
        "fechaInicio": s.fecha_inicio.isoformat() if s.fecha_inicio else None,
        "fechaFin": s.fecha_fin.isoformat() if s.fecha_fin else None,
        "fechaLimiteActas": s.fecha_limite_actas.isoformat() if s.fecha_limite_actas else None,
        "inscriptos": len(s.inscripciones),
    }
    if incluir_link:
        datos["linkAcceso"] = _link(s)
    return datos


def _validar_referencias(db: Session, body: SeminarioCreate) -> None:
    if not db.get(Carrera, body.carreraId):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="La carrera indicada no existe.")
    if not db.get(Cohorte, body.cohorteId):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="La cohorte indicada no existe.")
    if body.docenteId:
        docente = db.get(Usuario, body.docenteId)
        if not docente or docente.rol != Rol.DOCENTE.value:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El docente indicado no existe o no tiene rol docente.",
            )


def _aplicar(s: Seminario, body: SeminarioCreate) -> None:
    s.nombre = body.nombre.strip()
    s.codigo = body.codigo
    s.horas_catedra = body.horasCatedra
    s.carrera_id = body.carreraId
    s.cohorte_id = body.cohorteId
    s.docente_id = body.docenteId
    s.obligatorio = body.obligatorio
    s.fecha_inicio = body.fechaInicio
    s.fecha_fin = body.fechaFin
    s.fecha_limite_actas = body.fechaLimiteActas


@router.get("")
def listar_seminarios(db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """Coordinador: todos. Docente: solo los propios (BR-007)."""
    query = db.query(Seminario).options(
        joinedload(Seminario.carrera), joinedload(Seminario.cohorte), joinedload(Seminario.docente)
    )
    es_coordinacion = tiene_rol(usuario, Rol.COORDINADOR.value)
    if not es_coordinacion:
        if usuario.rol != Rol.DOCENTE.value:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tu rol no tiene acceso a seminarios.")
        query = query.filter(Seminario.docente_id == usuario.id)
    seminarios = query.order_by(Seminario.fecha_inicio.desc().nullslast(), Seminario.nombre).all()
    return [_a_dict(s, es_coordinacion) for s in seminarios]


@router.get("/docentes")
def listar_docentes(db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    docentes = (
        db.query(Usuario)
        .filter(Usuario.rol == Rol.DOCENTE.value, Usuario.activo.is_(True))
        .order_by(Usuario.nombre)
        .all()
    )
    return [{"id": d.id, "nombre": d.nombre, "email": d.email} for d in docentes]


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_seminario(body: SeminarioCreate, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    _validar_referencias(db, body)
    seminario = Seminario(token_acceso=secrets.token_urlsafe(24))
    _aplicar(seminario, body)
    db.add(seminario)
    db.flush()
    asistencia_service.sincronizar_inscripciones(db, seminario)
    db.commit()
    db.refresh(seminario)
    return _a_dict(seminario, True)


@router.put("/{seminario_id}")
def actualizar_seminario(
    seminario_id: str, body: SeminarioUpdate, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)
):
    seminario = db.get(Seminario, seminario_id)
    if not seminario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el seminario.")
    _validar_referencias(db, body)
    _aplicar(seminario, body)
    asistencia_service.sincronizar_inscripciones(db, seminario)
    db.commit()
    db.refresh(seminario)
    return _a_dict(seminario, True)


@router.post("/{seminario_id}/regenerar-link")
def regenerar_link(seminario_id: str, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    """Invalida el link anterior y genera uno nuevo."""
    seminario = db.get(Seminario, seminario_id)
    if not seminario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el seminario.")
    seminario.token_acceso = secrets.token_urlsafe(24)
    db.commit()
    return {"linkAcceso": _link(seminario)}


@router.get("/{seminario_id}/planilla")
def planilla(seminario_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """Planilla de asistencia y notas del seminario (RF-DOC-002/003)."""
    seminario = obtener_seminario_autorizado(db, seminario_id, usuario)
    if asistencia_service.sincronizar_inscripciones(db, seminario):
        db.commit()

    clases = db.query(Clase).filter(Clase.seminario_id == seminario.id).order_by(Clase.fecha, Clase.created_at).all()
    hoy_ = hoy()
    dictadas = sum(1 for c in clases if c.fecha <= hoy_)
    ids_dictadas = {c.id for c in clases if c.fecha <= hoy_}

    asistencias: dict[str, dict[str, bool]] = defaultdict(dict)
    if clases:
        for a in db.query(Asistencia).filter(Asistencia.clase_id.in_([c.id for c in clases])):
            asistencias[a.legajo_id][a.clase_id] = a.presente

    inscripciones = (
        db.query(InscripcionSeminario)
        .join(Legajo, Legajo.id == InscripcionSeminario.legajo_id)
        .options(joinedload(InscripcionSeminario.legajo))
        .filter(InscripcionSeminario.seminario_id == seminario.id)
        .order_by(Legajo.apellido, Legajo.nombre)
        .all()
    )
    estudiantes = []
    for i in inscripciones:
        marcas = asistencias.get(i.legajo_id, {})
        presentes = sum(1 for clase_id, p in marcas.items() if p and clase_id in ids_dictadas)
        estudiantes.append(
            {
                "legajoId": i.legajo_id,
                "nombre": i.legajo.nombre,
                "apellido": i.legajo.apellido,
                "numeroLegajo": i.legajo.numero_legajo,
                "asistencias": {c.id: marcas.get(c.id, False) for c in clases},
                "presentes": presentes,
                "porcentaje": asistencia_service.calcular_porcentaje(presentes, dictadas),
                "nota": float(i.nota) if i.nota is not None else None,
                "estado": i.estado,
            }
        )
    return {
        "seminario": _a_dict(seminario, tiene_rol(usuario, Rol.COORDINADOR.value)),
        "clases": [{"id": c.id, "fecha": c.fecha.isoformat()} for c in clases],
        "clasesDictadas": dictadas,
        "estudiantes": estudiantes,
    }


@router.post("/{seminario_id}/clases", status_code=status.HTTP_201_CREATED)
def registrar_clase(
    seminario_id: str,
    body: ClaseCreate | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """"Registrar clase": nueva columna con fecha de hoy (editable) y todos los
    estudiantes como Ausente por defecto."""
    seminario = obtener_seminario_autorizado(db, seminario_id, usuario)
    asistencia_service.sincronizar_inscripciones(db, seminario)
    clase = Clase(seminario_id=seminario.id, fecha=(body.fecha if body and body.fecha else hoy()))
    db.add(clase)
    db.flush()
    for (legajo_id,) in db.query(InscripcionSeminario.legajo_id).filter(
        InscripcionSeminario.seminario_id == seminario.id
    ):
        db.add(Asistencia(clase_id=clase.id, legajo_id=legajo_id, presente=False))
    db.flush()
    _recalcular_estados(db, seminario.id)
    db.commit()
    return {"id": clase.id, "fecha": clase.fecha.isoformat()}


def _recalcular_estados(db: Session, seminario_id: str) -> None:
    """Una clase nueva cambia el denominador: actualiza los estados con nota."""
    for i in db.query(InscripcionSeminario).filter(
        InscripcionSeminario.seminario_id == seminario_id, InscripcionSeminario.nota.isnot(None)
    ):
        nota = Decimal(i.nota)
        i.estado = asistencia_service.calcular_estado(
            nota, asistencia_service.porcentaje_asistencia(db, seminario_id, i.legajo_id)
        )
