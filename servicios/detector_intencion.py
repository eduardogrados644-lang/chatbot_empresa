import json
from difflib import SequenceMatcher
from pathlib import Path

from config_sistema import (
    UMBRAL_SIMILITUD,
    USAR_IA_AMBIGUEDAD,
    USAR_REGLAS_RAPIDAS,
)
from normalizador import normalizar_texto
from servicios.ia import (
    analizar_intencion,
    ia_real_disponible,
)

RUTA_BASE = Path(__file__).resolve().parent.parent

RUTA_INTENCIONES = (
    RUTA_BASE
    / "configuracion"
    / "intenciones.json"
)


INTENCIONES_PREDETERMINADAS = {
    "solicitud_humana": {
        "frases": [],
        "personas": [],
        "acciones": [],
    },
    "problema_no_resuelto": {
        "frases": [],
    },
    "reclamo": {
        "frases": [],
        "palabras": [],
    },
}

# Expresiones habituales que deben reconocerse incluso si el archivo local
# intenciones.json no las incluye. No se modifica ni publica ese archivo.
FRASES_COMPLEMENTARIAS = {
    "solicitud_humana": (
        "quiero hablar con un asesor",
        "necesito a alguien real",
        "hay alguien que me pueda atender",
        "quiero hablar con alguien real",
        "necesito hablar con una persona",
    ),
    "problema_no_resuelto": (
        "eso no responde mi pregunta",
        "sigo con el problema",
        "no avanzamos",
        "sigo sin solucion",
        "la respuesta no resolvio mi problema",
    ),
    "reclamo": (
        "me llego roto",
        "me cobraron de mas",
        "me cobraron dos veces",
        "me cobraron incorrectamente",
    ),
}


def frases_para_intencion(datos, nombre):
    """Combina reglas locales con expresiones comunes sin alterarlas."""
    configuradas = datos.get("frases", [])
    if not isinstance(configuradas, (list, tuple)):
        configuradas = []
    return (*configuradas, *FRASES_COMPLEMENTARIAS[nombre])


def cargar_intenciones():
    if not RUTA_INTENCIONES.exists():
        return INTENCIONES_PREDETERMINADAS

    try:
        with RUTA_INTENCIONES.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        return INTENCIONES_PREDETERMINADAS

    if not isinstance(datos, dict):
        return INTENCIONES_PREDETERMINADAS

    return datos


def calcular_similitud(
    texto_a,
    texto_b,
):
    return SequenceMatcher(
        None,
        texto_a,
        texto_b,
    ).ratio()


def contiene_frase(
    mensaje,
    frases,
):
    for frase in frases:
        frase_limpia = normalizar_texto(
            frase
        )

        if frase_limpia in mensaje:
            return True

    return False


def palabra_parecida(
    palabra,
    opciones,
):
    for opcion in opciones:
        opcion_limpia = normalizar_texto(
            opcion
        )

        similitud = calcular_similitud(
            palabra,
            opcion_limpia,
        )

        if similitud >= UMBRAL_SIMILITUD:
            return True

    return False


def contiene_palabra_parecida(
    palabras,
    opciones,
):
    return any(
        palabra_parecida(
            palabra,
            opciones,
        )
        for palabra in palabras
    )


def detectar_solicitud_humana(
    mensaje,
    configuracion,
):
    datos = configuracion.get(
        "solicitud_humana",
        {},
    )

    frases = frases_para_intencion(datos, "solicitud_humana")

    if contiene_frase(
        mensaje,
        frases,
    ):
        return {
            "intencion": "solicitud_humana",
            "categoria": "atencion_humana",
            "requiere_humano": True,
            "ofrecer_humano": False,
            "confianza": 1.0,
            "origen": "regla",
        }

    palabras = mensaje.split()

    personas = (
        *datos.get("personas", []),
        "asesor",
        "empleado",
        "persona",
        "humano",
        "representante",
    )

    acciones = (
        *datos.get("acciones", []),
        "hablar",
        "contactar",
        "comunicar",
        "atender",
        "conversar",
    )

    tiene_persona = contiene_palabra_parecida(
        palabras,
        personas,
    )

    tiene_accion = contiene_palabra_parecida(
        palabras,
        acciones,
    )

    if tiene_persona and tiene_accion:
        return {
            "intencion": "solicitud_humana",
            "categoria": "atencion_humana",
            "requiere_humano": True,
            "ofrecer_humano": False,
            "confianza": 0.9,
            "origen": "regla_flexible",
        }

    return None


