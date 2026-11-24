from pydantic import BaseModel


class DocumentoResponse(BaseModel):
    id: str
    tipo: str
    nombre: str
    nombreOriginal: str | None = None
    tamanioBytes: int | None = None
    checksumSha256: str | None = None
    fechaSubida: str | None = None
