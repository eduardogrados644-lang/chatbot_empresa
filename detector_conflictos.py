import re
import unicodedata
from pathlib import Path

from servicios.procesador_modular import EXTRACTORES, procesar_documento_seguro

RUTA_BASE = Path(__file__).resolve().parent

RUTA_CONOCIMIENTO = (
    RUTA_BASE
    / "conocimiento"
)

RUTA_SNAPSHOT = (
    RUTA_BASE
    / "datos"
    / "conocimiento_aceptado"
)


STOPWORDS = {
    "a",
    "al",
    "con",
    "de",
    "del",
    "el",
    "en",
    "es",
    "esta",
    "este",
    "la",
    "las",
    "los",
    "para",
    "por",
    "que",
    "se",
    "su",
    "un",
    "una",
    "y",
}


PALABRAS_NEGACION = {
    "no",
    "nunca",
    "jamas",
    "sin",
    "tampoco",
}


UNIDADES = {
    "mes": "mes",
    "meses": "mes",
    "dia": "dia",
    "dias": "dia",
    "hora": "hora",
    "horas": "hora",
    "ano": "ano",
    "anos": "ano",
    "semana": "semana",
    "semanas": "semana",
    "minuto": "minuto",
    "minutos": "minuto",
    "%": "porcentaje",
    "sol": "sol",
    "soles": "sol",
}


PATRON_NUMERICO = re.compile(
    r"(\d+(?:[.,]\d+)?)"
    r"\s*"
    r"(meses?|d[ií]as?|horas?|"
    r"a[nñ]os?|semanas?|minutos?|%|soles?)",
    re.IGNORECASE,
)


UMBRAL_CONFLICTO_NUMERICO = 0.25
UMBRAL_CONFLICTO_POLARIDAD = 0.60


def normalizar_texto(texto):
    texto = texto.lower()

    texto = unicodedata.normalize(
        "NFD",
        texto,
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(
            caracter
        ) != "Mn"
    )

    return texto


def normalizar_unidad(unidad):
    unidad = normalizar_texto(
        unidad
    )

    return UNIDADES.get(
        unidad,
        unidad,
    )


def dividir_enunciados(texto):
    partes = re.split(
        r"[\n.!?]+",
        texto,
    )

    return [
        parte.strip()
        for parte in partes
        if parte.strip()
    ]


def detectar_polaridad(texto):
    texto = normalizar_texto(
        texto
    )

    palabras = re.findall(
        r"[a-z0-9]+",
        texto,
    )

    for palabra in palabras:
        if palabra in PALABRAS_NEGACION:
            return "negativa"

    return "afirmativa"


def obtener_tokens(
    texto,
    ignorar_negacion=True,
):
    texto = normalizar_texto(
        texto
    )

    tokens = re.findall(
        r"[a-z0-9]+",
        texto,
    )

    resultado = set()

    for token in tokens:
        if token in STOPWORDS:
            continue

        if (
            ignorar_negacion
            and token in PALABRAS_NEGACION
        ):
            continue

        if token.isdigit():
            continue

        if len(token) <= 2:
            continue

        resultado.add(
            token
        )

    return resultado


def extraer_datos_numericos(texto):
    resultados = []

    for coincidencia in (
        PATRON_NUMERICO.finditer(
            texto
        )
    ):
        valor = (
            coincidencia
            .group(1)
            .replace(",", ".")
        )

        unidad = coincidencia.group(2)

        try:
            numero = float(
                valor
            )
        except ValueError:
            continue

        resultados.append(
            (
                numero,
                normalizar_unidad(
                    unidad
                ),
            )
        )

    return resultados


def similitud_contexto(
    texto_a,
    texto_b,
):
    tokens_a = obtener_tokens(
        texto_a
    )

    tokens_b = obtener_tokens(
        texto_b
    )

    if not tokens_a or not tokens_b:
        return 0.0

    interseccion = (
        tokens_a
        & tokens_b
    )

    union = (
        tokens_a
        | tokens_b
    )

    if not union:
        return 0.0

    return (
        len(interseccion)
        / len(union)
    )


