from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Las variables de entorno tienen prioridad; fuera de Docker se lee el
    # .env de la raíz del repo (o uno local en backend/).
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    PROJECT_NAME: str = "Sistema de Posgrados UTN FRLP"
    API_V1_STR: str = "/api/v1"
    # "development" habilita la documentación OpenAPI en /api/docs (NFR-M02).
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql://postgrado_user:postgrado_dev_password@localhost:5432/postgrado_dev"
    JWT_SECRET: str = "dev-secret-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    # bcrypt cost factor (NFR-S04: mínimo 12).
    BCRYPT_ROUNDS: int = 12
    STORAGE_PATH: str = "/var/postgrado-storage"
    # Orígenes permitidos por CORS, separados por comas.
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    # URL pública del frontend, usada para armar links en los emails.
    FRONTEND_URL: str = "http://localhost:5173"

    # Emails: "console" (desarrollo: se loguean) o "smtp".
    EMAIL_BACKEND: str = "console"
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "posgrado@frlp.utn.edu.ar"
    SMTP_TLS: bool = True

    # Tareas programadas diarias (vencimientos, semáforo, recordatorios).
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_HORA: int = 2

    # NFR-S06: máximo de envíos del formulario público por IP.
    RATE_LIMIT_INSCRIPCION: str = "10/hour"
    RATE_LIMIT_ENABLED: bool = True

    # Contraseñas de los usuarios semilla (solo desarrollo).
    SEED_COORDINADOR_PASSWORD: str = "Admin1234!"
    SEED_DOCENTE_PASSWORD: str = "Docente1234!"
    SEED_CPR_PASSWORD: str = "Cpr1234!"
    SEED_ALUMNO_PASSWORD: str = "Alumno1234!"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def es_desarrollo(self) -> bool:
        return self.ENVIRONMENT.lower() in ("development", "dev", "test")


settings = Settings()
