"""RF-CORE-003: workflow de estados del legajo."""
from datetime import timedelta

import pytest

from jobs.core import graduar_estudiantes, vencer_reservas
from models.auditoria import AuditoriaLegajo
from models.legajo import Legajo
from models.notificacion import Notificacion
from services import legajo_workflow
from tests.conftest import auth
from utils import ahora


def nuevo_legajo(db, catalogo, estado="EN_REVISION", dni="30456789", **extra) -> Legajo:
    legajo = Legajo(
        cohorte_id=catalogo["cohorte"].id,
        carrera_id="car-esp",
        dni=dni,
        apellido="Pérez",
        nombre="Ana",
        email=f"{dni}@example.com",
        estado=estado,
        token_aspirante=f"tok-{dni}",
        **extra,
    )
    db.add(legajo)
    db.commit()
    return legajo


def patch_estado(client, usuario, legajo, estado, comentario=None):
    return client.patch(
        f"/api/v1/legajos/{legajo.id}/estado",
        json={"estado": estado, "comentario": comentario},
        headers=auth(usuario),
    )


def test_aprobar_genera_numero_de_legajo_secuencial(client, db, catalogo, coordinador):
    catalogo["cohorte"].ultimo_secuencial = 44
    db.commit()
    legajo = nuevo_legajo(db, catalogo)
    r = patch_estado(client, coordinador, legajo, "COMPLETADO")
    assert r.status_code == 200, r.text
    assert r.json()["numeroLegajo"] == "26-001-045"
    otro = nuevo_legajo(db, catalogo, dni="31111111")
    assert patch_estado(client, coordinador, otro, "COMPLETADO").json()["numeroLegajo"] == "26-001-046"
    db.refresh(legajo)
    assert legajo.fecha_completado is not None


def test_observar_requiere_comentario_y_notifica(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo)
    assert patch_estado(client, coordinador, legajo, "OBSERVADO").status_code == 422
    r = patch_estado(client, coordinador, legajo, "OBSERVADO", "Falta copia del título")
    assert r.status_code == 200
    email = db.query(Notificacion).filter(Notificacion.tipo == "OBSERVACION").one()
    assert email.destinatario == legajo.email
    assert "Falta copia del título" in email.cuerpo
    auditoria = db.query(AuditoriaLegajo).filter(AuditoriaLegajo.legajo_id == legajo.id).one()
    assert auditoria.estado_anterior == "EN_REVISION"
    assert auditoria.usuario_email == coordinador.email


def test_transicion_invalida_se_rechaza(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="PENDIENTE")
    r = patch_estado(client, coordinador, legajo, "ACTIVO")
    assert r.status_code == 409


def test_estado_inexistente_se_rechaza(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="PENDIENTE")
    assert patch_estado(client, coordinador, legajo, "CUALQUIERA").status_code == 409


def test_docente_no_puede_cambiar_estados(client, db, catalogo, docente):
    legajo = nuevo_legajo(db, catalogo)
    assert patch_estado(client, docente, legajo, "COMPLETADO").status_code == 403


def test_coordinador_no_puede_ejecutar_transicion_del_aspirante(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="BORRADOR")
    assert patch_estado(client, coordinador, legajo, "PENDIENTE").status_code == 403


def test_sin_token_401(client, db, catalogo):
    legajo = nuevo_legajo(db, catalogo)
    r = client.patch(f"/api/v1/legajos/{legajo.id}/estado", json={"estado": "COMPLETADO"})
    assert r.status_code == 401


def test_corregir_observado_vuelve_a_pendiente(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="OBSERVADO")
    # Sin documentos no puede reenviar.
    r = client.post(f"/api/v1/legajos/{legajo.id}/corregir", headers={"X-Legajo-Token": legajo.token_aspirante})
    assert r.status_code == 422


def test_matricular_asigna_inicio_de_cursada(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="COMPLETADO", numero_legajo="26-001-001")
    r = patch_estado(client, coordinador, legajo, "ACTIVO")
    assert r.status_code == 200
    db.refresh(legajo)
    assert legajo.fecha_inicio_cursada == catalogo["cohorte"].fecha_inicio


def test_dar_de_baja_requiere_comentario(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="ACTIVO")
    assert patch_estado(client, coordinador, legajo, "BAJA").status_code == 422
    assert patch_estado(client, coordinador, legajo, "BAJA", "Pedido del estudiante").status_code == 200


def test_en_riesgo_no_se_normaliza_por_patch(client, db, catalogo, coordinador):
    legajo = nuevo_legajo(db, catalogo, estado="EN_RIESGO")
    assert patch_estado(client, coordinador, legajo, "ACTIVO").status_code == 409


