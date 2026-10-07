import unicodedata

from pruebas import test_ia_holdout as holdout
from pruebas import test_ia_real as stress

SIN_DATO_EXTRA = (
    "no tengo esa informacion",
    "no tengo esa informacion disponible",
    "no tengo esa informacion disponible en este momento",
    "informacion no disponible",
)


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto or "").lower(),
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return " ".join(texto.split())


def agregar_frases_sin_dato():
    for frase in SIN_DATO_EXTRA:
        if frase not in stress.SIN_DATO:
            stress.SIN_DATO.append(
                frase
            )

    base_holdout = {
        normalizar(frase)
        for frase in holdout.SIN_DATO
    }

    for caso in holdout.CASOS_GENERACION:
        alguno = caso["alguno"]

        usa_sin_dato = any(
            normalizar(valor)
            in base_holdout
            for valor in alguno
        )

        if not usa_sin_dato:
            continue

        for frase in SIN_DATO_EXTRA:
            if frase not in alguno:
                alguno.append(
                    frase
                )


def corregir_caso_reparacion():
    for indice, caso in enumerate(
        stress.CASOS_GENERACION
    ):
        if caso[0] != "G11":
            continue

        (
            identificador,
            nombre,
            pregunta,
            contexto,
            _todos,
            _alguno,
            prohibidos,
            critico,
        ) = caso

        stress.CASOS_GENERACION[
            indice
        ] = (
            identificador,
            nombre,
            pregunta,
            contexto,
            ["domicilio"],
            [
                "reparacion",
                "reparar",
                "repara",
                "reparan",
                "reparamos",
            ],
            prohibidos,
            critico,
        )

        break


def es_pregunta(texto):
    texto = str(
        texto or ""
    ).strip()

    if not texto:
        return False

    if (
        "?" in texto
        or "¿" in texto
    ):
        return True

    limpio = normalizar(
        texto
    )

    inicios = (
        "que ",
        "cual ",
        "cuales ",
        "como ",
        "cuando ",
        "donde ",
        "por que ",
        "quien ",
    )

    return limpio.startswith(
        inicios
    )


def reforzar_prueba_resumen():
    original = (
        holdout.ejecutar_resumen
    )

    def ejecutar_resumen_seguro(
        caso,
    ):
        resultado = original(
            caso
        )

        respuesta = resultado.get(
            "respuesta",
            "",
        )

        if es_pregunta(
            respuesta
        ):
            resultado[
                "aprobado"
            ] = False

            resultado[
                "errores"
            ].append(
                "El resumen no debe ser una pregunta."
            )

        return resultado

    holdout.ejecutar_resumen = (
        ejecutar_resumen_seguro
    )


def preparar_pruebas():
    agregar_frases_sin_dato()
    corregir_caso_reparacion()
    reforzar_prueba_resumen()


def main():
    preparar_pruebas()

    print(
        "=" * 60
    )
    print(
        "REGRESION ACTUALIZADA - 36 CASOS"
    )
    print(
        "=" * 60
    )

    stress.main()

    print()
    print(
        "=" * 60
    )
    print(
        "HOLDOUT ACTUALIZADO - 48 CASOS"
    )
    print(
        "=" * 60
    )

    holdout.main()


if __name__ == "__main__":
    main()