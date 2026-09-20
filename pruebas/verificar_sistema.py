import ast
import json
import re
from pathlib import Path

from servicios.ia import obtener_estado_ia
from servicios.rag import obtener_estado_rag

RUTA_BASE = Path(__file__).resolve().parent.parent

CARPETAS_IGNORADAS = {
    ".git",
    ".venv",
    "__pycache__",
    ".qodo",
}

EXTENSIONES_REVISADAS = {
    ".py",
    ".json",
    ".md",
    ".txt",
}

ARCHIVOS_OBLIGATORIOS = (
    "chatbot.py",
    "cache.py",
    "config.py",
    "config_sistema.py",
    "derivacion.py",
    "gestion_empleados.py",
    "normalizador.py",
    "sesiones.py",
    "sesiones_empleados.py",
    "sincronizador.py",
    "servicios/ia.py",
    "servicios/ia_temporal.py",
    "servicios/rag.py",
    "servicios/rag_temporal.py",
    "servicios/detector_intencion.py",
    "canales/whatsapp.py",
    "configuracion/empresa.json",
    "configuracion/empleados.json",
    "configuracion/intenciones.json",
    "configuracion/sistema.json",
)



def mostrar_resultado(
    correcto,
    titulo,
    detalle="",
):
    simbolo = "OK" if correcto else "ERROR"

    print(
        f"[{simbolo}] {titulo}"
    )

    if detalle:
        print(
            f"     {detalle}"
        )


def ruta_ignorada(ruta):
    return any(
        parte.lower()
        in {
            nombre.lower()
            for nombre in CARPETAS_IGNORADAS
        }
        for parte in ruta.parts
    )


def obtener_archivos_proyecto():
    archivos = []

    for ruta in RUTA_BASE.rglob("*"):
        if not ruta.is_file():
            continue

        if ruta_ignorada(ruta):
            continue

        if ruta.suffix.lower() not in EXTENSIONES_REVISADAS:
            continue

        archivos.append(
            ruta
        )

    return archivos


def verificar_archivos_obligatorios():
    print()
    print(
        "=== ARCHIVOS DEL PROYECTO ==="
    )

    correcto = True

    for archivo in ARCHIVOS_OBLIGATORIOS:
        ruta = RUTA_BASE / archivo
        existe = ruta.exists()

        mostrar_resultado(
            existe,
            archivo,
        )

        if not existe:
            correcto = False

    return correcto


def verificar_json():
    print()
    print(
        "=== ARCHIVOS JSON ==="
    )

    correcto = True

    for ruta in obtener_archivos_proyecto():
        if ruta.suffix.lower() != ".json":
            continue

        try:
            with ruta.open(
                "r",
                encoding="utf-8",
            ) as archivo:
                json.load(
                    archivo
                )

        except (
            json.JSONDecodeError,
            OSError,
        ) as error:
            mostrar_resultado(
                False,
                str(
                    ruta.relative_to(
                        RUTA_BASE
                    )
                ),
                str(error),
            )

            correcto = False
            continue

        mostrar_resultado(
            True,
            str(
                ruta.relative_to(
                    RUTA_BASE
                )
            ),
        )

    return correcto


def verificar_sintaxis_python():
    print()
    print(
        "=== SINTAXIS PYTHON ==="
    )

    correcto = True

    for ruta in obtener_archivos_proyecto():
        if ruta.suffix.lower() != ".py":
            continue

        try:
            contenido = ruta.read_text(
                encoding="utf-8"
            )

            ast.parse(
                contenido
            )

        except (
            SyntaxError,
            OSError,
            UnicodeDecodeError,
        ) as error:
            mostrar_resultado(
                False,
                str(
                    ruta.relative_to(
                        RUTA_BASE
                    )
                ),
                str(error),
            )

            correcto = False
            continue

        mostrar_resultado(
            True,
            str(
                ruta.relative_to(
                    RUTA_BASE
                )
            ),
        )

    return correcto