def buscar_conflicto_numerico(
    enunciado_nuevo,
    enunciado_anterior,
    similitud,
):
    if (
        similitud
        < UMBRAL_CONFLICTO_NUMERICO
    ):
        return None

    datos_nuevos = (
        extraer_datos_numericos(
            enunciado_nuevo
        )
    )

    datos_anteriores = (
        extraer_datos_numericos(
            enunciado_anterior
        )
    )

    if (
        not datos_nuevos
        or not datos_anteriores
    ):
        return None

    for (
        valor_nuevo,
        unidad_nueva,
    ) in datos_nuevos:
        for (
            valor_anterior,
            unidad_anterior,
        ) in datos_anteriores:
            if (
                unidad_nueva
                != unidad_anterior
            ):
                continue

            if (
                valor_nuevo
                == valor_anterior
            ):
                continue

            return {
                "tipo_conflicto": (
                    "numerico"
                ),
                "valor_anterior": (
                    valor_anterior
                ),
                "valor_nuevo": (
                    valor_nuevo
                ),
                "unidad": unidad_nueva,
                "texto_anterior": (
                    enunciado_anterior
                ),
                "texto_nuevo": (
                    enunciado_nuevo
                ),
                "similitud": similitud,
            }

    return None


def buscar_conflicto_polaridad(
    enunciado_nuevo,
    enunciado_anterior,
    similitud,
):
    if (
        similitud
        < UMBRAL_CONFLICTO_POLARIDAD
    ):
        return None

    polaridad_nueva = (
        detectar_polaridad(
            enunciado_nuevo
        )
    )

    polaridad_anterior = (
        detectar_polaridad(
            enunciado_anterior
        )
    )

    if (
        polaridad_nueva
        == polaridad_anterior
    ):
        return None

    return {
        "tipo_conflicto": (
            "polaridad"
        ),
        "polaridad_anterior": (
            polaridad_anterior
        ),
        "polaridad_nueva": (
            polaridad_nueva
        ),
        "texto_anterior": (
            enunciado_anterior
        ),
        "texto_nuevo": (
            enunciado_nuevo
        ),
        "similitud": similitud,
    }


def comparar_enunciados(
    enunciado_nuevo,
    enunciado_anterior,
):
    similitud = similitud_contexto(
        enunciado_nuevo,
        enunciado_anterior,
    )

    conflicto_numerico = (
        buscar_conflicto_numerico(
            enunciado_nuevo,
            enunciado_anterior,
            similitud,
        )
    )

    if conflicto_numerico is not None:
        return conflicto_numerico

    conflicto_polaridad = (
        buscar_conflicto_polaridad(
            enunciado_nuevo,
            enunciado_anterior,
            similitud,
        )
    )

    if conflicto_polaridad is not None:
        return conflicto_polaridad

    return None


def leer_documento(ruta):
    resultado = procesar_documento_seguro(ruta)
    if resultado.get("exito") is not True:
        raise ValueError(
            f"No se pudo analizar {ruta.name}: "
            f"{resultado.get('error', 'Error desconocido')}"
        )
    return resultado["contenido"]


def obtener_archivos_aceptados():
    if not RUTA_SNAPSHOT.exists():
        return []

    return sorted(
        archivo
        for archivo in RUTA_SNAPSHOT.rglob("*")
        if archivo.is_file()
        and archivo.suffix.lower() in EXTRACTORES
    )


def detectar_conflictos_archivo(
    ruta_relativa,
):
    ruta_nueva = (
        RUTA_CONOCIMIENTO
        / ruta_relativa
    )

    if not ruta_nueva.exists():
        return []

    contenido_nuevo = leer_documento(
        ruta_nueva
    )

    enunciados_nuevos = (
        dividir_enunciados(
            contenido_nuevo
        )
    )

    conflictos = []

    for archivo_anterior in (
        obtener_archivos_aceptados()
    ):
        relativa_anterior = (
            archivo_anterior.relative_to(
                RUTA_SNAPSHOT
            )
        )

        ruta_anterior = (
            relativa_anterior
            .as_posix()
        )

        if ruta_anterior == ruta_relativa:
            continue

        contenido_anterior = leer_documento(
            archivo_anterior
        )

        enunciados_anteriores = (
            dividir_enunciados(
                contenido_anterior
            )
        )

        for nuevo in enunciados_nuevos:
            for anterior in (
                enunciados_anteriores
            ):
                resultado = (
                    comparar_enunciados(
                        nuevo,
                        anterior,
                    )
                )

                if resultado is None:
                    continue

                resultado[
                    "archivo_nuevo"
                ] = ruta_relativa

                resultado[
                    "archivo_anterior"
                ] = ruta_anterior

                conflictos.append(
                    resultado
                )

    return conflictos


def detectar_conflictos(
    rutas,
):
    conflictos = []

    for ruta in rutas:
        conflictos.extend(
            detectar_conflictos_archivo(
                ruta
            )
        )

    return conflictos