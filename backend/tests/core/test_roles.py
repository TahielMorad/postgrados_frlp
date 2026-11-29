"""Roles: sin superusuario ADMIN y cuenta ALUMNO creada al aprobar el legajo."""
import re
from datetime import timedelta

from jobs.core import vencer_reservas
from models.legajo import Legajo
from models.notificacion import Notificacion
from models.usuario import Usuario
from services import cuenta_alumno, email_service
from tests.conftest import HASH, PASSWORD, auth
from tests.core.test_workflow import nuevo_legajo, patch_estado
from utils import ahora

CAMBIO = "/api/v1/auth/cambiar-password"


def _password_del_email(cuerpo: str) -> str:
    return re.search(r"Contraseña provisoria: (\S+)", cuerpo).group(1)


def test_rol_admin_ya_no_es_superusuario(client, db):
    admin = Usuario(email="viejo-admin@test.com", password_hash=HASH, nombre="Admin", rol="ADMIN")
    db.add(admin)
    db.commit()
    assert client.get("/api/v1/legajos", headers=auth(admin)).status_code == 403
    assert client.get("/api/v1/trabajos-finales", headers=auth(admin)).status_code == 403
    assert client.get("/api/v1/sistema/jobs", headers=auth(admin)).status_code == 403


def test_aprobar_crea_cuenta_y_envia_credenciales_con_el_legajo(
    client, db, catalogo, coordinador, emails_enviados
):
    legajo = nuevo_legajo(db, catalogo)
    r = patch_estado(client, coordinador, legajo, "COMPLETADO")
    assert r.status_code == 200, r.text
    numero = r.json()["numeroLegajo"]

    usuario = db.query(Usuario).filter(Usuario.legajo_id == legajo.id).one()
    assert usuario.rol == "ALUMNO" and usuario.email == legajo.email
    assert usuario.debe_cambiar_password and usuario.activo

    (email,) = [e for e in emails_enviados if e["para"] == legajo.email]
    assert numero in email["cuerpo"]
    assert f"Usuario: {legajo.email}" in email["cuerpo"]
    password = _password_del_email(email["cuerpo"])
    assert len(password) == 12

    # La contraseña nunca queda guardada en el registro de notificaciones.
    db.expire_all()
    registro = db.query(Notificacion).filter(Notificacion.tipo == "APROBACION").one()
    assert password not in registro.cuerpo and "********" in registro.cuerpo
    assert registro.estado == "ENVIADO"

    login = client.post("/api/v1/auth/login", json={"email": legajo.email, "password": password})
    assert login.status_code == 200
    assert login.json()["usuario"]["debeCambiarPassword"] is True
    assert login.json()["usuario"]["legajoId"] == legajo.id


def test_contrasena_provisoria_obliga_a_cambiarla(client, db, alumno):
    alumno.debe_cambiar_password = True
    db.commit()
    r = client.get("/api/v1/alumno/trabajo-final", headers=auth(alumno))
    assert r.status_code == 403
    assert r.json()["detail"]["codigo"] == "CAMBIAR_PASSWORD"
    # /auth/me sigue disponible para que el frontend sepa qué hacer.
    me = client.get("/api/v1/auth/me", headers=auth(alumno))
    assert me.json()["debeCambiarPassword"] is True

    def cambiar(actual, nueva):
        return client.post(
            CAMBIO, json={"passwordActual": actual, "passwordNueva": nueva}, headers=auth(alumno)
        )

    assert cambiar("otra", "NuevaClave1").status_code == 400
    assert cambiar(PASSWORD, PASSWORD).status_code == 422
    ok = cambiar(PASSWORD, "NuevaClave1")
    assert ok.status_code == 200 and ok.json()["debeCambiarPassword"] is False
    assert client.get("/api/v1/alumno/trabajo-final", headers=auth(alumno)).status_code == 200


def test_baja_desactiva_la_cuenta(client, db, coordinador, alumno):
    legajo = db.get(Legajo, alumno.legajo_id)
    r = patch_estado(client, coordinador, legajo, "BAJA", "Abandonó la carrera")
    assert r.status_code == 200, r.text
    db.refresh(alumno)
    assert alumno.activo is False
    login = client.post("/api/v1/auth/login", json={"email": alumno.email, "password": PASSWORD})
    assert login.status_code == 401


def test_vencer_reserva_desactiva_la_cuenta(db, catalogo, coordinador, emails_enviados):
    legajo = nuevo_legajo(
        db, catalogo, estado="COMPLETADO", fecha_completado=ahora() - timedelta(days=31)
    )
    cuenta_alumno.crear_o_resetear(db, legajo)
    db.commit()
    vencer_reservas(db)
    db.commit()
    assert cuenta_alumno.usuario_de_legajo(db, legajo).activo is False


def test_reenviar_credenciales(client, db, catalogo, coordinador, emails_enviados):
    legajo = nuevo_legajo(db, catalogo, estado="EN_REVISION")
    url = f"/api/v1/legajos/{legajo.id}/acceso-alumno"
    assert client.post(url, headers=auth(coordinador)).status_code == 409  # sin aprobar

    patch_estado(client, coordinador, legajo, "COMPLETADO")
    emails_enviados.clear()
    r = client.post(url, headers=auth(coordinador))
    assert r.status_code == 200, r.text
    (email,) = emails_enviados
    nueva = _password_del_email(email["cuerpo"])
    assert nueva not in r.text  # la contraseña nunca viaja en la respuesta del API
    login = client.post("/api/v1/auth/login", json={"email": legajo.email, "password": nueva})
    assert login.status_code == 200
    detalle = client.get(f"/api/v1/legajos/{legajo.id}", headers=auth(coordinador)).json()
    assert detalle["cuentaAlumno"]["debeCambiarPassword"] is True
    assert detalle["puedeEnviarCredenciales"] is True


def test_email_de_otro_rol_no_bloquea_la_aprobacion(
    client, db, catalogo, coordinador, emails_enviados
):
    legajo = nuevo_legajo(db, catalogo)
    db.add(Usuario(email=legajo.email, password_hash=HASH, nombre="Docente", rol="DOCENTE"))
    db.commit()
    assert patch_estado(client, coordinador, legajo, "COMPLETADO").status_code == 200
    assert db.query(Usuario).filter(Usuario.legajo_id == legajo.id).first() is None
    assert any(
        e["para"] == coordinador.email and "No se pudo crear" in e["asunto"]
        for e in emails_enviados
    )
    aprobacion = next(e for e in emails_enviados if e["para"] == legajo.email)
    assert "Contraseña provisoria" not in aprobacion["cuerpo"]


def test_email_tras_commit_no_sale_si_hay_rollback(db, emails_enviados):
    email_service.enviar_tras_commit(db, "a@example.com", "Asunto", "Cuerpo", "PRUEBA")
    db.rollback()
    assert emails_enviados == []
    assert db.query(Notificacion).count() == 0

    email_service.enviar_tras_commit(db, "a@example.com", "Asunto", "Cuerpo", "PRUEBA")
    db.commit()
    assert len(emails_enviados) == 1
    db.expire_all()
    assert db.query(Notificacion).one().estado == "ENVIADO"


def test_email_de_prueba(client, db, coordinador, emails_enviados):
    r = client.post("/api/v1/sistema/email-prueba", json={}, headers=auth(coordinador))
    assert r.status_code == 200
    assert r.json() == {"destinatario": coordinador.email, "estado": "ENVIADO"}
    assert emails_enviados[0]["para"] == coordinador.email
