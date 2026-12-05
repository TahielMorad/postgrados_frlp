"""Textos de los emails del aspirante, del alumno y del trabajo final.

Cada función devuelve (asunto, cuerpo). Las que llevan la contraseña
provisoria (o un token de acceso) se llaman dos veces: con el dato real para
el envío y con PASSWORD_OCULTA para el texto que queda registrado en la
tabla `notificaciones`.
"""
from config import settings

FIRMA = "\n\nPosgrado UTN Facultad Regional La Plata"
PASSWORD_OCULTA = "********"


def _url(ruta: str) -> str:
    return f"{settings.FRONTEND_URL}{ruta}"


def _bloque_acceso(email: str, password: str) -> str:
    return (
        "Tus datos de acceso al sistema:\n"
        f"  Usuario: {email}\n"
        f"  Contraseña provisoria: {password}\n"
        f"  Ingresá en: {_url('/login')}\n\n"
        "Por seguridad, el sistema te va a pedir que cambies la contraseña "
        "en tu primer ingreso. No compartas este email."
    )


def link_borrador(token: str) -> tuple[str, str]:
    asunto = "Tu borrador de preinscripción - Posgrado UTN FRLP"
    cuerpo = (
        "Hola:\n\n"
        "Guardamos el borrador de tu preinscripción. Para retomarlo, desde este u otro "
        f"dispositivo, abrí este enlace:\n{_url(f'/inscripcion?borrador={token}')}\n\n"
        "El enlace es personal: no lo compartas. Si no fuiste vos, ignorá este email."
    )
    return asunto, cuerpo + FIRMA


def link_acceso_aspirante(
    nombre: str, numero_seguimiento: str | None, legajo_id: str, token: str
) -> tuple[str, str]:
    asunto = "Tu nuevo enlace de acceso a la preinscripción - Posgrado UTN FRLP"
    seguimiento = f" (número de seguimiento {numero_seguimiento})" if numero_seguimiento else ""
    cuerpo = (
        f"Hola {nombre}:\n\n"
        f"Pediste un enlace nuevo para acceder a tu preinscripción{seguimiento}. "
        "Desde ahí podés ver el estado, adjuntar la documentación y responder las "
        "observaciones de la coordinación:\n"
        f"{_url(f'/inscripcion/documentos?legajo={legajo_id}&token={token}')}\n\n"
        "El enlace anterior dejó de funcionar. Es personal: no lo compartas. "
        "Si no lo pediste vos, usá igualmente este enlace nuevo."
    )
    return asunto, cuerpo + FIRMA


def aprobacion_con_credenciales(
    nombre: str, numero_legajo: str, dias_reserva: int, email: str, password: str | None
) -> tuple[str, str]:
    asunto = "Tu preinscripción fue aprobada - Posgrado UTN FRLP"
    cuerpo = (
        f"Hola {nombre}:\n\n"
        f"Tu legajo fue aprobado con el número {numero_legajo}. Tenés una vacante "
        f"reservada por {dias_reserva} días corridos para completar la matrícula."
    )
    if password:
        cuerpo += "\n\n" + _bloque_acceso(email, password)
    return asunto, cuerpo + FIRMA


def credenciales_reenviadas(
    nombre: str, numero_legajo: str | None, email: str, password: str
) -> tuple[str, str]:
    asunto = "Tus datos de acceso - Posgrado UTN FRLP"
    legajo = f" (legajo {numero_legajo})" if numero_legajo else ""
    cuerpo = (
        f"Hola {nombre}:\n\n"
        f"La coordinación generó una nueva contraseña provisoria para tu cuenta{legajo}. "
        "La anterior dejó de funcionar.\n\n" + _bloque_acceso(email, password)
    )
    return asunto, cuerpo + FIRMA


def cuenta_vinculada_conflicto(estudiante: str, numero_legajo: str | None, email: str, rol: str) -> tuple[str, str]:
    asunto = f"No se pudo crear la cuenta de alumno de {estudiante}"
    cuerpo = (
        f"El legajo {numero_legajo or '-'} ({estudiante}) fue aprobado, pero su email "
        f"{email} ya pertenece a un usuario con rol {rol}. No se creó la cuenta de alumno: "
        "corregí el email del legajo o del usuario y reenviá las credenciales desde el "
        "detalle del legajo."
    )
    return asunto, cuerpo + FIRMA


def entrega_recibida_cpr(
    estudiante: str, numero_legajo: str | None, titulo: str, version: int, comentario: str | None
) -> tuple[str, str]:
    asunto = f"Nueva entrega del trabajo final de {estudiante} (versión {version})"
    nota = f"\n\nComentario del alumno:\n\"{comentario}\"" if comentario else ""
    cuerpo = (
        f"{estudiante} (legajo {numero_legajo or '-'}) subió la versión {version} de su "
        f"trabajo final \"{titulo}\".{nota}\n\n"
        f"Revisala y cargá la corrección en: {_url('/cpr/trabajos-finales')}"
    )
    return asunto, cuerpo + FIRMA


def entrega_corregida_alumno(
    nombre: str, titulo: str, version: int, estado: str, devolucion: str | None, con_pdf: bool
) -> tuple[str, str]:
    aprobada = estado == "APROBADA"
    resultado = "fue aprobada" if aprobada else "tiene observaciones"
    asunto = f"Corrección de tu trabajo final (versión {version}) - Posgrado UTN FRLP"
    partes = [
        f"Hola {nombre}:",
        f"La Comisión de Posgrado revisó la versión {version} de tu trabajo final "
        f"\"{titulo}\" y {resultado}.",
    ]
    if devolucion:
        partes.append(f"Devolución del CPR:\n\"{devolucion}\"")
    if con_pdf:
        partes.append("El CPR adjuntó un PDF con las correcciones; podés descargarlo desde el sistema.")
    if not aprobada:
        partes.append("Cuando tengas la versión corregida, subila desde el sistema.")
    partes.append(f"Ver tu trabajo final: {_url('/alumno/trabajo-final')}")
    return asunto, "\n\n".join(partes) + FIRMA
