"""Almacenamiento de PDFs fuera del webroot (RF-CORE-002, NFR-S02)."""
import hashlib
import os
import uuid

from fastapi import HTTPException, UploadFile, status

from config import settings

MAX_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB

MENSAJE_NO_PDF = "Solo se aceptan archivos en formato PDF"
MENSAJE_MUY_GRANDE = "El archivo es demasiado grande. Máximo permitido: 5MB"


def _raiz_storage() -> str:
    return os.path.realpath(os.path.join(settings.STORAGE_PATH, "uploads"))


def guardar_archivo_pdf(legajo_id: str, file: UploadFile) -> dict:
    """Valida y guarda un PDF con nombre UUID. Devuelve los metadatos."""
    filename = os.path.basename(file.filename or "documento.pdf")
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=MENSAJE_NO_PDF)

    file.file.seek(0)
    # Lee como máximo 5MB + 1 byte para no cargar archivos enormes en memoria.
    content = file.file.read(MAX_SIZE_BYTES + 1)
    if len(content) > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=MENSAJE_MUY_GRANDE
        )
    # Verificación por magic bytes, independiente del Content-Type del cliente.
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=MENSAJE_NO_PDF)

    file_id = str(uuid.uuid4())
    upload_dir = os.path.join(_raiz_storage(), legajo_id)
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{file_id}.pdf")
    with open(file_path, "wb") as f:
        f.write(content)

    return {
        "id": file_id,
        "path_storage": file_path,
        "nombre_original": filename,
        "checksum_sha256": hashlib.sha256(content).hexdigest(),
        "tamanio_bytes": len(content),
    }


def ruta_segura(path_storage: str) -> str | None:
    """Devuelve la ruta solo si está dentro del storage (evita path traversal)."""
    real = os.path.realpath(path_storage)
    raiz = _raiz_storage()
    if os.path.commonpath([real, raiz]) != raiz or not os.path.isfile(real):
        return None
    return real


def eliminar_archivo(path_storage: str) -> None:
    real = ruta_segura(path_storage)
    if real:
        os.remove(real)
