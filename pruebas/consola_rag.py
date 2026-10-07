import sys
from pathlib import Path
from time import perf_counter

RUTA_BASE = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

if str(RUTA_BASE) not in sys.path:
    sys.path.insert(
        0,
        str(RUTA_BASE),
    )


from servicios.rag import consultar_rag


def mostrar_resultado(
    resultado,
    tiempo,
):
    print()
    print(
        "=" * 65
    )

    print(
        "RESULTADO DEL RAG"
    )

    print(
        "=" * 65
    )

    print(
        "Encontrado:",
        resultado.get(
            "encontrado",
            False,
        ),
    )

    print(
        f"Tiempo: {tiempo:.3f} segundos"
    )

    contenido = resultado.get(
        "contenido",
        "",
    )

    fuentes = resultado.get(
        "fuentes",
        [],
    )

    if contenido:
        print()
        print(
            "Contenido:"
        )

        print()
        print(
            contenido
        )

    if fuentes:
        print()
        print(
            "Fuentes:"
        )

        for fuente in fuentes:
            print(
                "-",
                fuente,
            )


def ejecutar_consulta(
    pregunta,
):
    inicio = perf_counter()

    resultado = consultar_rag(
        pregunta
    )

    fin = perf_counter()

    mostrar_resultado(
        resultado,
        fin - inicio,
    )


def iniciar_consola():
    print()
    print(
        "=" * 65
    )

    print(
        "CONSOLA DE PRUEBAS DEL RAG"
    )

    print(
        "=" * 65
    )

    print()
    print(
        "El modelo se mantendrá cargado "
        "mientras esta consola siga abierta."
    )

    print(
        "La primera consulta puede tardar "
        "más que las siguientes."
    )

    print()
    print(
        "Comandos:"
    )

    print(
        "- salir"
    )

    print(
        "- exit"
    )

    print()

    while True:
        pregunta = input(
            "Pregunta: "
        ).strip()

        if not pregunta:
            continue

        if pregunta.lower() in {
            "salir",
            "exit",
        }:
            print()
            print(
                "Consola RAG cerrada."
            )

            break

        ejecutar_consulta(
            pregunta
        )

        print()


if __name__ == "__main__":
    iniciar_consola()