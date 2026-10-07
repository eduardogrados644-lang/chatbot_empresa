from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

RUTA_BASE = Path(__file__).resolve().parent

RUTA_CONOCIMIENTO = (
    RUTA_BASE
    / "conocimiento"
)

RUTA_CHROMA = (
    RUTA_BASE
    / "chroma_db"
)

NOMBRE_COLECCION = "empresa_kb"

MODELO_EMBEDDINGS = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)


def limpiar_texto(texto):
    lineas = [
        linea.strip()
        for linea in texto.splitlines()
    ]

    lineas_limpias = []

    for linea in lineas:
        if linea:
            lineas_limpias.append(
                linea
            )

    return "\n".join(
        lineas_limpias
    ).strip()


def dividir_en_bloques(texto):
    return [
        bloque.strip()
        for bloque in texto.split(
            "\n\n"
        )
        if bloque.strip()
    ]


def parece_titulo(texto):
    texto = texto.strip()

    if not texto:
        return False

    if len(texto) > 100:
        return False

    return (
        texto.upper()
        == texto
    )


def combinar_titulos(
    bloques,
):
    resultado = []

    indice = 0

    while indice < len(
        bloques
    ):
        bloque = bloques[
            indice
        ]

        if (
            parece_titulo(
                bloque
            )
            and indice + 1
            < len(bloques)
        ):
            siguiente = bloques[
                indice + 1
            ]

            combinado = (
                f"{bloque}\n"
                f"{siguiente}"
            )

            resultado.append(
                limpiar_texto(
                    combinado
                )
            )

            indice += 2

            continue

        resultado.append(
            limpiar_texto(
                bloque
            )
        )

        indice += 1

    return resultado


def crear_chunks(texto):
    bloques = dividir_en_bloques(
        texto
    )

    bloques = combinar_titulos(
        bloques
    )

    return [
        bloque
        for bloque in bloques
        if len(bloque) >= 20
    ]


def detectar_rol(
    contenido,
):
    contenido_mayusculas = (
        contenido.upper()
    )

    if (
        "PREGUNTA:"
        in contenido_mayusculas
        and "RESPUESTA:"
        in contenido_mayusculas
    ):
        return "faq"

    return "contenido"


def extraer_seccion(
    contenido,
):
    lineas = [
        linea.strip()
        for linea
        in contenido.splitlines()
        if linea.strip()
    ]

    if not lineas:
        return "sin_seccion"

    for linea in lineas:
        if (
            linea.upper()
            .startswith(
                "PREGUNTA:"
            )
        ):
            return linea

    return lineas[0]


def obtener_categoria(
    ruta,
):
    relativa = (
        ruta.relative_to(
            RUTA_CONOCIMIENTO
        )
    )

    if (
        len(
            relativa.parts
        )
        > 1
    ):
        return relativa.parts[0]

    return "general"


def obtener_tema(
    ruta,
):
    return (
        ruta.stem
        .lower()
        .replace(
            " ",
            "_",
        )
    )


def obtener_fuente(
    ruta,
):
    relativa = (
        ruta.relative_to(
            RUTA_CONOCIMIENTO
        )
    )

    return (
        relativa
        .as_posix()
    )


def buscar_archivos():
    if not (
        RUTA_CONOCIMIENTO
        .exists()
    ):
        return []

    return sorted(
        archivo
        for archivo
        in RUTA_CONOCIMIENTO.rglob(
            "*.txt"
        )
        if archivo.is_file()
    )


def cargar_documentos():
    documentos = []

    archivos = buscar_archivos()

    print(
        "Archivos detectados:",
        len(archivos),
    )

    for ruta in archivos:
        fuente = obtener_fuente(
            ruta
        )

        categoria = (
            obtener_categoria(
                ruta
            )
        )

        tema = obtener_tema(
            ruta
        )

        texto = ruta.read_text(
            encoding="utf-8"
        )

        chunks = crear_chunks(
            texto
        )

        print(
            "-",
            fuente,
            "->",
            len(chunks),
            "chunks",
        )

        for numero, contenido in enumerate(
            chunks,
            start=1,
        ):
            identificador = (
                fuente
                .replace(
                    "/",
                    "__",
                )
                .replace(
                    ".txt",
                    "",
                )
            )

            documentos.append(
                {
                    "id": (
                        f"{identificador}"
                        f"-{numero:04d}"
                    ),
                    "contenido": (
                        contenido
                    ),
                    "metadata": {
                        "source": fuente,
                        "category": (
                            categoria
                        ),
                        "topic": tema,
                        "chunk_number": (
                            numero
                        ),
                        "content_role": (
                            detectar_rol(
                                contenido
                            )
                        ),
                        "section": (
                            extraer_seccion(
                                contenido
                            )
                        ),
                    },
                }
            )

    return documentos


def crear_embedding_function():
    return (
        embedding_functions
        .SentenceTransformerEmbeddingFunction(
            model_name=(
                MODELO_EMBEDDINGS
            )
        )
    )


def reconstruir_base():
    documentos = (
        cargar_documentos()
    )

    if not documentos:
        print()
        print(
            "No se encontraron "
            "documentos para indexar."
        )

        return

    cliente = (
        chromadb.PersistentClient(
            path=str(
                RUTA_CHROMA
            )
        )
    )

    colecciones = [
        coleccion.name
        for coleccion
        in cliente.list_collections()
    ]

    if (
        NOMBRE_COLECCION
        in colecciones
    ):
        print()
        print(
            "Eliminando colección "
            "anterior:",
            NOMBRE_COLECCION,
        )

        cliente.delete_collection(
            NOMBRE_COLECCION
        )

    embedding_function = (
        crear_embedding_function()
    )

    coleccion = (
        cliente.create_collection(
            name=(
                NOMBRE_COLECCION
            ),
            embedding_function=(
                embedding_function
            ),
            metadata={
                "hnsw:space": (
                    "cosine"
                )
            },
        )
    )

    coleccion.add(
        ids=[
            item["id"]
            for item
            in documentos
        ],
        documents=[
            item["contenido"]
            for item
            in documentos
        ],
        metadatas=[
            item["metadata"]
            for item
            in documentos
        ],
    )

    print()
    print(
        "Base vectorial "
        "generada correctamente."
    )

    print(
        "Colección:",
        NOMBRE_COLECCION,
    )

    print(
        "Archivos:",
        len(
            buscar_archivos()
        ),
    )

    print(
        "Chunks:",
        len(documentos),
    )

    print(
        "Ruta:",
        RUTA_CHROMA,
    )


if __name__ == "__main__":
    reconstruir_base()