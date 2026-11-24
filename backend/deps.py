"""Dependencias de FastAPI compartidas por todos los routers.

- get_current_user: JWT obligatorio (NFR-S01).
- require_roles: autorización por rol. ADMIN pasa siempre.
- get_legajo_token: token secreto del aspirante (header X-Legajo-Token),
  usado solo por los endpoints del formulario público de inscripción.
"""
from typing import Callable

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database import get_db
from models.enums import Rol
from models.usuario import Usuario
from security import decode_access_token

security_scheme = HTTPBearer(auto_error=False)


def _usuario_desde_credenciales(
    credentials: HTTPAuthorizationCredentials | None, db: Session
) -> Usuario | None:
    if not credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tu sesión no es válida o expiró. Volvé a iniciar sesión.",
        )
    usuario = db.query(Usuario).filter(Usuario.id == payload["sub"]).first()
    if not usuario or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No encontramos tu usuario o está deshabilitado.",
        )
    return usuario


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    usuario = _usuario_desde_credenciales(credentials, db)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Necesitás iniciar sesión para acceder a este recurso.",
        )
    return usuario


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> Usuario | None:
    return _usuario_desde_credenciales(credentials, db)


def tiene_rol(usuario: Usuario | None, *roles: str) -> bool:
    if not usuario:
        return False
    return usuario.rol == Rol.ADMIN.value or usuario.rol in roles


def require_roles(*roles: str) -> Callable[..., Usuario]:
    """Dependencia que exige que el usuario tenga alguno de los roles dados."""

    def _dependencia(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        if not tiene_rol(usuario, *roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tu rol no tiene permisos para realizar esta acción.",
            )
        return usuario

    return _dependencia


def get_legajo_token(
    x_legajo_token: str | None = Header(default=None, alias="X-Legajo-Token"),
) -> str | None:
    return x_legajo_token
