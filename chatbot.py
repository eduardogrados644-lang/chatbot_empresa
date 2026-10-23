from cache import buscar_cache, guardar_cache
from config import (
    MENSAJE_CONFIRMACION_HUMANA_INVALIDA,
    MENSAJE_CONTINUAR_BOT,
    MENSAJE_DERIVACION_EXISTENTE,
    MENSAJE_DERIVACION_NUEVA,
    MENSAJE_EN_ATENCION,
    MENSAJE_OFRECER_HUMANO,
    MENSAJE_PENDIENTE,
    MENSAJE_REINTENTAR_CONSULTA,
)
from config_sistema import (
    MAX_FALLOS_ANTES_HUMANO,
)
from derivacion import (
    agregar_mensaje_usuario,
    buscar_solicitud_abierta,
    obtener_codigo_caso,
    registrar_consulta,
)
from normalizador import normalizar_texto
from servicios.detector_intencion import (
    detectar_intencion,
    interpretar_confirmacion,
)
from servicios.ia import generar_respuesta
from servicios.rag import consultar_rag
from servicios.validador_respuesta import (
    RESPUESTA_SIN_DATO,
)
from servicios.versionado_rag import leer_coleccion_activa
from sesiones import (
    guardar_oferta_humana,
    incrementar_fallos,
    limpiar_oferta_humana,
    obtener_oferta_humana,
    reiniciar_fallos,
)


def crear_resumen_local(
    mensaje,
    limite=250,
):
    resumen = " ".join(
        str(mensaje or "").split()
    )

    if not resumen:
        return "Consulta del cliente."

    if len(resumen) <= limite:
        return resumen

    return (
        resumen[:limite].rstrip()
        + "..."
    )


def crear_mensaje_derivacion(resultado):
    codigo = resultado["codigo"]

    if resultado["creada"]:
        return (
            f"{MENSAJE_DERIVACION_NUEVA} "
            f"Código: {codigo}."
        )

    return (
        f"{MENSAJE_DERIVACION_EXISTENTE} "
        f"Código: {codigo}. "
        f"Estado: {resultado['estado']}."
    )


def crear_caso_humano(
    mensaje,
    usuario_id,
    intencion,
    categoria,
    motivo,
    origen,
    confianza,
):
    resumen = crear_resumen_local(
        mensaje
    )

    return registrar_consulta(
        pregunta=mensaje,
        motivo=motivo,
        usuario_id=usuario_id,
        categoria=categoria,
        intencion=intencion,
        origen_deteccion=origen,
        confianza=confianza,
        resumen=resumen,
    )


def ofrecer_atencion_humana(
    mensaje,
    usuario_id,
    intencion,
):
    guardar_oferta_humana(
        usuario_id=usuario_id,
        mensaje_origen=mensaje,
        motivo=intencion["intencion"],
        categoria=intencion["categoria"],
        origen=intencion["origen"],
        confianza=intencion["confianza"],
    )

    return MENSAJE_OFRECER_HUMANO


def procesar_confirmacion_humana(
    mensaje,
    usuario_id,
):
    oferta = obtener_oferta_humana(
        usuario_id
    )

    if oferta is None:
        return None

    confirmacion = interpretar_confirmacion(
        mensaje
    )

    if confirmacion is True:
        # Conservar la oferta hasta que el caso
        # y la confirmacion esten registrados.
        mensaje_origen = oferta[
            "mensaje_origen"
        ]

        resultado = crear_caso_humano(
            mensaje=mensaje_origen,
            usuario_id=usuario_id,
            intencion=oferta.get(
                "intencion",
                "problema_no_resuelto",
            ),
            categoria=oferta.get(
                "categoria",
                "general",
            ),
            motivo=oferta.get(
                "motivo",
                "problema_no_resuelto",
            ),
            origen=oferta.get(
                "origen",
                "sistema",
            ),
            confianza=oferta.get(
                "confianza",
                0.0,
            ),
        )

        confirmacion_guardada = agregar_mensaje_usuario(
            usuario_id,
            mensaje,
        )

        if confirmacion_guardada is None:
            return MENSAJE_REINTENTAR_CONSULTA

        limpiar_oferta_humana(
            usuario_id
        )

        reiniciar_fallos(
            usuario_id
        )

        return crear_mensaje_derivacion(
            resultado
        )

    if confirmacion is False:
        limpiar_oferta_humana(
            usuario_id
        )

        reiniciar_fallos(
            usuario_id
        )

        return MENSAJE_CONTINUAR_BOT

    return MENSAJE_CONFIRMACION_HUMANA_INVALIDA


def procesar_problema_no_resuelto(
    mensaje,
    usuario_id,
    intencion,
):
    fallos = incrementar_fallos(
        usuario_id
    )

    if fallos >= MAX_FALLOS_ANTES_HUMANO:
        return ofrecer_atencion_humana(
            mensaje,
            usuario_id,
            intencion,
        )

    return MENSAJE_REINTENTAR_CONSULTA


