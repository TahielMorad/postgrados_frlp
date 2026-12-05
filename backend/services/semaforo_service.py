"""Semaforización de riesgo académico (RF-GRAD-002, BR-008).

| Tipo            | Duración | Amarillo                          | Rojo                               |
|-----------------|----------|-----------------------------------|------------------------------------|
| Especialización | 730 d    | >50% tiempo + TFI no iniciado     | >75% tiempo + adeuda >=1 seminario |
| Maestría        | 1095 d   | >50% tiempo + sin director        | >80% tiempo + adeuda seminarios    |
| Doctorado       | 1825 d   | >40% tiempo + sin avance          | >70% tiempo + sin fecha CPR        |

El sistema solo asigna AMARILLO y ROJO. El VERDE lo asigna el coordinador.
"""
from dataclasses import dataclass
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models.enums import (
    DURACION_DIAS_POR_TIPO,
    ESTADOS_CURSANDO,
    SEVERIDAD_SEMAFORO,
    EstadoLegajo,
    Semaforo,
    TipoCarrera,
)
from models.legajo import Legajo
from services import asistencia_service, email_service, legajo_workflow
from utils import ahora, hoy


@dataclass(frozen=True)
class DatosSemaforo:
    tipo_carrera: str
    dias_transcurridos: int
    duracion_dias: int
    seminarios_adeudados: int = 0
    tiene_trabajo_final: bool = False
    tiene_director: bool = False
    tiene_avance: bool = False
    tiene_fecha_cpr: bool = False

    @property
    def proporcion(self) -> float:
        if self.duracion_dias <= 0:
            return 0.0
        return self.dias_transcurridos / self.duracion_dias


def calcular_nivel(d: DatosSemaforo) -> str | None:
    """Devuelve ROJO, AMARILLO o None (sin riesgo detectado). Función pura."""
    p = d.proporcion
    if d.tipo_carrera == TipoCarrera.ESPECIALIZACION.value:
        if p > 0.75 and d.seminarios_adeudados >= 1:
            return Semaforo.ROJO.value
        if p > 0.50 and not d.tiene_trabajo_final:
            return Semaforo.AMARILLO.value
    elif d.tipo_carrera == TipoCarrera.MAESTRIA.value:
        if p > 0.80 and d.seminarios_adeudados >= 1:
            return Semaforo.ROJO.value
        if p > 0.50 and not d.tiene_director:
            return Semaforo.AMARILLO.value
    elif d.tipo_carrera == TipoCarrera.DOCTORADO.value:
        if p > 0.70 and not d.tiene_fecha_cpr:
            return Semaforo.ROJO.value
        if p > 0.40 and not d.tiene_avance:
            return Semaforo.AMARILLO.value
    return None


def _fecha_inicio(legajo: Legajo) -> date | None:
    if legajo.fecha_inicio_cursada:
        return legajo.fecha_inicio_cursada
    if legajo.cohorte and legajo.cohorte.fecha_inicio:
        return legajo.cohorte.fecha_inicio
    if legajo.fecha_completado:
        return legajo.fecha_completado.date()
    return None


def datos_de_legajo(db: Session, legajo: Legajo, al: date | None = None) -> DatosSemaforo | None:
    al = al or hoy()
    inicio = _fecha_inicio(legajo)
    tipo = legajo.carrera.tipo if legajo.carrera else legajo.tipo_carrera
    if not inicio or not tipo:
        return None
    duracion = (
        legajo.carrera.duracion_dias if legajo.carrera else DURACION_DIAS_POR_TIPO.get(tipo, 0)
    )
    tf = legajo.trabajo_final
    return DatosSemaforo(
        tipo_carrera=tipo,
        dias_transcurridos=max((al - inicio).days, 0),
        duracion_dias=duracion,
        seminarios_adeudados=asistencia_service.seminarios_adeudados(db, legajo, al),
        tiene_trabajo_final=tf is not None,
        tiene_director=bool(tf and (tf.director or "").strip()),
        tiene_avance=bool(tf and tf.fecha_ultimo_avance),
        tiene_fecha_cpr=bool(tf and tf.fecha_aprobacion_cpr),
    )


