"""Panel de alertas del semáforo (RF-GRAD-002, BR-008)."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from database import get_db
from deps import require_roles
from models.enums import ESTADOS_CURSANDO, Rol, Semaforo
from models.legajo import Legajo
from models.usuario import Usuario
from schemas.graduacion import SemaforoVerdeRequest
from services import semaforo_service

router = APIRouter(prefix="/semaforo", tags=["Semáforo"])

coordinacion = require_roles(Rol.COORDINADOR.value)


@router.get("/alertas")
def alertas(
    nivel: str | None = Query(None, description="ROJO | AMARILLO; vacío = ambos"),
    db: Session = Depends(get_db),
    _: Usuario = Depends(coordinacion),
):
    niveles = [nivel.upper()] if nivel else [Semaforo.ROJO.value, Semaforo.AMARILLO.value]
    legajos = (
        db.query(Legajo)
        .options(joinedload(Legajo.carrera), joinedload(Legajo.cohorte), joinedload(Legajo.trabajo_final))
        .filter(Legajo.estado.in_(ESTADOS_CURSANDO), Legajo.semaforo.in_(niveles))
        .order_by(Legajo.semaforo.desc(), Legajo.apellido)
        .all()
    )
    resultado = []
    for l in legajos:
        datos = semaforo_service.datos_de_legajo(db, l)
        resultado.append(
            {
                "id": l.id,
                "nombre": f"{l.apellido}, {l.nombre}",
                "numeroLegajo": l.numero_legajo,
                "email": l.email,
                "estado": l.estado,
                "semaforo": l.semaforo,
                "carrera": l.carrera.nombre if l.carrera else l.carrera_elegida,
                "tipoCarrera": datos.tipo_carrera if datos else None,
                "cohorte": l.cohorte.nombre if l.cohorte else None,
                "porcentajeTiempo": round(datos.proporcion * 100, 1) if datos else None,
                "seminariosAdeudados": datos.seminarios_adeudados if datos else None,
                "tieneTrabajoFinal": datos.tiene_trabajo_final if datos else False,
                "tieneDirector": datos.tiene_director if datos else False,
                "tieneFechaCpr": datos.tiene_fecha_cpr if datos else False,
                "actualizado": l.semaforo_actualizado.isoformat() if l.semaforo_actualizado else None,
            }
        )
    return resultado


@router.patch("/{legajo_id}/verde")
def asignar_verde(
    legajo_id: str,
    body: SemaforoVerdeRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(coordinacion),
):
    """BR-008: el VERDE solo lo asigna manualmente el coordinador."""
    legajo = db.get(Legajo, legajo_id)
    if not legajo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el legajo indicado.")
    semaforo_service.asignar_verde_manual(db, legajo, usuario.email, body.comentario)
    db.commit()
    return {"id": legajo.id, "semaforo": legajo.semaforo, "estado": legajo.estado}


@router.post("/recalcular")
def recalcular(db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    """Ejecuta ahora el recálculo diario (también corre solo cada madrugada)."""
    resultado = semaforo_service.recalcular_todos(db)
    db.commit()
    return resultado
