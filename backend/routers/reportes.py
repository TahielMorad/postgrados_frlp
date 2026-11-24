"""Dashboard y exportaciones (RF-REP-001/002, RF-CORE-004 exportación)."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from database import get_db
from deps import require_roles
from models.carrera import Carrera
from models.cohorte import Cohorte
from models.enums import Rol
from models.usuario import Usuario
from services import excel_service, reportes_service
from services.legajo_query import FiltrosLegajo, construir_query, nombre_carrera
from utils import hoy

router = APIRouter(prefix="/reportes", tags=["Reportes"])

coordinacion = require_roles(Rol.COORDINADOR.value)

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

NOMBRES_ESTADO = {
    "BORRADOR": "Borrador",
    "PENDIENTE": "Pendiente",
    "EN_REVISION": "En Revisión",
    "OBSERVADO": "Observado",
    "COMPLETADO": "Completado",
    "RECHAZADO": "Rechazado",
    "ACTIVO": "Activo",
    "VENCIDO": "Vencido",
    "GRADUADO": "Graduado",
    "EN_RIESGO": "En Riesgo",
    "BAJA": "Baja",
}


def _descargar(contenido: bytes, nombre: str) -> Response:
    return Response(
        content=contenido,
        media_type=XLSX,
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    return reportes_service.metricas_dashboard(db)


@router.get("/legajos.xlsx")
def exportar_legajos(
    busqueda: Optional[str] = Query(None),
    estado: Optional[str] = Query(None),
    cohorte: Optional[str] = Query(None),
    carrera: Optional[str] = Query(None),
    beca: Optional[str] = Query(None),
    semaforo: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(coordinacion),
):
    """Exporta la búsqueda actual con las columnas del SRS (RF-CORE-004)."""
    filtros = FiltrosLegajo(busqueda, estado, cohorte, carrera, beca, semaforo)
    legajos = construir_query(db, filtros).all()
    filas = (
        [
            l.numero_legajo or "Sin asignar",
            f"{l.apellido}, {l.nombre}",
            l.dni,
            NOMBRES_ESTADO.get(l.estado, l.estado),
            nombre_carrera(l) or "",
            l.fecha_inscripcion.strftime("%Y-%m-%d") if l.fecha_inscripcion else "",
        ]
        for l in legajos
    )
    filtros_legibles = filtros.como_dict()
    if cohorte and (c := db.get(Cohorte, cohorte)):
        filtros_legibles["cohorte"] = c.nombre
    if carrera and (k := db.get(Carrera, carrera)):
        filtros_legibles["carrera"] = k.nombre
    if estado:
        filtros_legibles["estado"] = NOMBRES_ESTADO.get(estado.upper(), estado)
    contenido = excel_service.generar_excel(
        "Legajos",
        ["Nº Legajo", "Apellido y nombre", "DNI", "Estado", "Carrera", "Fecha inscripción"],
        filas,
        filtros_legibles,
        usuario.email,
    )
    return _descargar(contenido, f"legajos-{hoy().isoformat()}.xlsx")


@router.get("/dashboard.xlsx")
def exportar_dashboard(db: Session = Depends(get_db), usuario: Usuario = Depends(coordinacion)):
    datos = reportes_service.metricas_dashboard(db)

    def pct(v):
        return f"{v}%" if v is not None else "-"

    filas = (
        [
            c["nombre"],
            c["inscriptos"],
            c["matriculados"],
            c["activos"],
            c["graduados"],
            c["bajas"],
            pct(c["retencion"]),
            pct(c["desgranamiento"]),
        ]
        for c in datos["cohortes"]
    )
    contenido = excel_service.generar_excel(
        "Estadísticas por cohorte",
        ["Cohorte", "Inscriptos", "Matriculados", "Activos", "Graduados", "Bajas", "Retención", "Desgranamiento"],
        filas,
        {
            "Estudiantes en riesgo (rojo)": str(datos["totales"]["enRiesgo"]),
            "Tiempo promedio de graduación (días)": str(datos["totales"]["tiempoPromedioGraduacionDias"] or "-"),
        },
        usuario.email,
    )
    return _descargar(contenido, f"estadisticas-{hoy().isoformat()}.xlsx")
