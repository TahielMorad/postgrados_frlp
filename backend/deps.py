"""Dependencias de FastAPI compartidas por todos los routers.

- get_current_user: JWT obligatorio (NFR-S01).
- require_roles: autorización por rol (sin superusuario: cada endpoint lista
  explícitamente los roles que admite). Bloquea a quien todavía tiene la
  contraseña provisoria hasta que la cambie.
- get_legajo_token: token secreto del aspirante (header X-Legajo-Token),
  usado solo por los endpoints del formulario público de inscripción.
- get_borrador_token: token del enlace de un borrador del formulario
  (header X-Borrador-Token).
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


CODIGO_CAMBIAR_PASSWORD = "CAMBIAR_PASSWORD"


def tiene_rol(usuario: Usuario | None, *roles: str) -> bool:
    if not usuario or usuario.debe_cambiar_password:
        return False
    return usuario.rol in roles


def exigir_password_vigente(usuario: Usuario) -> None:
    """403 con código CAMBIAR_PASSWORD si el usuario no cambió la contraseña provisoria."""
    if usuario.debe_cambiar_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "codigo": CODIGO_CAMBIAR_PASSWORD,
                "mensaje": "Antes de continuar tenés que cambiar tu contraseña provisoria.",
            },
        )


def require_roles(*roles: str) -> Callable[..., Usuario]:
    """Dependencia que exige que el usuario tenga alguno de los roles dados."""
    roles = tuple(r.value if isinstance(r, Rol) else r for r in roles)

    def _dependencia(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        exigir_password_vigente(usuario)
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


def get_borrador_token(
    x_borrador_token: str | None = Header(default=None, alias="X-Borrador-Token"),
) -> str | None:
    return x_borrador_token
