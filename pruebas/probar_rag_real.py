from servicios.rag import (
    consultar_rag,
    obtener_estado_rag,
)

PREGUNTAS = [
    "¿Qué métodos de pago aceptan?",
    "¿Realizan envíos?",
    "¿Cómo funciona la garantía?",
    "¿Cuánto cuesta el plan para emprendedores?",
    "¿Qué productos venden?",
    "¿Dónde puedo contactarlos?",
    "¿Alquilan helicópteros?",
]


def ejecutar():
    print(
        "Estado RAG:",
        obtener_estado_rag(),
    )

    for pregunta in PREGUNTAS:
        print()
        print("=" * 70)
        print("PREGUNTA:")
        print(pregunta)

        resultado = consultar_rag(
            pregunta
        )

        print()
        print(
            "ENCONTRADO:",
            resultado.get(
                "encontrado",
                False,
            ),
        )

        print(
            "FUENTES:",
            resultado.get(
                "fuentes",
                [],
            ),
        )

        print()
        print("RESULTADOS:")

        for posicion, item in enumerate(
            resultado.get(
                "resultados",
                [],
            ),
            start=1,
        ):
            print()
            print(
                f"Resultado {posicion}"
            )

            print(
                "Puntaje híbrido:",
                round(
                    item.get(
                        "puntaje_hibrido",
                        0.0,
                    ),
                    4,
                ),
            )

            print(
                "Distancia:",
                round(
                    item["distancia"],
                    4,
                ),
            )

            print(
                "Fuente:",
                item["metadata"].get(
                    "source",
                    "desconocido",
                ),
            )

            print(
                "Rol:",
                item["metadata"].get(
                    "content_role",
                    "desconocido",
                ),
            )

            print(
                "Sección:",
                item["metadata"].get(
                    "section",
                    "sin_seccion",
                ),
            )

            print(
                "Contenido:"
            )

            print(
                item["contenido"]
            )


if __name__ == "__main__":
    ejecutar()