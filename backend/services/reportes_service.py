"""Métricas del dashboard (RF-REP-001). Todas las agregaciones se hacen en
la base con GROUP BY para cumplir NFR-P04 (< 3 seg con 3 cohortes)."""
from collections import defaultdict

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from models.cohorte import Cohorte
from models.enums import ESTADOS_CURSANDO, Semaforo
from models.enums import EstadoLegajo as E
from models.legajo import Legajo

MATRICULADOS = (E.ACTIVO.value, E.EN_RIESGO.value, E.GRADUADO.value, E.BAJA.value)
RETENIDOS = (E.ACTIVO.value, E.EN_RIESGO.value, E.GRADUADO.value)


def _porcentaje(parte: int, total: int) -> float | None:
    return round(parte / total * 100, 1) if total else None


def metricas_dashboard(db: Session) -> dict:
    conteos = (
        db.query(Legajo.cohorte_id, Legajo.estado, func.count(Legajo.id))
        .group_by(Legajo.cohorte_id, Legajo.estado)
        .all()
    )
    por_cohorte: dict[str | None, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    distribucion: dict[str, int] = defaultdict(int)
    for cohorte_id, estado, n in conteos:
        por_cohorte[cohorte_id][estado] += n
        distribucion[estado] += n

    cohortes = db.query(Cohorte).order_by(Cohorte.anio).all()
    filas = []
    for c in cohortes:
        e = por_cohorte.get(c.id, {})
        inscriptos = sum(n for est, n in e.items() if est != E.BORRADOR.value)
        matriculados = sum(e.get(x, 0) for x in MATRICULADOS)
        retenidos = sum(e.get(x, 0) for x in RETENIDOS)
        bajas = e.get(E.BAJA.value, 0)
        filas.append(
            {
                "id": c.id,
                "nombre": c.nombre,
                "anio": c.anio,
                "inscriptos": inscriptos,
                "matriculados": matriculados,
                "activos": e.get(E.ACTIVO.value, 0) + e.get(E.EN_RIESGO.value, 0),
                "graduados": e.get(E.GRADUADO.value, 0),
                "bajas": bajas,
                "retencion": _porcentaje(retenidos, matriculados),
                "desgranamiento": _porcentaje(bajas, matriculados),
            }
        )

    semaforo = dict(
        db.query(Legajo.semaforo, func.count(Legajo.id))
        .filter(Legajo.estado.in_(ESTADOS_CURSANDO))
        .group_by(Legajo.semaforo)
        .all()
    )

    graduados = (
        db.query(Legajo.fecha_inicio_cursada, Legajo.fecha_graduacion)
        .filter(
            Legajo.estado == E.GRADUADO.value,
            Legajo.fecha_inicio_cursada.isnot(None),
            Legajo.fecha_graduacion.isnot(None),
        )
        .all()
    )
    dias = [(g - i).days for i, g in graduados]
    promedio_dias = round(sum(dias) / len(dias)) if dias else None

    en_riesgo = (
        db.query(Legajo)
        .options(joinedload(Legajo.cohorte), joinedload(Legajo.carrera))
        .filter(Legajo.estado.in_(ESTADOS_CURSANDO), Legajo.semaforo == Semaforo.ROJO.value)
        .order_by(Legajo.apellido)
        .limit(50)
        .all()
    )

    total_matriculados = sum(f["matriculados"] for f in filas)
    total_retenidos = sum(distribucion.get(x, 0) for x in RETENIDOS)
    return {
        "cohortes": filas,
        "totales": {
            "inscriptos": sum(f["inscriptos"] for f in filas),
            "activos": distribucion.get(E.ACTIVO.value, 0) + distribucion.get(E.EN_RIESGO.value, 0),
            "graduados": distribucion.get(E.GRADUADO.value, 0),
            "bajas": distribucion.get(E.BAJA.value, 0),
            "enRiesgo": semaforo.get(Semaforo.ROJO.value, 0),
            "retencion": _porcentaje(total_retenidos, total_matriculados),
            "tiempoPromedioGraduacionDias": promedio_dias,
        },
        "semaforo": {s.value: semaforo.get(s.value, 0) for s in Semaforo},
        "distribucionEstados": dict(distribucion),
        "estudiantesEnRiesgo": [
            {
                "id": l.id,
                "nombre": f"{l.apellido}, {l.nombre}",
                "numeroLegajo": l.numero_legajo,
                "cohorte": l.cohorte.nombre if l.cohorte else None,
                "carrera": l.carrera.nombre if l.carrera else l.carrera_elegida,
            }
            for l in en_riesgo
        ],
    }
