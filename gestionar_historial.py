import json
import shutil
from pathlib import Path

RUTA_BASE = Path(__file__).resolve().parent

RUTA_CONOCIMIENTO = (
    RUTA_BASE
    / "conocimiento"
)

RUTA_DATOS = (
    RUTA_BASE
    / "datos"
)

RUTA_HISTORIAL = (
    RUTA_DATOS
    / "historial_conocimiento"
)


def obtener_versiones():
    if not RUTA_HISTORIAL.exists():
        return []

    return sorted(
        (
            carpeta
            for carpeta
            in RUTA_HISTORIAL.iterdir()
            if carpeta.is_dir()
        ),
        reverse=True,
    )


def cargar_manifiesto(
    ruta_version,
):
    ruta = (
        ruta_version
        / "cambios.json"
    )

    if not ruta.exists():
        return {}

    try:
        contenido = ruta.read_text(
            encoding="utf-8"
        )

        datos = json.loads(
            contenido
        )

    except (
        OSError,
        json.JSONDecodeError,
    ):
        return {}

    if not isinstance(
        datos,
        dict,
    ):
        return {}

    return datos


def mostrar_versiones(
    versiones,
):
    print()
    print(
        "=" * 65
    )

    print(
        "HISTORIAL DE CONOCIMIENTO"
    )

    print(
        "=" * 65
    )

    for indice, version in enumerate(
        versiones,
        start=1,
    ):
        manifiesto = cargar_manifiesto(
            version
        )

        fecha = manifiesto.get(
            "fecha",
            "Fecha desconocida",
        )

        nuevos = len(
            manifiesto.get(
                "nuevos",
                [],
            )
        )

        modificados = len(
            manifiesto.get(
                "modificados",
                [],
            )
        )

        eliminados = len(
            manifiesto.get(
                "eliminados",
                [],
            )
        )

        print()
        print(
            f"[{indice}] {version.name}"
        )

        print(
            "Fecha:",
            fecha,
        )

        print(
            "Nuevos:",
            nuevos,
        )

        print(
            "Modificados:",
            modificados,
        )

        print(
            "Eliminados:",
            eliminados,
        )


def solicitar_version(
    cantidad,
):
    while True:
        print()
        print(
            "[B] Volver / Cancelar"
        )

        respuesta = input(
            "Seleccione una versión: "
        )

        respuesta = (
            respuesta
            .strip()
        )

        if respuesta.lower() == "b":
            return None

        if not respuesta.isdigit():
            print()
            print(
                "Opción no válida."
            )

            continue

        indice = int(
            respuesta
        )

        if (
            indice < 1
            or indice > cantidad
        ):
            print()
            print(
                "La versión indicada "
                "no existe."
            )

            continue

        return indice - 1


def obtener_archivos_backup(
    ruta_version,
):
    archivos = []

    for ruta in ruta_version.rglob(
        "*"
    ):
        if not ruta.is_file():
            continue

        if ruta.name == "cambios.json":
            continue

        archivos.append(
            ruta
        )

    return sorted(
        archivos
    )


def mostrar_archivos(
    ruta_version,
    archivos,
):
    print()
    print(
        "=" * 65
    )

    print(
        "ARCHIVOS DISPONIBLES "
        "EN ESTA VERSIÓN"
    )

    print(
        "=" * 65
    )

    for indice, archivo in enumerate(
        archivos,
        start=1,
    ):
        relativa = archivo.relative_to(
            ruta_version
        )

        print(
            f"[{indice}] "
            f"{relativa.as_posix()}"
        )


def solicitar_archivo(
    cantidad,
):
    while True:
        print()
        print(
            "[B] Volver / Cancelar"
        )

        respuesta = input(
            "Seleccione un archivo: "
        )

        respuesta = (
            respuesta
            .strip()
        )

        if respuesta.lower() == "b":
            return None

        if not respuesta.isdigit():
            print()
            print(
                "Opción no válida."
            )

            continue

        indice = int(
            respuesta
        )

        if (
            indice < 1
            or indice > cantidad
        ):
            print()
            print(
                "El archivo indicado "
                "no existe."
            )

            continue

        return indice - 1


def mostrar_contenido(
    archivo,
):
    print()
    print(
        "=" * 65
    )

    print(
        "CONTENIDO DE LA COPIA"
    )

    print(
        "=" * 65
    )

    try:
        contenido = archivo.read_text(
            encoding="utf-8"
        )

    except OSError:
        print(
            "No se pudo leer "
            "el archivo."
        )

        return

    print()
    print(
        contenido
    )


def confirmar_restauracion():
    while True:
        print()
        print(
            "¿Desea recuperar esta "
            "copia en conocimiento?"
        )

        print()
        print(
            "[A] Restaurar archivo"
        )

        print(
            "[B] Cancelar"
        )

        print()

        respuesta = input(
            "Seleccione una opción: "
        )

        respuesta = (
            respuesta
            .strip()
            .lower()
        )

        if respuesta == "a":
            return True

        if respuesta == "b":
            return False

        print()
        print(
            "Opción no válida."
        )

        print(
            "Escriba A o B."
        )


def restaurar_archivo(
    ruta_version,
    archivo,
):
    relativa = archivo.relative_to(
        ruta_version
    )

    destino = (
        RUTA_CONOCIMIENTO
        / relativa
    )

    destino.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        archivo,
        destino,
    )

    return destino


def gestionar_historial():
    versiones = obtener_versiones()

    if not versiones:
        print(
            "No existen versiones "
            "guardadas en el historial."
        )

        return

    mostrar_versiones(
        versiones
    )

    indice_version = solicitar_version(
        len(versiones)
    )

    if indice_version is None:
        print()
        print(
            "Operación cancelada."
        )

        return

    ruta_version = versiones[
        indice_version
    ]

    archivos = obtener_archivos_backup(
        ruta_version
    )

    if not archivos:
        print()
        print(
            "Esta versión no contiene "
            "archivos anteriores "
            "para restaurar."
        )

        return

    mostrar_archivos(
        ruta_version,
        archivos,
    )

    indice_archivo = solicitar_archivo(
        len(archivos)
    )

    if indice_archivo is None:
        print()
        print(
            "Operación cancelada."
        )

        return

    archivo = archivos[
        indice_archivo
    ]

    mostrar_contenido(
        archivo
    )

    if not confirmar_restauracion():
        print()
        print(
            "Restauración cancelada."
        )

        return

    destino = restaurar_archivo(
        ruta_version,
        archivo,
    )

    print()
    print(
        "=" * 65
    )

    print(
        "COPIA RECUPERADA"
    )

    print(
        "=" * 65
    )

    print()
    print(
        "Archivo restaurado en:"
    )

    print(
        destino
    )

    print()
    print(
        "La copia todavía no ha sido "
        "aplicada al RAG."
    )

    print(
        "Ejecute:"
    )

    print()
    print(
        "python sincronizador.py"
    )

    print()
    print(
        "El sincronizador detectará "
        "la restauración como un cambio "
        "y solicitará confirmación."
    )


if __name__ == "__main__":
    gestionar_historial()