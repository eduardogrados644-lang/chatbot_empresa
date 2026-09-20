from chatbot import procesar_mensaje
from config import (
    buscar_empleado_por_id,
    es_empleado_autorizado,
    listar_empleados_activos,
)
from derivacion import (
    buscar_solicitud_abierta,
    obtener_codigo_caso,
)
from gestion_empleados import (
    procesar_comando_empleado,
)


def crear_salida(
    destinatario_id,
    mensaje,
    tipo,
):
    return {
        "canal": "whatsapp",
        "destinatario_id": destinatario_id,
        "mensaje": mensaje,
        "tipo": tipo,
    }


def crear_notificacion_nuevo_caso(
    consulta,
):
    codigo = obtener_codigo_caso(
        consulta
    )

    categoria = consulta.get(
        "categoria",
        "general",
    )

    resumen = consulta.get(
        "resumen",
        consulta.get(
            "pregunta_inicial",
            "",
        ),
    )

    return (
        f"Nuevo caso pendiente: {codigo}\n"
        f"Categoría: {categoria}\n"
        f"Resumen: {resumen}"
    )


def notificar_nuevo_caso(
    consulta,
):
    salidas = []

    mensaje = crear_notificacion_nuevo_caso(
        consulta
    )

    for empleado in listar_empleados_activos():
        numero = empleado.get(
            "numero_whatsapp"
        )

        if not numero:
            continue

        salidas.append(
            crear_salida(
                destinatario_id=numero,
                mensaje=mensaje,
                tipo="nuevo_caso_empleado",
            )
        )

    return salidas


def notificar_mensaje_a_empleado(
    consulta,
    mensaje,
):
    empleado_id = consulta.get(
        "empleado_id"
    )

    if not empleado_id:
        return []

    empleado = buscar_empleado_por_id(
        empleado_id
    )

    if empleado is None:
        return []

    numero = empleado.get(
        "numero_whatsapp"
    )

    if not numero:
        return []

    codigo = obtener_codigo_caso(
        consulta
    )

    mensaje_empleado = (
        f"{codigo}\n"
        f"Cliente: {mensaje}"
    )

    return [
        crear_salida(
            destinatario_id=numero,
            mensaje=mensaje_empleado,
            tipo="mensaje_para_empleado",
        )
    ]


def procesar_mensaje_cliente(
    remitente_id,
    mensaje,
):
    consulta_anterior = buscar_solicitud_abierta(
        remitente_id
    )

    respuesta = procesar_mensaje(
        mensaje,
        usuario_id=remitente_id,
    )

    salidas = [
        crear_salida(
            destinatario_id=remitente_id,
            mensaje=respuesta,
            tipo="respuesta_cliente",
        )
    ]

    consulta_actual = buscar_solicitud_abierta(
        remitente_id
    )

    if consulta_actual is None:
        return salidas

    if consulta_anterior is None:
        salidas.extend(
            notificar_nuevo_caso(
                consulta_actual
            )
        )

        return salidas

    if (
        consulta_actual.get("estado")
        == "en_atencion"
    ):
        salidas.extend(
            notificar_mensaje_a_empleado(
                consulta_actual,
                mensaje,
            )
        )

    return salidas


def procesar_mensaje_empleado(
    remitente_id,
    mensaje,
):
    resultado = procesar_comando_empleado(
        mensaje,
        numero_empleado=remitente_id,
    )

    salidas = [
        crear_salida(
            destinatario_id=remitente_id,
            mensaje=resultado[
                "mensaje_empleado"
            ],
            tipo="respuesta_empleado",
        )
    ]

    if resultado.get(
        "enviar_usuario"
    ):
        salidas.append(
            crear_salida(
                destinatario_id=resultado[
                    "usuario_id"
                ],
                mensaje=resultado[
                    "mensaje_usuario"
                ],
                tipo="mensaje_cliente",
            )
        )

    return salidas


def procesar_evento_whatsapp(
    remitente_id,
    mensaje,
):
    if es_empleado_autorizado(
        remitente_id
    ):
        return procesar_mensaje_empleado(
            remitente_id,
            mensaje,
        )

    return procesar_mensaje_cliente(
        remitente_id,
        mensaje,
    )