from servicios.rag import consultar_rag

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

        for item in resultado.get(
            "resultados",
            [],
        ):
            print()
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
                "Tipo:",
                item["metadata"].get(
                    "chunk_type",
                    "desconocido",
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