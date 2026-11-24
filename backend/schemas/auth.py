from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    # str y no EmailStr: email-validator rechaza dominios reservados como
    # ".test" (usuarios semilla) y el login solo compara contra la BD.
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=255)


class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    nombre: str
    rol: str


class LoginResponse(BaseModel):
    accessToken: str
    usuario: UsuarioResponse
    # Solo en el acceso por link de docente: seminario al que redirigir.
    seminarioId: str | None = None


class DocenteLinkRequest(BaseModel):
    token: str
