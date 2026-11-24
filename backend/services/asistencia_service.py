"""Asistencia y calificaciones de seminarios (RF-DOC-002/003, BR-002/003)."""
from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from models.asistencia import Asistencia
from models.clase import Clase
from models.enums import ESTADOS_CURSANDO, EstadoSeminario
from models.inscripcion_seminario import InscripcionSeminario
from models.legajo import Legajo
from models.seminario import Seminario
from utils import hoy

ASISTENCIA_MINIMA = 75.0  # BR-003
NOTA_MINIMA_APROBACION = Decimal("4")
MENSAJE_NOTA_INVALIDA = (
    "La nota debe ser un número entre 1 y 10 con hasta 1 decimal (ej: 7 o 7.5)"
)


def validar_nota(valor) -> Decimal:
    """RF-DOC-003: solo valores numéricos 1-10 con hasta 1 decimal."""
    if isinstance(valor, bool) or valor is None:
        raise ValueError(MENSAJE_NOTA_INVALIDA)
    texto = str(valor).strip().replace(",", ".")
    try:
        nota = Decimal(texto)
    except InvalidOperation as exc:
        raise ValueError(MENSAJE_NOTA_INVALIDA) from exc
    if not nota.is_finite() or nota < 1 or nota > 10:
        raise ValueError(MENSAJE_NOTA_INVALIDA)
    if nota.as_tuple().exponent < -1 and nota != nota.quantize(Decimal("0.1")):
        raise ValueError(MENSAJE_NOTA_INVALIDA)
    return nota.quantize(Decimal("0.1"))


def calcular_porcentaje(presentes: int, dictadas: int) -> float | None:
    """BR-002: presentes / clases dictadas hasta hoy × 100."""
    if dictadas <= 0:
        return None
    return round(presentes / dictadas * 100, 1)


def calcular_estado(nota: Decimal | None, porcentaje: float | None) -> str:
    """BR-003: Aprobado = asistencia >= 75% AND nota >= 4."""
    if nota is None:
        return EstadoSeminario.CURSANDO.value
    if nota < NOTA_MINIMA_APROBACION:
        return EstadoSeminario.DESAPROBADO.value
    if porcentaje is not None and porcentaje >= ASISTENCIA_MINIMA:
        return EstadoSeminario.APROBADO.value
    return EstadoSeminario.DESAPROBADO.value


def sincronizar_inscripciones(db: Session, seminario: Seminario) -> int:
    """Inscribe a los estudiantes activos de la carrera y cohorte del seminario."""
    legajos = (
        db.query(Legajo.id)
        .filter(
            Legajo.cohorte_id == seminario.cohorte_id,
            or_(
                Legajo.carrera_id == seminario.carrera_id,
                Legajo.carrera_secundaria_id == seminario.carrera_id,
            ),
            Legajo.estado.in_(ESTADOS_CURSANDO),
        )
        .all()
    )
    ya = {
        i[0]
        for i in db.query(InscripcionSeminario.legajo_id).filter(
            InscripcionSeminario.seminario_id == seminario.id
        )
    }
    nuevos = 0
    for (legajo_id,) in legajos:
        if legajo_id not in ya:
            db.add(InscripcionSeminario(seminario_id=seminario.id, legajo_id=legajo_id))
            nuevos += 1
    if nuevos:
        db.flush()
    return nuevos


def clases_dictadas(db: Session, seminario_id: str, al: date | None = None) -> int:
    al = al or hoy()
    return (
        db.query(func.count(Clase.id))
        .filter(Clase.seminario_id == seminario_id, Clase.fecha <= al)
        .scalar()
        or 0
    )


def presentes(db: Session, seminario_id: str, legajo_id: str, al: date | None = None) -> int:
    al = al or hoy()
    return (
        db.query(func.count(Asistencia.id))
        .join(Clase, Clase.id == Asistencia.clase_id)
        .filter(
            Clase.seminario_id == seminario_id,
            Clase.fecha <= al,
            Asistencia.legajo_id == legajo_id,
            Asistencia.presente.is_(True),
        )
        .scalar()
        or 0
    )


def porcentaje_asistencia(db: Session, seminario_id: str, legajo_id: str) -> float | None:
    return calcular_porcentaje(
        presentes(db, seminario_id, legajo_id), clases_dictadas(db, seminario_id)
    )


def recalcular_estado(db: Session, inscripcion: InscripcionSeminario) -> str:
    porcentaje = porcentaje_asistencia(db, inscripcion.seminario_id, inscripcion.legajo_id)
    nota = Decimal(inscripcion.nota) if inscripcion.nota is not None else None
    inscripcion.estado = calcular_estado(nota, porcentaje)
    return inscripcion.estado


def seminarios_adeudados(db: Session, legajo: Legajo, al: date | None = None) -> int:
    """Seminarios obligatorios ya finalizados (o desaprobados) que el
    estudiante no aprobó. Lo usa el semáforo (RF-GRAD-002)."""
    al = al or hoy()
    filas = (
        db.query(InscripcionSeminario.estado, Seminario.fecha_fin)
        .join(Seminario, Seminario.id == InscripcionSeminario.seminario_id)
        .filter(InscripcionSeminario.legajo_id == legajo.id, Seminario.obligatorio.is_(True))
        .all()
    )
    adeudados = 0
    for estado, fecha_fin in filas:
        if estado == EstadoSeminario.APROBADO.value:
            continue
        if estado == EstadoSeminario.DESAPROBADO.value or (fecha_fin and fecha_fin < al):
            adeudados += 1
    return adeudados


def aprobo_todos_los_obligatorios(db: Session, legajo: Legajo) -> bool:
    """Requisito académico para graduar: hay seminarios obligatorios de su
    carrera/cohorte y los aprobó todos."""
    obligatorios = (
        db.query(Seminario.id)
        .filter(
            Seminario.cohorte_id == legajo.cohorte_id,
            Seminario.carrera_id == legajo.carrera_id,
            Seminario.obligatorio.is_(True),
        )
        .all()
    )
    if not obligatorios:
        return False
    ids = [s[0] for s in obligatorios]
    aprobados = (
        db.query(func.count(InscripcionSeminario.id))
        .filter(
            InscripcionSeminario.legajo_id == legajo.id,
            InscripcionSeminario.seminario_id.in_(ids),
            InscripcionSeminario.estado == EstadoSeminario.APROBADO.value,
        )
        .scalar()
    )
    return aprobados == len(ids)