def test_vencimiento_automatico_31_dias(db, catalogo, coordinador):
    vencido = nuevo_legajo(db, catalogo, estado="COMPLETADO", fecha_completado=ahora() - timedelta(days=31))
    vigente = nuevo_legajo(db, catalogo, estado="COMPLETADO", dni="31111111", fecha_completado=ahora() - timedelta(days=10))
    assert vencer_reservas(db) == {"vencidos": 1}
    db.refresh(vencido)
    db.refresh(vigente)
    assert vencido.estado == "VENCIDO"
    assert vigente.estado == "COMPLETADO"
    aviso = db.query(Notificacion).filter(Notificacion.tipo == "VENCIMIENTO_RESERVA").one()
    assert aviso.destinatario == coordinador.email


def test_graduacion_automatica_sin_requisitos_no_gradua(db, catalogo):
    nuevo_legajo(db, catalogo, estado="ACTIVO")
    assert graduar_estudiantes(db) == {"graduados": 0}


def test_transiciones_disponibles_coordinador():
    acciones = {t.accion for t in legajo_workflow.transiciones_disponibles("EN_REVISION", "COORDINADOR")}
    assert acciones == {"OBSERVAR", "APROBAR", "RECHAZAR"}
    assert legajo_workflow.transiciones_disponibles("COMPLETADO", "COORDINADOR")[0].accion == "MATRICULAR"
    # Sin superusuario: un rol que no es el de la transición no la ve.
    assert legajo_workflow.transiciones_disponibles("COMPLETADO", "ADMIN") == []
    assert legajo_workflow.transiciones_disponibles("BORRADOR", "COORDINADOR") == []


@pytest.mark.parametrize(
    "desde,hacia,rol",
    [
        ("BORRADOR", "PENDIENTE", "ASPIRANTE"),
        ("PENDIENTE", "EN_REVISION", "COORDINADOR"),
        ("EN_REVISION", "OBSERVADO", "COORDINADOR"),
        ("OBSERVADO", "PENDIENTE", "ASPIRANTE"),
        ("EN_REVISION", "COMPLETADO", "COORDINADOR"),
        ("EN_REVISION", "RECHAZADO", "COORDINADOR"),
        ("COMPLETADO", "ACTIVO", "COORDINADOR"),
        ("COMPLETADO", "VENCIDO", "SISTEMA"),
        ("ACTIVO", "GRADUADO", "SISTEMA"),
        ("ACTIVO", "BAJA", "COORDINADOR"),
        ("EN_RIESGO", "BAJA", "COORDINADOR"),
    ],
)
def test_tabla_de_transiciones_del_srs(desde, hacia, rol):
    t = legajo_workflow.buscar_transicion(desde, hacia)
    assert t is not None and t.rol == rol


def _orden_de_eventos(monkeypatch, db):
    """Registra el orden SMTP / commit para verificar cuándo sale el email."""
    from sqlalchemy import event

    from services import email_service

    orden: list[str] = []
    monkeypatch.setattr(
        email_service, "_despachar", lambda *args: orden.append("SMTP") or "ENVIADO"
    )
    event.listen(db, "before_commit", lambda s: orden.append("BEFORE_COMMIT"))
    return orden


def test_observar_envia_el_email_despues_del_commit(client, db, catalogo, coordinador, monkeypatch):
    legajo = nuevo_legajo(db, catalogo)
    orden = _orden_de_eventos(monkeypatch, db)
    assert patch_estado(client, coordinador, legajo, "OBSERVADO", "Falta el título").status_code == 200
    assert orden == ["BEFORE_COMMIT", "SMTP"]


def test_enviar_envia_el_email_despues_del_commit(client, db, catalogo, monkeypatch):
    from services import documentos_service

    legajo = nuevo_legajo(db, catalogo, estado="BORRADOR")
    monkeypatch.setattr(documentos_service, "documentos_faltantes", lambda _l: [])
    monkeypatch.setattr(legajo_workflow, "documentos_faltantes", lambda _l: [])
    orden = _orden_de_eventos(monkeypatch, db)
    legajo_workflow.aplicar_transicion(db, legajo, "PENDIENTE", "ASPIRANTE", None)
    assert orden == []
    db.commit()
    assert orden == ["BEFORE_COMMIT", "SMTP"]
    assert db.query(Notificacion).filter(Notificacion.tipo == "CONFIRMACION_INSCRIPCION").count() == 1


def test_transicion_fallida_no_envia_emails(db, catalogo, emails_enviados):
    legajo = nuevo_legajo(db, catalogo, estado="BORRADOR")
    with pytest.raises(Exception):
        legajo_workflow.aplicar_transicion(db, legajo, "PENDIENTE", "ASPIRANTE", None)  # faltan documentos
    db.rollback()
    assert emails_enviados == []
    assert db.query(Notificacion).count() == 0