def procesar_respuesta_sin_dato(
    mensaje,
    usuario_id,
    intencion,
):
    fallos = incrementar_fallos(
        usuario_id
    )

    if fallos >= MAX_FALLOS_ANTES_HUMANO:
        return ofrecer_atencion_humana(
            mensaje,
            usuario_id,
            intencion,
        )

    return RESPUESTA_SIN_DATO


def intentar_resolver_consulta(
    mensaje,
    mensaje_limpio,
    usuario_id,
):
    respuesta_cache = buscar_cache(
        mensaje_limpio,
        usuario_id=usuario_id,
    )

    if respuesta_cache is not None:
        reiniciar_fallos(
            usuario_id
        )

        return respuesta_cache

    version_rag_consultada = leer_coleccion_activa()
    resultado_rag = consultar_rag(
        mensaje_limpio
    )

    if not resultado_rag["encontrado"]:
        return None

    respuesta = generar_respuesta(
        mensaje,
        resultado_rag["contenido"],
    )

    if respuesta == RESPUESTA_SIN_DATO:
        return None

    guardar_cache(
        mensaje_limpio,
        respuesta,
        usuario_id=usuario_id,
        version_rag=version_rag_consultada,
    )

    reiniciar_fallos(
        usuario_id
    )

    return respuesta


def agregar_a_caso_abierto(
    mensaje,
    usuario_id,
    solicitud_abierta,
):
    consulta_actualizada = agregar_mensaje_usuario(
        usuario_id,
        mensaje,
    )

    # El caso pudo cerrarse entre la busqueda
    # y el intento de registrar el mensaje.
    if consulta_actualizada is None:
        return MENSAJE_REINTENTAR_CONSULTA

    codigo = obtener_codigo_caso(
        consulta_actualizada
    )

    if (
        consulta_actualizada["estado"]
        == "en_atencion"
    ):
        return (
            f"{MENSAJE_EN_ATENCION} "
            f"Código: {codigo}."
        )

    return (
        f"{MENSAJE_PENDIENTE} "
        f"Código: {codigo}."
    )


def procesar_mensaje(
    mensaje,
    usuario_id="usuario_local",
):
    mensaje_limpio = normalizar_texto(
        mensaje
    )

    solicitud_abierta = (
        buscar_solicitud_abierta(
            usuario_id
        )
    )

    if solicitud_abierta is not None:
        # Mientras el caso este abierto, todos
        # los mensajes se registran en el caso.
        # No intervienen la cache, el RAG ni la IA.
        return agregar_a_caso_abierto(
            mensaje,
            usuario_id,
            solicitud_abierta,
        )

    respuesta_confirmacion = (
        procesar_confirmacion_humana(
            mensaje,
            usuario_id,
        )
    )

    if respuesta_confirmacion is not None:
        return respuesta_confirmacion

    intencion = detectar_intencion(
        mensaje
    )

    if intencion["requiere_humano"]:
        reiniciar_fallos(
            usuario_id
        )

        resultado = crear_caso_humano(
            mensaje=mensaje,
            usuario_id=usuario_id,
            intencion=intencion["intencion"],
            categoria=intencion["categoria"],
            motivo=intencion["intencion"],
            origen=intencion["origen"],
            confianza=intencion["confianza"],
        )

        return crear_mensaje_derivacion(
            resultado
        )

    if (
        intencion["intencion"]
        == "problema_no_resuelto"
    ):
        return procesar_problema_no_resuelto(
            mensaje,
            usuario_id,
            intencion,
        )

    if intencion["ofrecer_humano"]:
        return ofrecer_atencion_humana(
            mensaje,
            usuario_id,
            intencion,
        )

    respuesta_cache = buscar_cache(
        mensaje_limpio,
        usuario_id=usuario_id,
    )

    if respuesta_cache is not None:
        reiniciar_fallos(
            usuario_id
        )

        return respuesta_cache

    version_rag_consultada = leer_coleccion_activa()
    resultado_rag = consultar_rag(
        mensaje_limpio
    )

    if resultado_rag["encontrado"]:
        respuesta = generar_respuesta(
            mensaje,
            resultado_rag["contenido"],
        )

        if respuesta == RESPUESTA_SIN_DATO:
            return procesar_respuesta_sin_dato(
                mensaje,
                usuario_id,
                intencion,
            )

        guardar_cache(
            mensaje_limpio,
            respuesta,
            usuario_id=usuario_id,
            version_rag=version_rag_consultada,
        )

        reiniciar_fallos(
            usuario_id
        )

        return respuesta

    resultado = crear_caso_humano(
        mensaje=mensaje,
        usuario_id=usuario_id,
        intencion=intencion["intencion"],
        categoria=intencion["categoria"],
        motivo="informacion_no_encontrada",
        origen=intencion["origen"],
        confianza=intencion["confianza"],
    )

    reiniciar_fallos(
        usuario_id
    )

    return crear_mensaje_derivacion(
        resultado
    )