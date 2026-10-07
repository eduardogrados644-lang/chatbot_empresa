import time

from servicios.ia_real import (
    generar_respuesta,
)
from servicios.rag_real import (
    consultar_rag,
    es_consulta_dinamica,
)

CASOS = (
    (
        "IR04",
        "A que correo les puedo escribir?",
    ),
    (
        "IR07",
        "A que se dedica J&P Perifericos?",
    ),
    (
        "IR10",
        "Tienen soporte las 24 horas?",
    ),
    (
        "IR12",
        "Cual es el precio actual de una laptop?",
    ),
)


def ejecutar(
    identificador,
    pregunta,
):
    print(
        "=" * 70
    )

    print(
        identificador
    )

    print(
        "Pregunta:",
        pregunta,
    )

    dinamica = es_consulta_dinamica(
        pregunta
    )

    print(
        "Dinamica:",
        dinamica,
    )

    inicio_rag = time.perf_counter()

    resultado = consultar_rag(
        pregunta
    )

    tiempo_rag = (
        time.perf_counter()
        - inicio_rag
    )

    print(
        "RAG encontrado:",
        resultado.get(
            "encontrado",
            False,
        ),
    )

    print(
        "Fuentes:",
        resultado.get(
            "fuentes",
            [],
        ),
    )

    print(
        "Tiempo RAG:",
        f"{tiempo_rag:.3f} s",
    )

    contenido = str(
        resultado.get(
            "contenido",
            "",
        )
    ).strip()

    print(
        "\nCONTENIDO RECUPERADO:"
    )

    if contenido:
        print(
            contenido
        )
    else:
        print(
            "[VACIO]"
        )

    if not resultado.get(
        "encontrado",
        False,
    ):
        print(
            "\nIA: NO EJECUTADA"
        )
        return

    inicio_ia = time.perf_counter()

    respuesta = generar_respuesta(
        pregunta,
        contenido,
    )

    tiempo_ia = (
        time.perf_counter()
        - inicio_ia
    )

    print(
        "\nRESPUESTA IA:"
    )

    print(
        respuesta
    )

    print(
        "Tiempo IA:",
        f"{tiempo_ia:.3f} s",
    )


def main():
    for identificador, pregunta in CASOS:
        ejecutar(
            identificador,
            pregunta,
        )

        print()


if __name__ == "__main__":
    main()