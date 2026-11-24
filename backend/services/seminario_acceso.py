"""Control de acceso a seminarios (BR-007: el docente solo ve los suyos)."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from deps import tiene_rol
from models.enums import Rol
from models.seminario import Seminario
from models.usuario import Usuario


def obtener_seminario_autorizado(db: Session, seminario_id: str, usuario: Usuario) -> Seminario:
    seminario = db.get(Seminario, seminario_id)
    if not seminario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos el seminario.")
    if tiene_rol(usuario, Rol.COORDINADOR.value):
        return seminario
    if usuario.rol == Rol.DOCENTE.value and seminario.docente_id == usuario.id:
        return seminario
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Solo podés acceder a los seminarios que tenés asignados.",
    )
