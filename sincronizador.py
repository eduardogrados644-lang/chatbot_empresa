import hashlib
import json
from pathlib import Path

from cache import limpiar_cache
from servicios.ia import (
    extraer_configuracion_empresa,
)

RUTA_BASE = Path(__file__).resolve().parent

RUTA_CONOCIMIENTO = (
    RUTA_BASE
    / "conocimiento"
)

RUTA_EMPRESA = (
    RUTA_BASE
    / "configuracion"
    / "empresa.json"
)

RUTA_ESTADO = (
    RUTA_BASE
    / "datos"
    / "estado_conocimiento.json"
)

EXTENSIONES_PERMITIDAS = {
    ".md",
    ".txt",
    ".json",
}


def obtener_archivos_conocimiento():
    if not RUTA_CONOCIMIENTO.exists():
        return []

    archivos = []

    for ruta in RUTA_CONOCIMIENTO.rglob("*"):
        if not ruta.is_file():
            continue

        if ruta.suffix.lower() not in EXTENSIONES_PERMITIDAS:
            continue

        archivos.append(ruta)

    return sorted(archivos)


def calcular_huella(archivos):
    generador = hashlib.sha256()

    for ruta in archivos:
        generador.update(
            str(ruta.relative_to(RUTA_BASE)).encode(
                "utf-8"
            )
        )

        try:
            contenido = ruta.read_bytes()
        except OSError:
            continue

        generador.update(contenido)

    return generador.hexdigest()


def cargar_estado():
    if not RUTA_ESTADO.exists():
        return {}

    try:
        with RUTA_ESTADO.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        return {}

    if not isinstance(datos, dict):
        return {}

    return datos


def guardar_estado(huella):
    RUTA_ESTADO.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    datos = {
        "huella_conocimiento": huella,
    }

    with RUTA_ESTADO.open(
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=4,
        )


def cargar_empresa():
    if not RUTA_EMPRESA.exists():
        return {}

    try:
        with RUTA_EMPRESA.open(
            "r",
            encoding="utf-8",
        ) as archivo:
            datos = json.load(archivo)

    except (json.JSONDecodeError, OSError):
        return {}

    if not isinstance(datos, dict):
        return {}

    return datos


def guardar_empresa(configuracion):
    RUTA_EMPRESA.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with RUTA_EMPRESA.open(
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            configuracion,
            archivo,
            ensure_ascii=False,
            indent=4,
        )


def leer_conocimiento(archivos):
    contenidos = []

    for ruta in archivos:
        try:
            texto = ruta.read_text(
                encoding="utf-8"
            )
        except (OSError, UnicodeDecodeError):
            continue

        contenidos.append(texto)

    return "\n\n".join(contenidos)


def actualizar_configuracion(
    configuracion,
    datos_detectados,
):
    automatica = configuracion.get(
        "configuracion_automatica",
        {},
    )

    if not automatica.get(
        "activada",
        True,
    ):
        return False

    hubo_cambios = False

    if (
        automatica.get(
            "actualizar_nombre_empresa",
            True,
        )
        and datos_detectados.get(
            "nombre_empresa"
        )
    ):
        nuevo_nombre = datos_detectados[
            "nombre_empresa"
        ]

        if (
            configuracion.get("nombre_empresa")
            != nuevo_nombre
        ):
            configuracion["nombre_empresa"] = (
                nuevo_nombre
            )
            hubo_cambios = True

    if (
        automatica.get(
            "actualizar_nombre_chatbot",
            True,
        )
        and datos_detectados.get(
            "nombre_chatbot"
        )
    ):
        nuevo_nombre = datos_detectados[
            "nombre_chatbot"
        ]

        if (
            configuracion.get("nombre_chatbot")
            != nuevo_nombre
        ):
            configuracion["nombre_chatbot"] = (
                nuevo_nombre
            )
            hubo_cambios = True

    return hubo_cambios


def sincronizar_sistema():
    archivos = obtener_archivos_conocimiento()
    huella_actual = calcular_huella(archivos)

    estado = cargar_estado()

    huella_anterior = estado.get(
        "huella_conocimiento"
    )

    if huella_actual == huella_anterior:
        return {
            "cambio_detectado": False,
            "configuracion_actualizada": False,
        }

    texto = leer_conocimiento(
        archivos
    )

    datos_detectados = extraer_configuracion_empresa(
    texto
    )

    configuracion = cargar_empresa()

    configuracion_actualizada = (
        actualizar_configuracion(
            configuracion,
            datos_detectados,
        )
    )

    if configuracion_actualizada:
        guardar_empresa(
            configuracion
        )

    limpiar_cache()
    guardar_estado(
        huella_actual
    )

    return {
        "cambio_detectado": True,
        "configuracion_actualizada": (
            configuracion_actualizada
        ),
        "datos_detectados": datos_detectados,
    }