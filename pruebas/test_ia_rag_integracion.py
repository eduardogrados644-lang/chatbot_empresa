from servicios.ia_real import (
    disponible as ia_disponible,
)
from servicios.ia_real import (
    generar_respuesta,
)
from servicios.rag_real import (
    consultar_rag,
)
from servicios.rag_real import (
    disponible as rag_disponible,
)

CASOS = (
    {
        "id": "IR01",
        "pregunta": (
            "Cual es el sitio web "
            "de la empresa?"
        ),
        "rag": True,
        "esperados": (
            "https://jypsac.com/",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR02",
        "pregunta": (
            "Cual es el telefono "
            "de la empresa?"
        ),
        "rag": True,
        "esperados": (
            "946 201 443",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR03",
        "pregunta": (
            "Cual es el numero "
            "de soporte?"
        ),
        "rag": True,
        "esperados": (
            "997 662 381",
        ),
        "prohibidos": (
            "946 201 443",
        ),
    },
    {
        "id": "IR04",
        "pregunta": (
            "A que correo les "
            "puedo escribir?"
        ),
        "rag": True,
        "esperados": (
            "ventas@jypsac.com",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR05",
        "pregunta": (
            "Donde esta ubicada "
            "la tienda?"
        ),
        "rag": True,
        "esperados": (
            "Bolivia 148",
            "2218",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR06",
        "pregunta": (
            "Cual es la otra "
            "direccion publicada?"
        ),
        "rag": True,
        "esperados": (
            "Emilio Fernandez 160",
            "1804",
        ),
        "prohibidos": (
            "Bolivia 148",
        ),
    },
    {
        "id": "IR07",
        "pregunta": (
            "A que se dedica "
            "J&P Perifericos?"
        ),
        "rag": True,
        "esperados": (
            "informatica",
            "tecnologia",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR08",
        "pregunta": (
            "Ofrecen servicios "
            "de ciberseguridad?"
        ),
        "rag": True,
        "esperados": (
            "ciberseguridad",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR09",
        "pregunta": (
            "Realizan recuperacion "
            "de datos?"
        ),
        "rag": True,
        "esperados": (
            "recuperacion",
            "datos",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR10",
        "pregunta": (
            "Tienen soporte "
            "las 24 horas?"
        ),
        "rag": True,
        "esperados": (
            "24/7",
        ),
        "prohibidos": (),
    },
    {
        "id": "IR11",
        "pregunta": (
            "Tienen laptops "
            "en stock ahora?"
        ),
        "rag": False,
        "esperados": (),
        "prohibidos": (),
    },
    {
        "id": "IR12",
        "pregunta": (
            "Cual es el precio "
            "actual de una laptop?"
        ),
        "rag": False,
        "esperados": (),
        "prohibidos": (),
    },
)


def normalizar(texto):
    return " ".join(
        str(
            texto or ""
        ).lower().split()
    )


def ejecutar_caso(caso):
    pregunta = caso[
        "pregunta"
    ]

    resultado_rag = consultar_rag(
        pregunta
    )

    encontrado = bool(
        resultado_rag.get(
            "encontrado",
            False,
        )
    )

    esperado_rag = caso[
        "rag"
    ]

    errores = []

    if encontrado != esperado_rag:
        errores.append(
            "RAG esperado: "
            f"{esperado_rag}; "
            "obtenido: "
            f"{encontrado}"
        )

    respuesta = ""

    if encontrado:
        contexto = str(
            resultado_rag.get(
                "contenido",
                "",
            )
        ).strip()

        if not contexto:
            errores.append(
                "RAG marco encontrado "
                "pero no devolvio contenido."
            )

        else:
            respuesta = generar_respuesta(
                pregunta,
                contexto,
            )

            respuesta_normalizada = (
                normalizar(
                    respuesta
                )
            )

            for esperado in caso[
                "esperados"
            ]:
                if (
                    normalizar(
                        esperado
                    )
                    not in respuesta_normalizada
                ):
                    errores.append(
                        "Falta en respuesta: "
                        f"{esperado}"
                    )

            for prohibido in caso[
                "prohibidos"
            ]:
                if (
                    normalizar(
                        prohibido
                    )
                    in respuesta_normalizada
                ):
                    errores.append(
                        "Aparece dato prohibido: "
                        f"{prohibido}"
                    )

    return {
        "id": caso["id"],
        "pregunta": pregunta,
        "rag_encontrado": encontrado,
        "fuentes": resultado_rag.get(
            "fuentes",
            [],
        ),
        "respuesta": respuesta,
        "aprobado": not errores,
        "errores": errores,
    }


def main():
    print(
        "=" * 60
    )
    print(
        "PRUEBA IA REAL + RAG REAL"
    )
    print(
        "=" * 60
    )

    if not rag_disponible():
        print(
            "ERROR: RAG real "
            "no disponible."
        )
        raise SystemExit(1)

    if not ia_disponible():
        print(
            "ERROR: IA real "
            "no disponible."
        )
        raise SystemExit(1)

    print(
        "RAG real disponible."
    )
    print(
        "IA real disponible."
    )
    print()

    resultados = [
        ejecutar_caso(
            caso
        )
        for caso in CASOS
    ]

    for numero, resultado in enumerate(
        resultados,
        start=1,
    ):
        estado = (
            "OK"
            if resultado[
                "aprobado"
            ]
            else "FALLO"
        )

        print(
            f"[{numero:02d}/"
            f"{len(resultados)}] "
            f"{resultado['id']} "
            f"{estado}"
        )

        print(
            "Pregunta:",
            resultado[
                "pregunta"
            ],
        )

        print(
            "RAG:",
            resultado[
                "rag_encontrado"
            ],
        )

        print(
            "Fuentes:",
            resultado[
                "fuentes"
            ],
        )

        if resultado[
            "respuesta"
        ]:
            print(
                "Respuesta:",
                resultado[
                    "respuesta"
                ],
            )

        for error in resultado[
            "errores"
        ]:
            print(
                "Error:",
                error,
            )

        print()

    aprobados = sum(
        resultado[
            "aprobado"
        ]
        for resultado in resultados
    )

    total = len(
        resultados
    )

    print(
        "=" * 60
    )
    print(
        "RESULTADO IA + RAG"
    )
    print(
        "=" * 60
    )

    print(
        f"Aprobados: "
        f"{aprobados}/{total}"
    )

    print(
        f"Fallidos: "
        f"{total - aprobados}"
    )

    porcentaje = (
        aprobados
        / total
        * 100
    )

    print(
        "Tasa: "
        f"{porcentaje:.2f}%"
    )


if __name__ == "__main__":
    main()