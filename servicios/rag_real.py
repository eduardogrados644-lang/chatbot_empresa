from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions

RUTA_BASE = (
    Path(__file__)
    .resolve()
    .parent
    .parent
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

DISTANCIA_MAXIMA = 0.40
N_RESULTADOS = 3


def crear_embedding_function():
    return (
        embedding_functions
        .SentenceTransformerEmbeddingFunction(
            model_name=MODELO_EMBEDDINGS
        )
    )


def obtener_coleccion():
    if not RUTA_CHROMA.exists():
        return None

    cliente = chromadb.PersistentClient(
        path=str(RUTA_CHROMA)
    )

    nombres = [
        coleccion.name
        for coleccion in cliente.list_collections()
    ]

    if NOMBRE_COLECCION not in nombres:
        return None

    return cliente.get_collection(
        name=NOMBRE_COLECCION,
        embedding_function=(
            crear_embedding_function()
        ),
    )


def disponible():
    return obtener_coleccion() is not None


def consultar_rag(
    pregunta,
    n_resultados=N_RESULTADOS,
    distancia_maxima=DISTANCIA_MAXIMA,
):
    coleccion = obtener_coleccion()

    if coleccion is None:
        return {
            "encontrado": False,
            "contenido": "",
            "fuentes": [],
            "resultados": [],
        }

    resultados = coleccion.query(
        query_texts=[pregunta],
        n_results=n_resultados,
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    documentos = resultados.get(
        "documents",
        [[]],
    )[0]

    metadatos = resultados.get(
        "metadatas",
        [[]],
    )[0]

    distancias = resultados.get(
        "distances",
        [[]],
    )[0]

    encontrados = []

    for documento, metadata, distancia in zip(
        documentos,
        metadatos,
        distancias,
    ):
        if distancia > distancia_maxima:
            continue

        encontrados.append(
            {
                "contenido": documento,
                "metadata": metadata,
                "distancia": distancia,
            }
        )

    if not encontrados:
        return {
            "encontrado": False,
            "contenido": "",
            "fuentes": [],
            "resultados": [],
        }

    contenido = "\n\n".join(
        item["contenido"]
        for item in encontrados
    )

    fuentes = list(
        dict.fromkeys(
            item["metadata"].get(
                "source",
                "desconocido",
            )
            for item in encontrados
        )
    )

    return {
        "encontrado": True,
        "contenido": contenido,
        "fuentes": fuentes,
        "resultados": encontrados,
    }