def detectar_problema_no_resuelto(
    mensaje,
    configuracion,
):
    datos = configuracion.get(
        "problema_no_resuelto",
        {},
    )

    frases = frases_para_intencion(datos, "problema_no_resuelto")

    if not contiene_frase(
        mensaje,
        frases,
    ):
        return None

    return {
        "intencion": "problema_no_resuelto",
        "categoria": "soporte",
        "requiere_humano": False,
        "ofrecer_humano": False,
        "confianza": 0.9,
        "origen": "regla",
    }


def detectar_reclamo(
    mensaje,
    configuracion,
):
    datos = configuracion.get(
        "reclamo",
        {},
    )

    frases = frases_para_intencion(datos, "reclamo")

    if contiene_frase(
        mensaje,
        frases,
    ):
        return {
            "intencion": "reclamo",
            "categoria": "reclamo",
            "requiere_humano": False,
            "ofrecer_humano": False,
            "confianza": 0.85,
            "origen": "regla",
        }

    palabras = mensaje.split()

    palabras_reclamo = datos.get(
        "palabras",
        [],
    )

    coincidencias = sum(
        1
        for palabra in palabras
        if palabra_parecida(
            palabra,
            palabras_reclamo,
        )
    )

    if coincidencias >= 2:
        return {
            "intencion": "reclamo",
            "categoria": "reclamo",
            "requiere_humano": False,
            "ofrecer_humano": False,
            "confianza": 0.7,
            "origen": "regla_flexible",
        }

    return None


def normalizar_resultado_ia(resultado):
    if not isinstance(resultado, dict):
        return None

    return {
        "intencion": resultado.get(
            "intencion",
            "consulta_normal",
        ),
        "categoria": resultado.get(
            "categoria",
            "general",
        ),
        "requiere_humano": bool(
            resultado.get(
                "requiere_humano",
                False,
            )
        ),
        "ofrecer_humano": bool(
            resultado.get(
                "ofrecer_humano",
                False,
            )
        ),
        "confianza": resultado.get(
            "confianza",
            0.8,
        ),
        "origen": "ia",
    }


def detectar_intencion(mensaje):
    mensaje_limpio = normalizar_texto(
        mensaje
    )

    configuracion = cargar_intenciones()

    if USAR_REGLAS_RAPIDAS:
        detectores = (
            detectar_solicitud_humana,
            detectar_problema_no_resuelto,
            detectar_reclamo,
        )

        for detector in detectores:
            resultado = detector(
                mensaje_limpio,
                configuracion,
            )

            if resultado is not None:
                return resultado

    if (
        USAR_IA_AMBIGUEDAD
        and ia_real_disponible()
    ):
        resultado_ia = analizar_intencion(
            mensaje
        )

        resultado = normalizar_resultado_ia(
            resultado_ia
        )

        if resultado is not None:
            return resultado

    return {
        "intencion": "consulta_normal",
        "categoria": "general",
        "requiere_humano": False,
        "ofrecer_humano": False,
        "confianza": 0.0,
        "origen": "sistema",
    }


def interpretar_confirmacion(mensaje):
    mensaje_limpio = normalizar_texto(
        mensaje
    )

    respuestas_si = {
        "si",
        "sii",
        "sip",
        "claro",
        "dale",
        "ok",
        "okay",
        "de acuerdo",
        "por favor",
    }

    respuestas_no = {
        "no",
        "no gracias",
        "mejor no",
        "continuar",
        "continua",
        "seguir",
        "sigamos",
        "seguir con el bot",
    }

    if mensaje_limpio in respuestas_si:
        return True

    if mensaje_limpio in respuestas_no:
        return False

    return None