import json
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent

RUTA_SISTEMA = (
    RUTA_BASE
    / "configuracion"
    / "sistema.json"
)


CONFIGURACION_PREDETERMINADA = {
    "modo_desarrollo": True,
    "servicios": {
        "preferir_ia_real": True,
        "permitir_ia_temporal": True,
        "preferir_rag_real": True,
        "permitir_rag_temporal": True,
    },
    "lenguaje": {
        "usar_reglas_rapidas": True,
        "usar_ia_para_ambiguedad": False,
        "umbral_similitud": 0.82,
        "max_fallos_antes_humano": 2,
    },
    "atencion_humana": {
        "prefijo_caso": "CASO",
        "digitos_codigo": 4,
        "max_casos_simultaneos": 3,
    },
}


def cargar_configuracion_sistema():
    if not RUTA_SISTEMA.exists():
        return CONFIGURACION_PREDETERMINADA.copy()

    try:
        with RUTA_SISTEMA.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        return CONFIGURACION_PREDETERMINADA.copy()

    if not isinstance(datos, dict):
        return CONFIGURACION_PREDETERMINADA.copy()

    return datos


SISTEMA = cargar_configuracion_sistema()


MODO_DESARROLLO = SISTEMA.get(
    "modo_desarrollo",
    True,
)


SERVICIOS = SISTEMA.get(
    "servicios",
    {},
)

LENGUAJE = SISTEMA.get(
    "lenguaje",
    {},
)

ATENCION_HUMANA = SISTEMA.get(
    "atencion_humana",
    {},
)


PREFERIR_IA_REAL = SERVICIOS.get(
    "preferir_ia_real",
    True,
)

PERMITIR_IA_TEMPORAL = SERVICIOS.get(
    "permitir_ia_temporal",
    True,
)


PREFERIR_RAG_REAL = SERVICIOS.get(
    "preferir_rag_real",
    True,
)

PERMITIR_RAG_TEMPORAL = SERVICIOS.get(
    "permitir_rag_temporal",
    True,
)


USAR_REGLAS_RAPIDAS = LENGUAJE.get(
    "usar_reglas_rapidas",
    True,
)

USAR_IA_AMBIGUEDAD = LENGUAJE.get(
    "usar_ia_para_ambiguedad",
    False,
)

UMBRAL_SIMILITUD = LENGUAJE.get(
    "umbral_similitud",
    0.82,
)

MAX_FALLOS_ANTES_HUMANO = LENGUAJE.get(
    "max_fallos_antes_humano",
    2,
)


PREFIJO_CASO = ATENCION_HUMANA.get(
    "prefijo_caso",
    "CASO",
)

DIGITOS_CASO = ATENCION_HUMANA.get(
    "digitos_codigo",
    4,
)

MAX_CASOS_SIMULTANEOS = ATENCION_HUMANA.get(
    "max_casos_simultaneos",
    3,
)