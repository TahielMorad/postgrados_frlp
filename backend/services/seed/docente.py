"""Semilla del módulo Docente: seminarios, clases, asistencias y notas."""
import secrets
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from models.asistencia import Asistencia
from models.clase import Clase
from models.inscripcion_seminario import InscripcionSeminario
from models.legajo import Legajo
from models.seminario import Seminario
from models.usuario import Usuario
from services import asistencia_service
from services.seed.core import COHORTE_2024, COHORTE_2025, COHORTE_2026, DOC, ESP, MAE

# (id, nombre, codigo, horas, obligatorio, carrera, cohorte, docente, inicio, fin, actas, clases)
SEMINARIOS = [
    # Cohorte 2026 (docs/SEED_DATA.json)
    ("sem-001", "Metodología de la Investigación", "MET-001", 32, True, ESP, COHORTE_2026, "docente@fenix.test", date(2026, 4, 15), date(2026, 6, 30), date(2026, 7, 10), 6),
    ("sem-002", "Gestión de Proyectos de Software", "GPS-001", 32, True, ESP, COHORTE_2026, "docente@fenix.test", date(2026, 8, 1), date(2026, 11, 20), date(2026, 11, 22), 5),
    ("sem-003", "Arquitectura de Software", "ARQ-001", 48, True, ESP, COHORTE_2026, "m.diaz@frlp.utn.edu.ar", date(2026, 9, 1), date(2026, 12, 15), date(2026, 12, 22), 3),
    ("sem-004", "Seguridad en Sistemas de Información", "SEG-001", 32, False, ESP, COHORTE_2026, "l.jimenez@frlp.utn.edu.ar", date(2026, 10, 1), date(2026, 12, 10), date(2026, 12, 18), 0),
    ("sem-005", "Fundamentos de Tecnología Informática", "FTI-001", 40, True, MAE, COHORTE_2026, "docente@fenix.test", date(2026, 5, 1), date(2026, 12, 1), date(2026, 12, 10), 4),
    # Cohortes anteriores (finalizados)
    ("sem-2024-esp-1", "Ingeniería de Requerimientos", "REQ-024", 32, True, ESP, COHORTE_2024, "docente@fenix.test", date(2024, 4, 1), date(2024, 7, 15), date(2024, 7, 30), 4),
    ("sem-2024-esp-2", "Calidad de Software", "CAL-024", 32, True, ESP, COHORTE_2024, "m.diaz@frlp.utn.edu.ar", date(2024, 8, 1), date(2024, 11, 30), date(2024, 12, 10), 4),
    ("sem-2024-mae-1", "Sistemas Distribuidos", "SD-024", 48, True, MAE, COHORTE_2024, "m.diaz@frlp.utn.edu.ar", date(2024, 4, 1), date(2024, 11, 30), date(2024, 12, 10), 4),
    ("sem-2024-doc-1", "Seminario de Tesis I", "TES-024", 32, True, DOC, COHORTE_2024, "l.jimenez@frlp.utn.edu.ar", date(2024, 4, 1), date(2024, 11, 30), date(2024, 12, 10), 4),
    ("sem-2025-esp-1", "Ingeniería de Requerimientos", "REQ-025", 32, True, ESP, COHORTE_2025, "docente@fenix.test", date(2025, 4, 1), date(2025, 7, 15), date(2025, 7, 30), 4),
    ("sem-2025-esp-2", "Calidad de Software", "CAL-025", 32, True, ESP, COHORTE_2025, "m.diaz@frlp.utn.edu.ar", date(2025, 8, 1), date(2025, 11, 30), date(2025, 12, 10), 4),
    ("sem-2025-mae-1", "Sistemas Distribuidos", "SD-025", 48, True, MAE, COHORTE_2025, "m.diaz@frlp.utn.edu.ar", date(2025, 4, 1), date(2025, 11, 30), date(2025, 12, 10), 4),
]

# Notas de cohortes anteriores: (seminario, dni, cohorte, nota). Sin entrada => 8.
NOTAS_ESPECIALES = {
    ("sem-2024-esp-2", "25333444"): Decimal("3"),  # Castro adeuda -> ROJO
    ("sem-2024-mae-1", "25555666"): Decimal("2"),  # Espinoza adeuda -> ROJO
    ("sem-2025-esp-2", "26444555"): Decimal("3.5"),  # Krause adeuda -> ROJO
}


def _clases(db: Session, seminario: Seminario, cantidad: int) -> list[Clase]:
    if not cantidad or db.query(Clase.id).filter(Clase.seminario_id == seminario.id).first():
        return []
    paso = max(((seminario.fecha_fin or seminario.fecha_inicio) - seminario.fecha_inicio).days // max(cantidad, 1), 7)
    clases = [Clase(seminario_id=seminario.id, fecha=seminario.fecha_inicio + timedelta(days=paso * i)) for i in range(cantidad)]
    db.add_all(clases)
    db.flush()
    return clases


def seed(db: Session) -> None:
    docentes = {u.email: u for u in db.query(Usuario).filter(Usuario.rol == "DOCENTE")}
    for sid, nombre, codigo, horas, oblig, carrera, cohorte, docente, inicio, fin, actas, n_clases in SEMINARIOS:
        if db.get(Seminario, sid):
            continue
        seminario = Seminario(
            id=sid,
            nombre=nombre,
            codigo=codigo,
            horas_catedra=horas,
            obligatorio=oblig,
            carrera_id=carrera,
            cohorte_id=cohorte,
            docente_id=docentes[docente].id if docente in docentes else None,
            token_acceso=secrets.token_urlsafe(24),
            fecha_inicio=inicio,
            fecha_fin=fin,
            fecha_limite_actas=actas,
        )
        db.add(seminario)
        db.flush()
        asistencia_service.sincronizar_inscripciones(db, seminario)
        # Los graduados también cursaron los seminarios de su cohorte.
        for graduado in db.query(Legajo).filter(
            Legajo.cohorte_id == cohorte, Legajo.carrera_id == carrera, Legajo.estado == "GRADUADO"
        ):
            db.add(InscripcionSeminario(seminario_id=sid, legajo_id=graduado.id))
        db.flush()
        clases = _clases(db, seminario, n_clases)
        inscripciones = db.query(InscripcionSeminario).filter(InscripcionSeminario.seminario_id == sid).all()
        finalizado = cohorte != COHORTE_2026 or sid == "sem-001"
        for insc in inscripciones:
            dni = insc.legajo.dni
            nota = NOTAS_ESPECIALES.get((sid, dni), Decimal("8")) if finalizado else None
            for i, clase in enumerate(clases):
                # Todos presentes salvo una ausencia en la última clase.
                db.add(Asistencia(clase_id=clase.id, legajo_id=insc.legajo_id, presente=i < len(clases) - 1 or not finalizado))
            db.flush()
            if nota is not None:
                insc.nota = nota
                asistencia_service.recalcular_estado(db, insc)
    db.flush()

