from pydantic import AliasChoices, BaseModel, ConfigDict, Field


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
    # Solo ALUMNO: su legajo.
    legajoId: str | None = Field(
        default=None, validation_alias=AliasChoices("legajoId", "legajo_id")
    )
    # Contraseña provisoria todavía sin cambiar: el frontend fuerza el cambio.
    debeCambiarPassword: bool = Field(
        default=False,
        validation_alias=AliasChoices("debeCambiarPassword", "debe_cambiar_password"),
    )


class LoginResponse(BaseModel):
    accessToken: str
    usuario: UsuarioResponse
    # Solo en el acceso por link de docente: seminario al que redirigir.
    seminarioId: str | None = None


class DocenteLinkRequest(BaseModel):
    token: str


class CambiarPasswordRequest(BaseModel):
    passwordActual: str = Field(min_length=1, max_length=255)
    passwordNueva: str = Field(min_length=8, max_length=128)
