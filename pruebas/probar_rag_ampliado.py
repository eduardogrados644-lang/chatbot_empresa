from servicios.rag import (
    consultar_rag,
    obtener_estado_rag,
)

CASOS = [
    {
        "categoria": "pagos",
        "preguntas": [
            "¿Qué métodos de pago aceptan?",
            "¿Puedo pagar con tarjeta?",
            "¿Aceptan transferencia bancaria?",
            "¿Con qué puedo pagar?",
            "q metodos d pago tienen?",
        ],
    },
    {
        "categoria": "envios",
        "preguntas": [
            "¿Realizan envíos?",
            "¿Hacen delivery?",
            "¿Envían a provincias?",
            "¿Pueden mandar mi pedido?",
            "asen envios?",
        ],
    },
    {
        "categoria": "garantia",
        "preguntas": [
            "¿Cómo funciona la garantía?",
            "¿Cuánto dura la garantía?",
            "¿Qué necesito para usar la garantía?",
            "como ago valida la garantia?",
        ],
    },
    {
        "categoria": "plan_emprendedor",
        "preguntas": [
            "¿Cuánto cuesta el plan emprendedor?",
            "¿Cuál es el precio del plan emprendedor?",
            "¿Cuánto sale el plan para emprendedores?",
            "precio plan emprendedor",
            "cuanto cuesta el plam emprendedro?",
        ],
    },
    {
        "categoria": "productos",
        "preguntas": [
            "¿Qué productos venden?",
            "¿Venden laptops?",
            "¿Tienen monitores?",
            "¿Venden accesorios?",
            "q productos tienen?",
        ],
    },
    {
        "categoria": "contacto",
        "preguntas": [
            "¿Dónde puedo contactarlos?",
            "¿Cuál es su teléfono?",
            "¿Cuál es su correo?",
            "como me comunico con ustedes?",
        ],
    },
    {
        "categoria": "negativa",
        "preguntas": [
            "¿Alquilan helicópteros?",
            "¿Venden motos?",
            "¿Atienden mascotas?",
            "¿Venden comida?",
            "¿Hacen reparación de barcos?",
        ],
    },
]


def mostrar_resultado(
    categoria,
    pregunta,
    resultado,
):
    print()
    print("=" * 75)
    print("CATEGORÍA:", categoria)
    print("PREGUNTA:", pregunta)

    encontrado = resultado.get(
        "encontrado",
        False,
    )

    print("ENCONTRADO:", encontrado)

    resultados = resultado.get(
        "resultados",
        [],
    )

    if not resultados:
        print("SIN RESULTADOS ÚTILES")
        return

    mejor = resultados[0]

    print(
        "FUENTE:",
        mejor["metadata"].get(
            "source",
            "desconocido",
        ),
    )

    print(
        "TIPO:",
        mejor["metadata"].get(
            "chunk_type",
            "desconocido",
        ),
    )

    print(
        "ROL:",
        mejor["metadata"].get(
            "content_role",
            "desconocido",
        ),
    )

    print(
        "SECCIÓN:",
        mejor["metadata"].get(
            "section",
            "sin_seccion",
        ),
    )

    print(
        "DISTANCIA:",
        round(
            mejor["distancia"],
            4,
        ),
    )

    print(
        "PUNTAJE HÍBRIDO:",
        round(
            mejor.get(
                "puntaje_hibrido",
                0.0,
            ),
            4,
        ),
    )

    print("CONTENIDO:")
    print(
        mejor["contenido"]
    )


def ejecutar():
    print(
        "Estado RAG:",
        obtener_estado_rag(),
    )

    total = 0
    encontrados = 0
    rechazados = 0

    for caso in CASOS:
        categoria = caso["categoria"]

        for pregunta in caso["preguntas"]:
            resultado = consultar_rag(
                pregunta
            )

            total += 1

            if resultado.get(
                "encontrado",
                False,
            ):
                encontrados += 1
            else:
                rechazados += 1

            mostrar_resultado(
                categoria,
                pregunta,
                resultado,
            )

    print()
    print("=" * 75)
    print("RESUMEN")
    print("Total de pruebas:", total)
    print("Encontradas:", encontrados)
    print("Rechazadas:", rechazados)


if __name__ == "__main__":
    ejecutar()