import re
from difflib import SequenceMatcher

from config import (
    MENSAJE_ATENCION_FINALIZADA,
    MENSAJE_ATENCION_INICIADA,
    buscar_empleado,
)
from config_sistema import (
    MAX_CASOS_SIMULTANEOS,
    PREFIJO_CASO,
)
from derivacion import (
    agregar_mensaje_empleado,
    listar_consultas_pendientes,
    obtener_codigo_caso,
    obtener_consulta_pendiente,
    resolver_consulta,
    tomar_consulta,
)
from normalizador import normalizar_texto
from sesiones_empleados import (
    activar_seleccion,
    cancelar_cierre,
    desactivar_seleccion,
    esperando_seleccion,
    establecer_caso_activo,
    limpiar_caso_activo,
    obtener_caso_activo,
    obtener_cierre_pendiente,
    solicitar_cierre,
)

COMANDOS = {
    "pendientes": (
        "pendientes",
        "pendiente",
        "casos",
        "lista",
        "listar",
    ),
    "mios": (
        "mios",
        "mis",
        "asignados",
        "asignadas",
    ),
    "tomar": (
        "tomar",
        "toma",
        "atender",
        "atiende",
        "seleccionar",
        "selecciona",
    ),
    "ver": (
        "ver",
        "abrir",
        "detalle",
        "detalles",
    ),
    "actual": (
        "actual",
        "activo",
        "activa",
    ),
    "cerrar": (
        "cerrar",
        "cierra",
        "finalizar",
        "finaliza",
        "resolver",
    ),
    "cancelar": (
        "cancelar",
        "cancela",
        "volver",
    ),
}


def crear_resultado(
    mensaje_empleado,
    enviar_usuario=False,
    usuario_id=None,
    mensaje_usuario=None,
):
    resultado = {
        "mensaje_empleado": mensaje_empleado,
        "enviar_usuario": enviar_usuario,
    }

    if usuario_id is not None:
        resultado["usuario_id"] = usuario_id

    if mensaje_usuario is not None:
        resultado["mensaje_usuario"] = (
            mensaje_usuario
        )

    return resultado


def extraer_id_caso(texto):
    resultado = re.search(
        r"\d+",
        texto,
    )

    if resultado is None:
        return None

    return int(
        resultado.group()
    )


def es_referencia_caso(texto):
    texto_limpio = normalizar_texto(
        texto
    ).replace(
        " ",
        "",
    )

    prefijo = normalizar_texto(
        PREFIJO_CASO
    )

    patrones = (
        r"^\d+$",
        rf"^{re.escape(prefijo)}\d+$",
    )

    return any(
        re.fullmatch(
            patron,
            texto_limpio,
        )
        for patron in patrones
    )


def obtener_primera_palabra(texto):
    texto_limpio = normalizar_texto(
        texto
    )

    resultado = re.match(
        r"[a-z]+",
        texto_limpio,
    )

    if resultado is None:
        return ""

    return resultado.group()


def calcular_similitud(
    texto_a,
    texto_b,
):
    return SequenceMatcher(
        None,
        texto_a,
        texto_b,
    ).ratio()


def detectar_comando(mensaje):
    primera_palabra = obtener_primera_palabra(
        mensaje
    )

    if not primera_palabra:
        return None

    for comando, variantes in COMANDOS.items():
        if primera_palabra in variantes:
            return comando

    mejor_comando = None
    mejor_similitud = 0.0

    for comando, variantes in COMANDOS.items():
        for variante in variantes:
            similitud = calcular_similitud(
                primera_palabra,
                variante,
            )

            if similitud > mejor_similitud:
                mejor_similitud = similitud
                mejor_comando = comando

    if mejor_similitud >= 0.78:
        return mejor_comando

    return None


def obtener_casos_empleado(
    empleado_id,
):
    consultas = listar_consultas_pendientes()

    return [
        consulta
        for consulta in consultas
        if (
            consulta.get("estado")
            == "en_atencion"
            and consulta.get("empleado_id")
            == empleado_id
        )
    ]


def mostrar_consultas_pendientes():
    consultas = listar_consultas_pendientes()

    pendientes = [
        consulta
        for consulta in consultas
        if consulta.get("estado") == "pendiente"
    ]

    if not pendientes:
        return "No hay casos pendientes."

    lineas = [
        "=== CASOS PENDIENTES ===",
        "",
    ]

    for consulta in pendientes:
        codigo = obtener_codigo_caso(
            consulta
        )

        lineas.append(
            f"{codigo} | {consulta['pregunta_inicial']}"
        )

    lineas.extend(
        [
            "",
            (
                "Escribe el código o número "
                "del caso que deseas atender."
            ),
        ]
    )

    return "\n".join(lineas)


def mostrar_mis_casos(
    empleado_id,
):
    consultas = obtener_casos_empleado(
        empleado_id
    )

    if not consultas:
        return "No tienes casos en atención."

    lineas = [
        "=== MIS CASOS ===",
        "",
    ]

    for consulta in consultas:
        codigo = obtener_codigo_caso(
            consulta
        )

        lineas.append(
            f"{codigo} | {consulta['pregunta_inicial']}"
        )

    lineas.extend(
        [
            "",
            (
                "Selecciona uno para convertirlo "
                "en tu caso activo."
            ),
        ]
    )

    return "\n".join(lineas)


