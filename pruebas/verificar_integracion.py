from importlib import import_module
from pathlib import Path

from servicios.ia import obtener_estado_ia
from servicios.rag import obtener_estado_rag

RUTA_BASE = Path(__file__).resolve().parent.parent

CONTRATO_IA = (
    "disponible",
    "generar_respuesta",
    "analizar_intencion",
    "resumir_consulta",
    "extraer_configuracion_empresa",
)

CONTRATO_RAG = (
    "disponible",
    "consultar_rag",
)


def mostrar(
    estado,
    mensaje,
):
    print(
        f"[{estado}] {mensaje}"
    )


def cargar_modulo(nombre):
    try:
        return import_module(nombre)
    except (
        ImportError,
        ModuleNotFoundError,
    ):
        return None


def verificar_contrato(
    modulo,
    funciones,
    nombre,
):
    correcto = True

    for funcion in funciones:
        objeto = getattr(
            modulo,
            funcion,
            None,
        )

        if callable(objeto):
            mostrar(
                "OK",
                f"{nombre}.{funcion}()",
            )
        else:
            mostrar(
                "ERROR",
                (
                    f"{nombre} no contiene "
                    f"{funcion}()"
                ),
            )

            correcto = False

    return correcto


def verificar_ia_real():
    print()
    print(
        "=== INTEGRACIÓN IA ==="
    )

    modulo = cargar_modulo(
        "servicios.ia_real"
    )

    if modulo is None:
        mostrar(
            "PENDIENTE",
            (
                "Todavía no existe "
                "servicios/ia_real.py"
            ),
        )

        mostrar(
            "INFO",
            (
                "La IA temporal seguirá "
                "funcionando."
            ),
        )

        return True

    return verificar_contrato(
        modulo,
        CONTRATO_IA,
        "ia_real",
    )


def verificar_rag_real():
    print()
    print(
        "=== INTEGRACIÓN RAG ==="
    )

    modulo = cargar_modulo(
        "servicios.rag_real"
    )

    if modulo is None:
        mostrar(
            "PENDIENTE",
            (
                "Todavía no existe "
                "servicios/rag_real.py"
            ),
        )

        mostrar(
            "INFO",
            (
                "El RAG temporal seguirá "
                "funcionando."
            ),
        )

        return True

    return verificar_contrato(
        modulo,
        CONTRATO_RAG,
        "rag_real",
    )


def verificar_nucleo():
    print()
    print(
        "=== PROTECCIÓN DEL NÚCLEO ==="
    )

    ruta_chatbot = (
        RUTA_BASE
        / "chatbot.py"
    )

    contenido = ruta_chatbot.read_text(
        encoding="utf-8"
    )

    errores = []

    if "servicios.ia_temporal" in contenido:
        errores.append(
            "chatbot.py está conectado "
            "directamente a ia_temporal."
        )

    if "servicios.rag_temporal" in contenido:
        errores.append(
            "chatbot.py está conectado "
            "directamente a rag_temporal."
        )

    if errores:
        for error in errores:
            mostrar(
                "ERROR",
                error,
            )

        return False

    mostrar(
        "OK",
        "El núcleo usa las fachadas IA/RAG.",
    )

    return True


def mostrar_estado_servicios():
    print()
    print(
        "=== ESTADO ACTUAL ==="
    )

    mostrar(
        "INFO",
        f"IA: {obtener_estado_ia()}",
    )

    mostrar(
        "INFO",
        f"RAG: {obtener_estado_rag()}",
    )


def ejecutar():
    print()
    print(
        "=" * 55
    )
    print(
        "VERIFICADOR DE INTEGRACIÓN"
    )
    print(
        "=" * 55
    )

    resultados = (
        verificar_nucleo(),
        verificar_ia_real(),
        verificar_rag_real(),
    )

    mostrar_estado_servicios()

    print()
    print(
        "=" * 55
    )

    if all(resultados):
        print(
            "RESULTADO: NÚCLEO LISTO "
            "PARA INTEGRACIÓN"
        )
    else:
        print(
            "RESULTADO: INTEGRACIÓN "
            "INCOMPATIBLE"
        )

    print(
        "=" * 55
    )


if __name__ == "__main__":
    ejecutar()