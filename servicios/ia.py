from importlib import import_module

from config_sistema import (
    PERMITIR_IA_TEMPORAL,
    PREFERIR_IA_REAL,
)
from servicios import ia_temporal

MODULO_IA_REAL = "servicios.ia_real"


def obtener_ia_real():
    if not PREFERIR_IA_REAL:
        return None

    try:
        modulo = import_module(
            MODULO_IA_REAL
        )
    except (ImportError, ModuleNotFoundError):
        return None

    comprobar = getattr(
        modulo,
        "disponible",
        None,
    )

    if callable(comprobar) and not comprobar():
        return None

    generar = getattr(
        modulo,
        "generar_respuesta",
        None,
    )

    if not callable(generar):
        return None

    return modulo


def ia_real_disponible():
    return obtener_ia_real() is not None


def obtener_estado_ia():
    if ia_real_disponible():
        return "real"

    if PERMITIR_IA_TEMPORAL:
        return "temporal"

    return "no_disponible"


def generar_respuesta(
    pregunta,
    contexto,
):
    ia_real = obtener_ia_real()

    if ia_real is not None:
        return ia_real.generar_respuesta(
            pregunta,
            contexto,
        )

    if PERMITIR_IA_TEMPORAL:
        return ia_temporal.generar_respuesta(
            pregunta,
            contexto,
        )

    raise RuntimeError(
        "No hay una IA real disponible "
        "y el modo temporal está desactivado."
    )


def analizar_intencion(mensaje):
    ia_real = obtener_ia_real()

    if ia_real is None:
        return None

    funcion = getattr(
        ia_real,
        "analizar_intencion",
        None,
    )

    if not callable(funcion):
        return None

    return funcion(mensaje)


def extraer_configuracion_empresa(texto):
    ia_real = obtener_ia_real()

    if ia_real is not None:
        funcion = getattr(
            ia_real,
            "extraer_configuracion_empresa",
            None,
        )

        if callable(funcion):
            resultado = funcion(texto)

            if isinstance(resultado, dict):
                return resultado

    if PERMITIR_IA_TEMPORAL:
        return (
            ia_temporal
            .extraer_configuracion_empresa(
                texto
            )
        )

    return {}

def resumir_consulta(
    mensaje,
    contexto="",
):
    ia_real = obtener_ia_real()

    if ia_real is not None:
        funcion = getattr(
            ia_real,
            "resumir_consulta",
            None,
        )

        if callable(funcion):
            resultado = funcion(
                mensaje,
                contexto,
            )

            if isinstance(resultado, str):
                resultado = resultado.strip()

                if resultado:
                    return resultado

    if PERMITIR_IA_TEMPORAL:
        return ia_temporal.resumir_consulta(
            mensaje,
            contexto,
        )

    return mensaje.strip()