def mostrar_consulta(
    id_consulta,
    empleado_id=None,
):
    consulta = obtener_consulta_pendiente(
        id_consulta
    )

    if consulta is None:
        return "No existe ese caso abierto."

    # La conversación completa es privada del empleado asignado.
    # Sin empleado_id no se concede acceso por defecto.
    if (
        empleado_id is None
        or consulta.get("estado") != "en_atencion"
        or consulta.get("empleado_id") != empleado_id
    ):
        return (
            "No tienes autorización para ver ese caso. "
            "Debe estar asignado a ti y en atención."
        )

    codigo = obtener_codigo_caso(
        consulta
    )

    lineas = [
        f"=== {codigo} ===",
        f"Estado: {consulta['estado']}",
        f"Usuario: {consulta['usuario_id']}",
        f"Categoría: {consulta.get('categoria', 'general')}",
        f"Intención: {consulta.get('intencion', 'consulta_normal')}",
        f"Motivo: {consulta['motivo']}",
        (
            "Origen detección: "
            f"{consulta.get('origen_deteccion', 'sistema')}"
        ),
        (
            "Confianza: "
            f"{consulta.get('confianza', 0.0)}"
        ),
        "",
        "Resumen:",
        consulta.get(
            "resumen",
            consulta["pregunta_inicial"],
        ),
        "",
        "Conversación:",
    ]

    for mensaje in consulta.get(
        "mensajes",
        [],
    ):
        origen = mensaje.get(
            "origen",
            "desconocido",
        )

        texto = mensaje.get(
            "texto",
            "",
        )

        lineas.append(
            f"{origen}: {texto}"
        )

    return "\n".join(lineas)


def seleccionar_caso(
    id_consulta,
    empleado_id,
):
    consulta = obtener_consulta_pendiente(
        id_consulta
    )

    if consulta is None:
        return crear_resultado(
            "Ese caso no existe o ya fue cerrado."
        )

    estado = consulta.get(
        "estado"
    )

    empleado_actual = consulta.get(
        "empleado_id"
    )

    if (
        estado == "en_atencion"
        and empleado_actual != empleado_id
    ):
        return crear_resultado(
            "Ese caso ya está siendo atendido "
            "por otro empleado."
        )

    if estado not in ("pendiente", "en_atencion"):
        return crear_resultado(
            "El caso no está disponible para atención."
        )

    if estado == "pendiente":
        casos_empleado = obtener_casos_empleado(
            empleado_id
        )

        if (
            len(casos_empleado)
            >= MAX_CASOS_SIMULTANEOS
        ):
            mensaje = (
                "Ya alcanzaste el máximo de "
                f"{MAX_CASOS_SIMULTANEOS} "
                "casos simultáneos."
            )

            return crear_resultado(
                mensaje
            )

        consulta = tomar_consulta(
            id_consulta,
            empleado_id,
        )

        if consulta is None:
            return crear_resultado(
                "No se pudo tomar el caso."
            )

        # Comprobar de nuevo el resultado real de tomar_consulta:
        # otro empleado pudo tomarlo desde la primera lectura.
        if (
            consulta.get("estado") != "en_atencion"
            or consulta.get("empleado_id") != empleado_id
        ):
            return crear_resultado(
                "No se pudo tomar el caso: "
                "ya fue asignado a otro empleado."
            )

        establecer_caso_activo(
            empleado_id,
            id_consulta,
        )

        desactivar_seleccion(
            empleado_id
        )

        codigo = obtener_codigo_caso(
            consulta
        )

        return crear_resultado(
            f"{codigo} ahora está en atención.",
            True,
            consulta["usuario_id"],
            MENSAJE_ATENCION_INICIADA,
        )

    establecer_caso_activo(
        empleado_id,
        id_consulta,
    )

    desactivar_seleccion(
        empleado_id
    )

    codigo = obtener_codigo_caso(
        consulta
    )

    return crear_resultado(
        f"{codigo} seleccionado como caso activo."
    )


def responder_caso(
    id_consulta,
    empleado_id,
    mensaje,
):
    consulta = agregar_mensaje_empleado(
        id_consulta,
        empleado_id,
        mensaje,
    )

    if consulta is None:
        return crear_resultado(
            "No puedes responder ese caso."
        )

    codigo = obtener_codigo_caso(
        consulta
    )

    return crear_resultado(
        f"Mensaje enviado en {codigo}.",
        True,
        consulta["usuario_id"],
        mensaje,
    )


