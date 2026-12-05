"""Documentación del legajo (RF-CORE-002, NFR-S02).

Los PDFs se guardan fuera del webroot y solo se acceden por
GET /api/v1/documentos/{id}/download con validación de permisos:
- el coordinador (JWT), o
- el aspirante dueño del legajo (header X-Legajo-Token).
"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from deps import get_legajo_token, get_optional_user, tiene_rol
from models.documento import Documento
from models.enums import Rol, TipoDocumento
from models.legajo import Legajo
from models.usuario import Usuario
from services import inscripcion_service
from services.file_storage_service import eliminar_archivo, guardar_archivo_pdf, ruta_segura
from services.legajo_query import documento_a_dict

router = APIRouter(tags=["Documentos"])

ESTADOS_EDITABLES = ("BORRADOR", "OBSERVADO")


def _autorizar(legajo: Legajo, usuario: Usuario | None, token: str | None) -> str:
    """Devuelve 'COORDINADOR' o 'ASPIRANTE' según quién accede, o 403."""
    if tiene_rol(usuario, Rol.COORDINADOR.value):
        return "COORDINADOR"
    if inscripcion_service.autorizar_aspirante(legajo, token):
        return "ASPIRANTE"
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No tenés permiso para acceder a los documentos de este legajo.",
    )


def _legajo(db: Session, legajo_id: str) -> Legajo:
    legajo = db.get(Legajo, legajo_id)
    if not legajo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el legajo indicado.")
    return legajo


@router.post("/legajos/{legajo_id}/documentos", status_code=status.HTTP_201_CREATED)
def subir_documento(
    legajo_id: str,
    file: UploadFile = File(...),
    tipo: TipoDocumento = Form(...),
    db: Session = Depends(get_db),
    usuario: Usuario | None = Depends(get_optional_user),
    token: str | None = Depends(get_legajo_token),
):
    """Adjunta (o reemplaza) un PDF de hasta 5MB. Se guarda con nombre UUID
    y se registra legajo_id, tipo, path, checksum SHA-256 y fecha."""
    legajo = _legajo(db, legajo_id)
    quien = _autorizar(legajo, usuario, token)
    if quien == "ASPIRANTE" and legajo.estado not in ESTADOS_EDITABLES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tu preinscripción ya fue enviada; no se pueden modificar los documentos.",
        )

    resultado = guardar_archivo_pdf(legajo_id, file)
    try:
        documento = (
            db.query(Documento)
            .filter(Documento.legajo_id == legajo_id, Documento.tipo == tipo.value)
            .first()
        )
        anterior_path = documento.path_storage if documento else None
        if not documento:
            documento = Documento(id=resultado["id"], legajo_id=legajo_id, tipo=tipo.value)
            db.add(documento)
        documento.path_storage = resultado["path_storage"]
        documento.nombre_original = resultado["nombre_original"]
        documento.checksum_sha256 = resultado["checksum_sha256"]
        documento.tamanio_bytes = resultado["tamanio_bytes"]
        db.commit()
    except Exception as exc:
        db.rollback()
        eliminar_archivo(resultado["path_storage"])
        if isinstance(exc, IntegrityError):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya se está subiendo otro documento de este tipo. Reintentá en unos segundos.",
            ) from exc
        raise
    db.refresh(documento)
    if anterior_path:
        eliminar_archivo(anterior_path)

    return {**documento_a_dict(documento), "mensaje": "El documento se guardó correctamente."}


@router.get("/legajos/{legajo_id}/documentos")
def listar_documentos(
    legajo_id: str,
    db: Session = Depends(get_db),
    usuario: Usuario | None = Depends(get_optional_user),
    token: str | None = Depends(get_legajo_token),
):
    legajo = _legajo(db, legajo_id)
    _autorizar(legajo, usuario, token)
    return [documento_a_dict(d) for d in legajo.documentos]


@router.get("/documentos/{documento_id}/download")
def descargar_documento(
    documento_id: str,
    db: Session = Depends(get_db),
    usuario: Usuario | None = Depends(get_optional_user),
    token: str | None = Depends(get_legajo_token),
):
    """Único acceso a los PDFs (NFR-S02). Se sirve inline para la vista previa."""
    documento = db.get(Documento, documento_id)
    if not documento:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el documento.")
    if not usuario and not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Necesitás iniciar sesión para descargar documentos.",
        )
    _autorizar(documento.legajo, usuario, token)
    ruta = ruta_segura(documento.path_storage)
    if not ruta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El archivo del documento no está disponible en el almacenamiento.",
        )
    return FileResponse(
        path=ruta,
        filename=documento.nombre_original or "documento.pdf",
        media_type="application/pdf",
        content_disposition_type="inline",
    )
