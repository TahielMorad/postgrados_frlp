"""Búsqueda/filtrado de legajos (RF-CORE-004), compartido por el listado y
la exportación a Excel."""
from dataclasses import dataclass

from sqlalchemy import or_
from sqlalchemy.orm import Query, Session, joinedload

from models.enums import NOMBRES_DOCUMENTO
from models.legajo import Legajo
from schemas.legajo import LegajoResponse


@dataclass
class FiltrosLegajo:
    busqueda: str | None = None
    estado: str | None = None
    cohorte: str | None = None  # id de cohorte
    carrera: str | None = None  # id de carrera
    beca: str | None = None  # "SI" | "NO"
    semaforo: str | None = None

    def como_dict(self) -> dict[str, str]:
        return {k: v for k, v in self.__dict__.items() if v}


def construir_query(db: Session, f: FiltrosLegajo) -> Query:
    query = db.query(Legajo).options(
        joinedload(Legajo.cohorte), joinedload(Legajo.carrera)
    )
    if f.busqueda and f.busqueda.strip():
        termino = f.busqueda.strip()
        if termino.isascii() and termino.isdigit():
            # Búsqueda por DNI exacta: usa el índice (NFR-P03 < 2 seg). Se prueba
            # también sin ceros a la izquierda, que es como se guarda el DNI.
            query = query.filter(Legajo.dni.in_({termino, termino.lstrip("0")}))
        else:
            patron = f"%{termino}%"
            query = query.filter(
                or_(
                    Legajo.apellido.ilike(patron),
                    Legajo.nombre.ilike(patron),
                    Legajo.email.ilike(patron),
                    Legajo.numero_legajo.ilike(patron),
                )
            )
    if f.estado:
        query = query.filter(Legajo.estado == f.estado.upper())
    if f.cohorte:
        query = query.filter(Legajo.cohorte_id == f.cohorte)
    if f.carrera:
        query = query.filter(
            or_(Legajo.carrera_id == f.carrera, Legajo.carrera_secundaria_id == f.carrera)
        )
    if f.beca:
        valor = f.beca.strip().upper()
        if valor in ("SI", "SÍ", "TRUE"):
            query = query.filter(Legajo.solicita_beca.is_(True))
        elif valor in ("NO", "FALSE"):
            query = query.filter(or_(Legajo.solicita_beca.is_(False), Legajo.solicita_beca.is_(None)))
    if f.semaforo:
        query = query.filter(Legajo.semaforo == f.semaforo.upper())
    return query.order_by(Legajo.fecha_inscripcion.desc(), Legajo.apellido)


def nombre_carrera(legajo: Legajo) -> str | None:
    return legajo.carrera.nombre if legajo.carrera else legajo.carrera_elegida


def a_response(legajo: Legajo) -> LegajoResponse:
    return LegajoResponse(
        id=legajo.id,
        numeroLegajo=legajo.numero_legajo,
        numeroSeguimiento=legajo.numero_seguimiento,
        dni=legajo.dni,
        apellido=legajo.apellido,
        nombre=legajo.nombre,
        email=legajo.email,
        estado=legajo.estado,
        cohorte=legajo.cohorte.nombre if legajo.cohorte else None,
        cohorteId=legajo.cohorte_id,
        carrera=nombre_carrera(legajo),
        carreraId=legajo.carrera_id,
        tipoCarrera=legajo.carrera.tipo if legajo.carrera else legajo.tipo_carrera,
        tieneBeca=bool(legajo.solicita_beca),
        semaforo=legajo.semaforo or "VERDE",
        fechaInscripcion=(
            legajo.fecha_inscripcion.strftime("%Y-%m-%d") if legajo.fecha_inscripcion else ""
        ),
    )


def documento_a_dict(d) -> dict:
    return {
        "id": d.id,
        "tipo": d.tipo,
        "nombre": NOMBRES_DOCUMENTO.get(d.tipo, d.tipo),
        "nombreOriginal": d.nombre_original,
        "tamanioBytes": d.tamanio_bytes,
        "checksumSha256": d.checksum_sha256,
        "fechaSubida": d.fecha_subida.isoformat() if d.fecha_subida else None,
    }
