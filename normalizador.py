import string
import unicodedata

SIGNOS_EXTRA = "¿¡“”‘’«»"
SIGNOS_PUNTUACION = string.punctuation + SIGNOS_EXTRA


def normalizar_texto(texto):
    texto = texto.lower()

    texto = "".join(
        letra
        for letra in unicodedata.normalize(
            "NFD",
            texto,
        )
        if unicodedata.category(letra) != "Mn"
    )

    texto = texto.translate(
        str.maketrans(
            "",
            "",
            SIGNOS_PUNTUACION,
        )
    )

    return " ".join(
        texto.split()
    )