from importlib import import_module

from config_sistema import (
    PERMITIR_RAG_TEMPORAL,
    PREFERIR_RAG_REAL,
)
from servicios import rag_temporal

MODULO_RAG_REAL = "servicios.rag_real"


def obtener_rag_real():
    if not PREFERIR_RAG_REAL:
        return None

    try:
        modulo = import_module(
            MODULO_RAG_REAL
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

    consultar = getattr(
        modulo,
        "consultar_rag",
        None,
    )

    if not callable(consultar):
        return None

    return modulo


def rag_real_disponible():
    return obtener_rag_real() is not None


def obtener_estado_rag():
    if rag_real_disponible():
        return "real"

    if PERMITIR_RAG_TEMPORAL:
        return "temporal"

    return "no_disponible"


def consultar_rag(pregunta):
    rag_real = obtener_rag_real()

    if rag_real is not None:
        resultado = rag_real.consultar_rag(
            pregunta
        )

        if isinstance(resultado, dict):
            return resultado

    if PERMITIR_RAG_TEMPORAL:
        return rag_temporal.consultar_rag(
            pregunta
        )

    return {
        "encontrado": False,
        "contenido": "",
    }