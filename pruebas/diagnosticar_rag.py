from servicios.rag_real import obtener_coleccion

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
    coleccion = obtener_coleccion()

    if coleccion is None:
        print("No se pudo abrir la colección.")
        return

    for pregunta in PREGUNTAS:
        print()
        print("=" * 70)
        print("PREGUNTA:")
        print(pregunta)

        resultados = coleccion.query(
            query_texts=[pregunta],
            n_results=5,
            include=[
                "documents",
                "metadatas",
                "distances",
            ],
        )

        documentos = resultados["documents"][0]
        metadatos = resultados["metadatas"][0]
        distancias = resultados["distances"][0]

        for posicion, (
            documento,
            metadata,
            distancia,
        ) in enumerate(
            zip(
                documentos,
                metadatos,
                distancias,
            ),
            start=1,
        ):
            print()
            print(
                f"RESULTADO {posicion}"
            )

            print(
                "Distancia:",
                round(
                    distancia,
                    4,
                ),
            )

            print(
                "Fuente:",
                metadata.get(
                    "source",
                    "desconocido",
                ),
            )

            print(
                "Tipo:",
                metadata.get(
                    "chunk_type",
                    "desconocido",
                ),
            )

            print(
                "Contenido:"
            )

            print(documento)


if __name__ == "__main__":
    ejecutar()