def procesar_confirmacion_cierre(
    mensaje,
    empleado_id,
):
    id_consulta = obtener_cierre_pendiente(
        empleado_id
    )

    if id_consulta is None:
        return None

    mensaje_limpio = normalizar_texto(
        mensaje
    )

    respuestas_si = {
        "si",
        "confirmar",
        "confirmo",
        "aceptar",
        "cerrar",
    }

    respuestas_no = {
        "no",
        "cancelar",
        "cancela",
        "volver",
    }

    if mensaje_limpio in respuestas_no:
        cancelar_cierre(
            empleado_id
        )

        return crear_resultado(
            "Cierre cancelado. "
            "El caso continúa en atención."
        )

    if mensaje_limpio not in respuestas_si:
        return crear_resultado(
            "Escribe 'sí' para confirmar "
            "o 'cancelar'."
        )

    consulta = resolver_consulta(
        id_consulta,
        empleado_id,
    )

    if consulta is None:
        # Conservar la confirmación pendiente si falla el cierre.
        return crear_resultado(
            "No se pudo cerrar el caso. "
            "La confirmación sigue pendiente; "
            "puedes reintentar o cancelar."
        )

    cancelar_cierre(
        empleado_id
    )

    if (
        obtener_caso_activo(
            empleado_id
        )
        == id_consulta
    ):
        limpiar_caso_activo(
            empleado_id
        )

    codigo = obtener_codigo_caso(
        consulta
    )

    return crear_resultado(
        f"{codigo} fue cerrado correctamente.",
        True,
        consulta["usuario_id"],
        MENSAJE_ATENCION_FINALIZADA,
    )


def procesar_comando_empleado(
    mensaje,
    numero_empleado="empleado_local",
):
    empleado = buscar_empleado(
        numero_empleado
    )

    if empleado is None:
        return crear_resultado(
            "No tienes autorización como empleado."
        )

    empleado_id = empleado["id"]
    mensaje = mensaje.strip()

    if not mensaje:
        return crear_resultado(
            "Escribe una opción o mensaje."
        )

    resultado_cierre = (
        procesar_confirmacion_cierre(
            mensaje,
            empleado_id,
        )
    )

    if resultado_cierre is not None:
        return resultado_cierre

    comando = detectar_comando(
        mensaje
    )

    if es_referencia_caso(
        mensaje
    ):
        id_consulta = extraer_id_caso(
            mensaje
        )

        return seleccionar_caso(
            id_consulta,
            empleado_id,
        )

    if (
        esperando_seleccion(
            empleado_id
        )
        and comando is None
    ):
        id_consulta = extraer_id_caso(
            mensaje
        )

        if id_consulta is not None:
            return seleccionar_caso(
                id_consulta,
                empleado_id,
            )

    if comando == "pendientes":
        activar_seleccion(
            empleado_id
        )

        return crear_resultado(
            mostrar_consultas_pendientes()
        )

    if comando == "mios":
        activar_seleccion(
            empleado_id
        )

        return crear_resultado(
            mostrar_mis_casos(
                empleado_id
            )
        )

    if comando == "tomar":
        id_consulta = extraer_id_caso(
            mensaje
        )

        if id_consulta is None:
            activar_seleccion(
                empleado_id
            )

            return crear_resultado(
                "Indica qué caso deseas atender."
            )

        return seleccionar_caso(
            id_consulta,
            empleado_id,
        )

    if comando == "ver":
        id_consulta = extraer_id_caso(
            mensaje
        )

        if id_consulta is None:
            id_consulta = obtener_caso_activo(
                empleado_id
            )

        if id_consulta is None:
            return crear_resultado(
                "No tienes un caso activo."
            )

        return crear_resultado(
            mostrar_consulta(
                id_consulta,
                empleado_id,
            )
        )

    if comando == "actual":
        id_consulta = obtener_caso_activo(
            empleado_id
        )

        if id_consulta is None:
            return crear_resultado(
                "No tienes un caso activo."
            )

        return crear_resultado(
            mostrar_consulta(
                id_consulta,
                empleado_id,
            )
        )

    if comando == "cerrar":
        id_consulta = extraer_id_caso(
            mensaje
        )

        if id_consulta is None:
            id_consulta = obtener_caso_activo(
                empleado_id
            )

        if id_consulta is None:
            return crear_resultado(
                "No tienes un caso activo "
                "para cerrar."
            )

        consulta = obtener_consulta_pendiente(
            id_consulta
        )

        if consulta is None:
            return crear_resultado(
                "Ese caso no está abierto."
            )

        if (
            consulta.get("empleado_id")
            != empleado_id
        ):
            return crear_resultado(
                "Ese caso no está asignado a ti."
            )

        solicitar_cierre(
            empleado_id,
            id_consulta,
        )

        codigo = obtener_codigo_caso(
            consulta
        )

        mensaje_cierre = (
            f"¿Seguro que deseas cerrar {codigo}? "
            "Escribe 'sí' para confirmar "
            "o 'cancelar'."
        )

        return crear_resultado(
            mensaje_cierre
        )

    if comando == "cancelar":
        desactivar_seleccion(
            empleado_id
        )

        return crear_resultado(
            "Operación cancelada."
        )

    caso_activo = obtener_caso_activo(
        empleado_id
    )

    if caso_activo is not None:
        return responder_caso(
            caso_activo,
            empleado_id,
            mensaje,
        )

    return crear_resultado(
        "No tienes un caso activo. "
        "Escribe 'pendientes' para comenzar."
    )