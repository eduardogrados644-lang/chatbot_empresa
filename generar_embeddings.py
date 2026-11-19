from pathlib import Path
from hashlib import sha256
from uuid import uuid4

import chromadb
from chromadb.utils import embedding_functions

from servicios.procesador_modular import EXTRACTORES, procesar_documento_seguro

from servicios.versionado_rag import (
    bloqueo_sincronizacion,
    publicar_coleccion_activa,
)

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
    if not RUTA_CONOCIMIENTO.exists():
        return []

    return sorted(
        archivo
        for archivo in RUTA_CONOCIMIENTO.rglob("*")
        if archivo.is_file()
        and archivo.suffix.lower() in EXTRACTORES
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

        
        resultado = procesar_documento_seguro(ruta)
        
        if not resultado.get("exito"):
            raise ValueError(
                f"No se pudo procesar {ruta.name}: "
                f"{resultado.get('error', 'Error desconocido')}"
            )
        
        texto = resultado["contenido"]
        
        if not texto.strip():
            raise ValueError(
                f"El documento {ruta.name} no contiene texto extraíble."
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
            # El hash estable evita colisiones entre rutas y extensiones.
            identificador = sha256(
                fuente.encode("utf-8")
            ).hexdigest()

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


def preparar_base():
    """Crea y valida una colección nueva SIN tocar la colección en servicio."""
    documentos = cargar_documentos()
    if not documentos:
        raise ValueError(
            "No se encontraron chunks válidos. Se conserva el RAG anterior."
        )

    cliente = chromadb.PersistentClient(path=str(RUTA_CHROMA))
    nombre = f"{NOMBRE_COLECCION}_v_{uuid4().hex}"
    embedding_function = crear_embedding_function()
    creada = False
    validada = False

    try:
        coleccion = cliente.create_collection(
            name=nombre,
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )
        creada = True
        # Evita sobrepasar el tamaño máximo de lote de algunas versiones.
        for inicio in range(0, len(documentos), 100):
            lote = documentos[inicio:inicio + 100]
            coleccion.add(
                ids=[item["id"] for item in lote],
                documents=[item["contenido"] for item in lote],
                metadatas=[item["metadata"] for item in lote],
            )

        if coleccion.count() != len(documentos):
            raise RuntimeError("ChromaDB no indexó todos los documentos.")
        validada = True
    finally:
        if creada and not validada:
            # Una colección incompleta nunca se publica como activa.
            try:
                cliente.delete_collection(name=nombre)
            except (OSError, RuntimeError, ValueError, KeyError) as error:
                print(f"No se pudo eliminar la colección provisional {nombre}: {error}")

    print("Colección provisional validada:", nombre)
    print("Chunks indexados:", len(documentos))
    return nombre


def reconstruir_base():
    """Reconstrucción manual segura: conservar la anterior hasta publicar."""
    from cache import limpiar_cache
    from servicios.rag_real import obtener_coleccion, recargar_rag
    from servicios.versionado_rag import (
        RUTA_MANIFIESTO,
        leer_coleccion_activa,
        restaurar_coleccion_anterior,
    )

    with bloqueo_sincronizacion():
        anterior = leer_coleccion_activa()
        existia = RUTA_MANIFIESTO.exists()
        nueva = preparar_base()
        publicada = False
        validada = False
        try:
            # Si la caché está corrupta, no se cambia la colección activa.
            limpiar_cache()
            publicar_coleccion_activa(nueva)
            publicada = True
            recargar_rag()
            activa = obtener_coleccion()
            if (
                activa is None
                or activa.name != nueva
                or activa.count() < 1
            ):
                raise RuntimeError("El RAG no pudo abrir la colección nueva.")
            validada = True
        finally:
            if not validada:
                if publicada:
                    restaurar_coleccion_anterior(anterior, existia)
                print("No se activó la colección nueva. La anterior sigue intacta.")

        print("Colección RAG activada:", nueva)
        return nueva


if __name__ == "__main__":
    reconstruir_base()