def buscar_rutas_locales():
    print()
    print(
        "=== RUTAS LOCALES ==="
    )

    patron_windows = re.compile(
        r"[A-Za-z]:[\\/]"
        r"(?:Users|Desktop|Documents|Downloads)"
        r"[\\/][^\n\r\"']*",
        re.IGNORECASE,
    )

    encontrados = []

    ruta_verificador = (
        RUTA_BASE
        / "pruebas"
        / "verificar_sistema.py"
    )

    for ruta in obtener_archivos_proyecto():
        if ruta == ruta_verificador:
            continue

        try:
            contenido = ruta.read_text(
                encoding="utf-8"
            )

        except (
            OSError,
            UnicodeDecodeError,         
        ):
            continue

        coincidencias = patron_windows.findall(
            contenido
        )

        for coincidencia in coincidencias:
            encontrados.append(
                (
                    ruta,
                    coincidencia,
                )
            )

    if not encontrados:
        mostrar_resultado(
            True,
            (
                "No se encontraron rutas "
                "locales de Windows."
            ),
        )

        return True

    for ruta, coincidencia in encontrados:
        mostrar_resultado(
            False,
            str(
                ruta.relative_to(
                    RUTA_BASE
                )
            ),
            (
                "Ruta local encontrada: "
                f"{coincidencia}"
            ),
        )

    return False


def verificar_dependencias_temporales():
    print()
    print(
        "=== DEPENDENCIAS DEL NÚCLEO ==="
    )

    ruta_chatbot = (
        RUTA_BASE
        / "chatbot.py"
    )

    if not ruta_chatbot.exists():
        mostrar_resultado(
            False,
            "chatbot.py no existe.",
        )

        return False

    contenido = ruta_chatbot.read_text(
        encoding="utf-8"
    )

    errores = []

    if (
        "servicios.rag_temporal"
        in contenido
    ):
        errores.append(
            "chatbot.py usa rag_temporal directamente."
        )

    if (
        "servicios.ia_temporal"
        in contenido
    ):
        errores.append(
            "chatbot.py usa ia_temporal directamente."
        )

    if errores:
        for error in errores:
            mostrar_resultado(
                False,
                error,
            )

        return False

    mostrar_resultado(
        True,
        "chatbot.py usa las fachadas IA/RAG.",
    )

    return True


def verificar_servicios():
    print()
    print(
        "=== SERVICIOS ==="
    )

    estado_ia = obtener_estado_ia()
    estado_rag = obtener_estado_rag()

    mostrar_resultado(
        estado_ia
        in {
            "real",
            "temporal",
        },
        "Servicio IA",
        f"Estado: {estado_ia}",
    )

    mostrar_resultado(
        estado_rag
        in {
            "real",
            "temporal",
        },
        "Servicio RAG",
        f"Estado: {estado_rag}",
    )

    return (
        estado_ia
        != "no_disponible"
        and estado_rag
        != "no_disponible"
    )


def ejecutar_verificacion():
    print()
    print(
        "=" * 55
    )
    print(
        "VERIFICACIÓN GENERAL DEL CHATBOT"
    )
    print(
        "=" * 55
    )

    resultados = (
        verificar_archivos_obligatorios(),
        verificar_json(),
        verificar_sintaxis_python(),
        buscar_rutas_locales(),
        verificar_dependencias_temporales(),
        verificar_servicios(),
    )

    print()
    print(
        "=" * 55
    )

    if all(resultados):
        print(
            "RESULTADO: SISTEMA BASE CORRECTO"
        )
        print(
            "El proyecto está listo para "
            "la siguiente etapa."
        )

    else:
        print(
            "RESULTADO: HAY ELEMENTOS "
            "QUE REVISAR"
        )

    print(
        "=" * 55
    )


if __name__ == "__main__":
    ejecutar_verificacion()