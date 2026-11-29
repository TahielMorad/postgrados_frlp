"""Entregas del trabajo final: el alumno sube versiones en PDF y el CPR las
corrige (RF-GRAD-001). El alta y los datos del trabajo final siguen siendo
solo del CPR (BR-004); acá el alumno solo adjunta versiones.

Los PDFs se guardan fuera del webroot y se descargan únicamente por estos
endpoints, con validación de permisos (NFR-S02).
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from deps import exigir_password_vigente, get_current_user, require_roles
from models.entrega_trabajo_final import EntregaTrabajoFinal
from models.enums import ESTADOS_CURSANDO, EstadoEntrega, Rol
from models.legajo import Legajo
from models.trabajo_final import TrabajoFinal
from models.usuario import Usuario
from services import email_service, plantillas_email
from services.file_storage_service import guardar_archivo_pdf, ruta_segura
from utils import ahora, hoy

router = APIRouter(tags=["Trabajo final: entregas"])

solo_alumno = require_roles(Rol.ALUMNO.value)
solo_cpr = require_roles(Rol.CPR.value)
lectura = require_roles(Rol.CPR.value, Rol.COORDINADOR.value)

ESTADOS_CORRECCION = (EstadoEntrega.OBSERVADA.value, EstadoEntrega.APROBADA.value)


def entrega_a_dict(e: EntregaTrabajoFinal) -> dict:
    return {
        "id": e.id,
        "version": e.version,
        "estado": e.estado,
        "nombreOriginal": e.nombre_original,
        "tamanioBytes": e.tamanio_bytes,
        "comentarioAlumno": e.comentario_alumno,
        "fechaSubida": e.fecha_subida.isoformat() if e.fecha_subida else None,
        "devolucionCpr": e.devolucion_cpr,
        "corregidoPor": e.corregido_por,
        "fechaCorreccion": e.fecha_correccion.isoformat() if e.fecha_correccion else None,
        "tieneCorreccionPdf": bool(e.path_correccion),
        "nombreCorreccion": e.nombre_correccion,
    }


def ultima_entrega(tf: TrabajoFinal) -> EntregaTrabajoFinal | None:
    return tf.entregas[-1] if tf.entregas else None


def _legajo_del_alumno(db: Session, usuario: Usuario) -> Legajo:
    legajo = db.get(Legajo, usuario.legajo_id) if usuario.legajo_id else None
    if not legajo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no está vinculado a un legajo. Consultá con la coordinación.",
        )
    return legajo


def _nombre(legajo: Legajo) -> str:
    return f"{legajo.nombre} {legajo.apellido}"


# ── Alumno ─────────────────────────────────────────────────────────────────

@router.get("/alumno/trabajo-final")
def mi_trabajo_final(db: Session = Depends(get_db), usuario: Usuario = Depends(solo_alumno)):
    """Trabajo final del alumno con el historial de entregas y correcciones."""
    legajo = _legajo_del_alumno(db, usuario)
    tf = legajo.trabajo_final
    ultima = ultima_entrega(tf) if tf else None
    puede, motivo = _puede_entregar(legajo, tf, ultima)
    return {
        "legajo": {
            "numeroLegajo": legajo.numero_legajo,
            "estado": legajo.estado,
            "carrera": legajo.carrera.nombre if legajo.carrera else legajo.carrera_elegida,
        },
        "trabajoFinal": (
            {
                "id": tf.id,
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
        "entregas": [entrega_a_dict(e) for e in reversed(tf.entregas)] if tf else [],
        "puedeEntregar": puede,
        "motivoNoPuedeEntregar": motivo,
    }


def _puede_entregar(
    legajo: Legajo, tf: TrabajoFinal | None, ultima: EntregaTrabajoFinal | None
) -> tuple[bool, str | None]:
    if legajo.estado not in ESTADOS_CURSANDO:
        return False, "Solo los estudiantes matriculados pueden subir el trabajo final."
    if not tf:
        return False, "El CPR todavía no registró tu trabajo final. Consultá con la Comisión de Posgrado."
    if tf.fecha_aprobacion_cpr:
        return False, "Tu trabajo final ya fue aprobado por el CPR."
    if ultima and ultima.estado == EstadoEntrega.EN_CORRECCION.value:
        return False, "Tu última entrega está en corrección. Esperá la devolución del CPR."
    if ultima and ultima.estado == EstadoEntrega.APROBADA.value:
        return False, "Tu última entrega fue aprobada. El CPR registrará la resolución."
    return True, None


@router.post("/alumno/trabajo-final/entregas", status_code=status.HTTP_201_CREATED)
def subir_entrega(
    file: UploadFile = File(...),
    comentario: str | None = Form(default=None, max_length=1000),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_alumno),
):
    """Sube una nueva versión (PDF de hasta 5MB) y avisa a la Comisión por email."""
    legajo = _legajo_del_alumno(db, usuario)
    tf = legajo.trabajo_final
    puede, motivo = _puede_entregar(legajo, tf, ultima_entrega(tf) if tf else None)
    if not puede:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=motivo)

    archivo = guardar_archivo_pdf(legajo.id, file)
    version = (ultima_entrega(tf).version if tf.entregas else 0) + 1
    comentario = (comentario or "").strip() or None
    entrega = EntregaTrabajoFinal(
        id=archivo["id"],
        trabajo_final_id=tf.id,
        version=version,
        path_storage=archivo["path_storage"],
        nombre_original=archivo["nombre_original"],
        checksum_sha256=archivo["checksum_sha256"],
        tamanio_bytes=archivo["tamanio_bytes"],
        comentario_alumno=comentario,
        estado=EstadoEntrega.EN_CORRECCION.value,
    )
    db.add(entrega)
    # Una entrega cuenta como avance (semáforo de Doctorado, RF-GRAD-002).
    tf.fecha_ultimo_avance = hoy()
    tf.descripcion_ultimo_avance = f"Entrega del alumno: versión {version}"
    tf.actualizado_por = usuario.email

    asunto, cuerpo = plantillas_email.entrega_recibida_cpr(
        _nombre(legajo), legajo.numero_legajo, tf.titulo, version, comentario
    )
    email_service.notificar_rol(
        db, Rol.CPR.value, asunto, cuerpo, "ENTREGA_TF_RECIBIDA", entrega.id, tras_commit=True
    )
    db.commit()
    db.refresh(entrega)
    return {
        **entrega_a_dict(entrega),
        "mensaje": f"Recibimos la versión {version}. Te avisaremos por email cuando el CPR la corrija.",
    }


# ── CPR / Coordinación ─────────────────────────────────────────────────────

@router.get("/trabajos-finales/{trabajo_id}/entregas")
def listar_entregas(trabajo_id: str, db: Session = Depends(get_db), _: Usuario = Depends(lectura)):
    tf = db.get(TrabajoFinal, trabajo_id)
    if not tf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el trabajo final.")
    return [entrega_a_dict(e) for e in reversed(tf.entregas)]


@router.patch("/trabajos-finales/entregas/{entrega_id}/correccion")
def corregir_entrega(
    entrega_id: str,
    estado: str = Form(...),
    devolucion: str | None = Form(default=None, max_length=5000),
    file: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(solo_cpr),
):
    """El CPR marca la entrega como OBSERVADA o APROBADA, deja la devolución
    y opcionalmente adjunta un PDF corregido. El alumno recibe un email."""
    entrega = db.get(EntregaTrabajoFinal, entrega_id)
    if not entrega:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos la entrega.")
    estado = (estado or "").strip().upper()
    if estado not in ESTADOS_CORRECCION:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El resultado de la corrección tiene que ser OBSERVADA o APROBADA.",
        )
    if entrega.estado != EstadoEntrega.EN_CORRECCION.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Esta entrega ya fue corregida.")
    devolucion = (devolucion or "").strip() or None
    if estado == EstadoEntrega.OBSERVADA.value and not devolucion:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Para observar una entrega escribí la devolución para el alumno.",
        )

    tf = entrega.trabajo_final
    legajo = tf.legajo
    if file is not None and file.filename:
        archivo = guardar_archivo_pdf(legajo.id, file)
        entrega.path_correccion = archivo["path_storage"]
        entrega.nombre_correccion = archivo["nombre_original"]
        entrega.checksum_correccion = archivo["checksum_sha256"]
    entrega.estado = estado
    entrega.devolucion_cpr = devolucion
    entrega.corregido_por = usuario.email
    entrega.fecha_correccion = ahora()
    tf.actualizado_por = usuario.email

    asunto, cuerpo = plantillas_email.entrega_corregida_alumno(
        legajo.nombre, tf.titulo, entrega.version, estado, devolucion, bool(entrega.path_correccion)
    )
    email_service.enviar_tras_commit(
        db, legajo.email, asunto, cuerpo, "ENTREGA_TF_CORREGIDA", entrega.id
    )
    db.commit()
    db.refresh(entrega)
    return entrega_a_dict(entrega)


# ── Descarga (alumno dueño, CPR o coordinación) ────────────────────────────

def _autorizar_descarga(db: Session, entrega_id: str, usuario: Usuario) -> EntregaTrabajoFinal:
    exigir_password_vigente(usuario)
    entrega = db.get(EntregaTrabajoFinal, entrega_id)
    if not entrega:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos la entrega.")
    es_duenio = (
        usuario.rol == Rol.ALUMNO.value and usuario.legajo_id == entrega.trabajo_final.legajo_id
    )
    if not (es_duenio or usuario.rol in (Rol.CPR.value, Rol.COORDINADOR.value)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tenés permiso para ver esta entrega.",
        )
    return entrega


def _servir(path: str | None, nombre: str | None) -> FileResponse:
    ruta = ruta_segura(path) if path else None
    if not ruta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El archivo no está disponible en el almacenamiento.",
        )
    return FileResponse(
        path=ruta,
        filename=nombre or "trabajo-final.pdf",
        media_type="application/pdf",
        content_disposition_type="inline",
    )


@router.get("/entregas/{entrega_id}/archivo")
def descargar_entrega(
    entrega_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)
):
    entrega = _autorizar_descarga(db, entrega_id, usuario)
    return _servir(entrega.path_storage, entrega.nombre_original)


@router.get("/entregas/{entrega_id}/correccion")
def descargar_correccion(
    entrega_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)
):
    entrega = _autorizar_descarga(db, entrega_id, usuario)
    return _servir(entrega.path_correccion, entrega.nombre_correccion or "correccion.pdf")
