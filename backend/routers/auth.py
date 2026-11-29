from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from deps import get_current_user
from models.enums import Rol
from models.seminario import Seminario
from models.usuario import Usuario
from rate_limit import limiter
from schemas.auth import (
    CambiarPasswordRequest,
    DocenteLinkRequest,
    LoginRequest,
    LoginResponse,
    UsuarioResponse,
)
from security import create_access_token, get_password_hash, verify_password

router = APIRouter(prefix="/auth", tags=["Auth"])

# Re-export para compatibilidad con imports existentes.
__all__ = ["router", "get_current_user"]


def _respuesta(usuario: Usuario, seminario_id: str | None = None) -> LoginResponse:
    token = create_access_token(
        subject=usuario.id,
        rol=usuario.rol,
        nombre=usuario.nombre,
        extra={"sem": seminario_id} if seminario_id else None,
    )
    return LoginResponse(
        accessToken=token,
        usuario=UsuarioResponse.model_validate(usuario),
        seminarioId=seminario_id,
    )


@router.post("/login", response_model=LoginResponse)
@limiter.limit("30/minute")
def login(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    """Autentica a un usuario y devuelve su token JWT."""
    email_norm = body.email.strip().lower()
    usuario = db.query(Usuario).filter(Usuario.email == email_norm).first()
    if not usuario or not usuario.activo or not verify_password(body.password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas. Verificá tu correo y contraseña.",
        )
    return _respuesta(usuario)


@router.post("/docente-link", response_model=LoginResponse)
@limiter.limit("30/minute")
def acceso_docente_por_link(
    request: Request, body: DocenteLinkRequest, db: Session = Depends(get_db)
):
    """RF-DOC-001: el docente entra con el link único que generó el coordinador.
    El link se canjea por un JWT del docente asignado al seminario."""
    seminario = db.query(Seminario).filter(Seminario.token_acceso == body.token).first()
    if not seminario or not seminario.docente or not seminario.docente.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El link de acceso no es válido o fue regenerado. Pedile uno nuevo a la coordinación.",
        )
    if seminario.docente.rol != Rol.DOCENTE.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="El usuario asignado no es docente.")
    return _respuesta(seminario.docente, seminario.id)


@router.get("/me", response_model=UsuarioResponse)
def yo(usuario: Usuario = Depends(get_current_user)):
    return usuario


@router.post("/cambiar-password", response_model=UsuarioResponse)
@limiter.limit("10/minute")
def cambiar_password(
    request: Request,
    body: CambiarPasswordRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Cambio de contraseña. Obligatorio en el primer ingreso del alumno
    (contraseña provisoria enviada por email)."""
    if not verify_password(body.passwordActual, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual no es correcta.",
        )
    if body.passwordNueva == body.passwordActual:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La nueva contraseña tiene que ser distinta de la actual.",
        )
    usuario.password_hash = get_password_hash(body.passwordNueva)
    usuario.debe_cambiar_password = False
    db.commit()
    db.refresh(usuario)
    return usuario


@router.get("/config")
def config_publica():
    """Datos públicos que el frontend necesita (sin secretos)."""
    return {"entorno": settings.ENVIRONMENT}