def nivel_calculado(db: Session, legajo: Legajo, al: date | None = None) -> str | None:
    datos = datos_de_legajo(db, legajo, al)
    return calcular_nivel(datos) if datos else None


def _sev(nivel: str | None) -> int:
    return SEVERIDAD_SEMAFORO.get(nivel or Semaforo.VERDE.value, 0)


def aplicar_recalculo(db: Session, legajo: Legajo, al: date | None = None) -> tuple[str, str]:
    """Recalcula y aplica el semáforo. Devuelve (anterior, nuevo).

    - Nunca asigna VERDE automáticamente (BR-008).
    - Si el coordinador asignó VERDE manual, se respeta mientras el riesgo
      calculado no empeore respecto del que se "perdonó".
    """
    anterior = legajo.semaforo or Semaforo.VERDE.value
    calculado = nivel_calculado(db, legajo, al)
    nuevo = anterior
    if calculado:
        if legajo.semaforo_manual:
            if _sev(calculado) > _sev(legajo.semaforo_nivel_ignorado):
                nuevo = calculado
                legajo.semaforo_manual = False
                legajo.semaforo_nivel_ignorado = None
        else:
            nuevo = calculado
    legajo.semaforo = nuevo
    legajo.semaforo_actualizado = ahora()

    if nuevo == Semaforo.ROJO.value and anterior != Semaforo.ROJO.value:
        if legajo.estado == EstadoLegajo.ACTIVO.value:
            legajo_workflow.aplicar_transicion(
                db,
                legajo,
                EstadoLegajo.EN_RIESGO.value,
                legajo_workflow.SISTEMA,
                "sistema",
                "Semáforo ROJO por recálculo automático.",
            )
        _notificar_rojo(db, legajo)
    return anterior, nuevo


def _notificar_rojo(db: Session, legajo: Legajo) -> None:
    nombre = f"{legajo.nombre} {legajo.apellido}"
    carrera = legajo.carrera.nombre if legajo.carrera else legajo.carrera_elegida
    email_service.notificar_coordinadores(
        db,
        f"Alerta de riesgo académico: {nombre}",
        f"El estudiante {nombre} (legajo {legajo.numero_legajo or '-'}, {carrera}) pasó a "
        "semáforo ROJO. Revisalo en el panel de alertas.",
        tipo="SEMAFORO_ROJO",
        referencia=legajo.id,
        tras_commit=True,
    )
    email_service.enviar_tras_commit(
        db,
        legajo.email,
        "Seguimiento académico - Posgrado UTN FRLP",
        f"Hola {legajo.nombre}:\n\nDetectamos que tu avance en la carrera está demorado. "
        "La coordinación se va a contactar con vos para acompañarte.",
        tipo="SEMAFORO_ROJO_ESTUDIANTE",
        referencia=legajo.id,
    )


def recalcular_todos(db: Session, al: date | None = None) -> dict:
    legajos = db.query(Legajo).filter(Legajo.estado.in_(ESTADOS_CURSANDO)).all()
    resultado = {"evaluados": len(legajos), "cambios": 0, "nuevosRojos": 0}
    for legajo in legajos:
        anterior, nuevo = aplicar_recalculo(db, legajo, al)
        if anterior != nuevo:
            resultado["cambios"] += 1
            if nuevo == Semaforo.ROJO.value:
                resultado["nuevosRojos"] += 1
    return resultado


def asignar_verde_manual(
    db: Session, legajo: Legajo, coordinador_email: str, comentario: str | None
) -> None:
    """BR-008: solo el coordinador asigna VERDE."""
    if legajo.estado not in ESTADOS_CURSANDO:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se puede ajustar el semáforo de estudiantes activos o en riesgo.",
        )
    legajo.semaforo_nivel_ignorado = nivel_calculado(db, legajo)
    legajo.semaforo = Semaforo.VERDE.value
    legajo.semaforo_manual = True
    legajo.semaforo_actualizado = ahora()
    if legajo.estado == EstadoLegajo.EN_RIESGO.value:
        legajo_workflow.aplicar_transicion(
            db,
            legajo,
            EstadoLegajo.ACTIVO.value,
            legajo_workflow.COORDINADOR,
            coordinador_email,
            comentario or "Semáforo VERDE asignado manualmente por el coordinador.",
        )
