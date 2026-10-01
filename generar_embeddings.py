from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

RUTA_BASE = Path(__file__).resolve().parent
RUTA_CONOCIMIENTO = RUTA_BASE / "conocimiento"
RUTA_CHROMA = RUTA_BASE / "chroma_db"

NOMBRE_COLECCION = "empresa_kb"

MODELO_EMBEDDINGS = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

ARCHIVOS_INDEXABLES = {
    "01_empresa.txt": "empresa",
    "02_productos_y_categorias.txt": "productos",
    "03_servicios.txt": "servicio",
    "04_planes_soporte.txt": "plan",
    "05_compras_y_pagos.txt": "compras_pagos",
    "06_envios_y_recojo.txt": "envios",
    "07_garantia.txt": "garantia",
    "08_contacto.txt": "contacto",
    "09_preguntas_frecuentes.txt": "faq",
}


def limpiar_texto(texto):
    lineas = [
        linea.strip()
        for linea in texto.splitlines()
    ]

    return "\n".join(
        linea
        for linea in lineas
        if linea
    ).strip()


def parece_titulo(texto):
    texto = texto.strip()

    if not texto:
        return False

    if len(texto) > 90:
        return False

    return texto.upper() == texto


def dividir_en_bloques(texto):
    bloques = [
        bloque.strip()
        for bloque in texto.split("\n\n")
        if bloque.strip()
    ]

    return bloques


def combinar_titulos(bloques):
    resultado = []
    indice = 0

    while indice < len(bloques):
        bloque = bloques[indice]

        if (
            parece_titulo(bloque)
            and indice + 1 < len(bloques)
        ):
            combinado = (
                f"{bloque}\n"
                f"{bloques[indice + 1]}"
            )

            resultado.append(
                limpiar_texto(combinado)
            )

            indice += 2
            continue

        resultado.append(
            limpiar_texto(bloque)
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


def cargar_documentos():
    documentos = []

    for nombre_archivo, tipo in (
        ARCHIVOS_INDEXABLES.items()
    ):
        ruta = (
            RUTA_CONOCIMIENTO
            / nombre_archivo
        )

        if not ruta.exists():
            print(
                "[ADVERTENCIA] "
                f"No existe: {nombre_archivo}"
            )
            continue

        texto = ruta.read_text(
            encoding="utf-8"
        )

        chunks = crear_chunks(
            texto
        )

        for numero, contenido in enumerate(
            chunks,
            start=1,
        ):
            documentos.append(
                {
                    "id": (
                        f"{ruta.stem}"
                        f"-{numero:04d}"
                    ),
                    "contenido": contenido,
                    "metadata": {
                        "source": nombre_archivo,
                        "chunk_type": tipo,
                        "chunk_number": numero,
                    },
                }
            )

    return documentos


def crear_embedding_function():
    return (
        embedding_functions
        .SentenceTransformerEmbeddingFunction(
            model_name=MODELO_EMBEDDINGS
        )
    )


def reconstruir_base():
    documentos = cargar_documentos()

    if not documentos:
        print(
            "No se encontraron documentos "
            "para indexar."
        )
        return

    cliente = chromadb.PersistentClient(
        path=str(RUTA_CHROMA)
    )

    colecciones = [
        coleccion.name
        for coleccion in cliente.list_collections()
    ]

    if NOMBRE_COLECCION in colecciones:
        print(
            "Eliminando colección anterior:",
            NOMBRE_COLECCION,
        )

        cliente.delete_collection(
            NOMBRE_COLECCION
        )

    embedding_fn = (
        crear_embedding_function()
    )

    coleccion = cliente.create_collection(
        name=NOMBRE_COLECCION,
        embedding_function=embedding_fn,
        metadata={
            "hnsw:space": "cosine",
        },
    )

    coleccion.add(
        ids=[
            item["id"]
            for item in documentos
        ],
        documents=[
            item["contenido"]
            for item in documentos
        ],
        metadatas=[
            item["metadata"]
            for item in documentos
        ],
    )

    print()
    print(
        "Base vectorial generada correctamente."
    )

    print(
        "Colección:",
        NOMBRE_COLECCION,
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