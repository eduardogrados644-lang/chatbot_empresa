import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

from detector_conflictos import detectar_conflictos
from generar_embeddings import reconstruir_base
from servicios.rag_real import recargar_rag

RUTA_BASE = Path(__file__).resolve().parent

RUTA_CONOCIMIENTO = (
    RUTA_BASE
    / "conocimiento"
)

RUTA_DATOS = (
    RUTA_BASE
    / "datos"
)

RUTA_ESTADO = (
    RUTA_DATOS
    / "estado_conocimiento.json"
)

RUTA_SNAPSHOT = (
    RUTA_DATOS
    / "conocimiento_aceptado"
)

RUTA_HISTORIAL = (
    RUTA_DATOS
    / "historial_conocimiento"
)

VERSION_ESTADO = 8
MAX_VERSIONES_HISTORIAL = 20


def obtener_fecha_utc():
    return datetime.now(
        UTC
    )


def obtener_id_version():
    return (
        obtener_fecha_utc()
        .strftime(
            "%Y%m%dT%H%M%S%fZ"
        )
    )


def calcular_hash(ruta):
    sha256 = hashlib.sha256()

    with ruta.open("rb") as archivo:
        while True:
            bloque = archivo.read(
                65536
            )

            if not bloque:
                break

            sha256.update(
                bloque
            )

    return sha256.hexdigest()


def obtener_ruta_relativa(ruta):
    return (
        ruta.relative_to(
            RUTA_CONOCIMIENTO
        )
        .as_posix()
    )


def buscar_archivos():
    if not RUTA_CONOCIMIENTO.exists():
        return []

    return sorted(
        archivo
        for archivo
        in RUTA_CONOCIMIENTO.rglob(
            "*.txt"
        )
        if archivo.is_file()
    )


def analizar_conocimiento_actual():
    archivos = {}

    for ruta in buscar_archivos():
        relativa = obtener_ruta_relativa(
            ruta
        )

        archivos[relativa] = {
            "hash": calcular_hash(
                ruta
            ),
            "tamano": (
                ruta.stat().st_size
            ),
        }

    return archivos


def crear_estado(archivos):
    return {
        "version": VERSION_ESTADO,
        "ultima_sincronizacion": (
            obtener_fecha_utc()
            .isoformat(
                timespec="seconds"
            )
        ),
        "archivos": archivos,
    }


def guardar_estado(archivos):
    RUTA_DATOS.mkdir(
        parents=True,
        exist_ok=True,
    )

    estado = crear_estado(
        archivos
    )

    RUTA_ESTADO.write_text(
        json.dumps(
            estado,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def cargar_estado():
    if not RUTA_ESTADO.exists():
        return None

    try:
        contenido = (
            RUTA_ESTADO.read_text(
                encoding="utf-8"
            )
        )

        estado = json.loads(
            contenido
        )

    except (
        json.JSONDecodeError,
        OSError,
    ):
        return None

    if not isinstance(
        estado,
        dict,
    ):
        return None

    archivos = estado.get(
        "archivos"
    )

    if not isinstance(
        archivos,
        dict,
    ):
        return None

    return estado


def comparar_estados(
    anteriores,
    actuales,
):
    rutas_anteriores = set(
        anteriores
    )

    rutas_actuales = set(
        actuales
    )

    nuevos = sorted(
        rutas_actuales
        - rutas_anteriores
    )

    eliminados = sorted(
        rutas_anteriores
        - rutas_actuales
    )

    modificados = []

    comunes = (
        rutas_anteriores
        & rutas_actuales
    )

    for ruta in sorted(
        comunes
    ):
        hash_anterior = (
            anteriores[
                ruta
            ].get(
                "hash",
                "",
            )
        )

        hash_actual = (
            actuales[
                ruta
            ].get(
                "hash",
                "",
            )
        )

        if (
            hash_anterior
            != hash_actual
        ):
            modificados.append(
                ruta
            )

    return {
        "nuevos": nuevos,
        "modificados": modificados,
        "eliminados": eliminados,
    }


def copiar_archivo(
    origen,
    destino,
):
    destino.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copy2(
        origen,
        destino,
    )


def crear_snapshot_actual():
    if RUTA_SNAPSHOT.exists():
        shutil.rmtree(
            RUTA_SNAPSHOT
        )

    RUTA_SNAPSHOT.mkdir(
        parents=True,
        exist_ok=True,
    )

    for ruta in buscar_archivos():
        relativa = (
            ruta.relative_to(
                RUTA_CONOCIMIENTO
            )
        )

        destino = (
            RUTA_SNAPSHOT
            / relativa
        )

        copiar_archivo(
            ruta,
            destino,
        )


def asegurar_snapshot():
    if RUTA_SNAPSHOT.exists():
        return

    print()
    print(
        "Creando copia aceptada "
        "del conocimiento actual..."
    )

    crear_snapshot_actual()

    print(
        "Snapshot inicial creado."
    )


def leer_snapshot(
    ruta_relativa,
):
    ruta = (
        RUTA_SNAPSHOT
        / ruta_relativa
    )

    if not ruta.exists():
        return ""

    try:
        return ruta.read_text(
            encoding="utf-8"
        )

    except OSError:
        return ""


def leer_actual(
    ruta_relativa,
):
    ruta = (
        RUTA_CONOCIMIENTO
        / ruta_relativa
    )

    if not ruta.exists():
        return ""

    try:
        return ruta.read_text(
            encoding="utf-8"
        )

    except OSError:
        return ""


def resumir_texto(
    texto,
    limite=500,
):
    texto = texto.strip()

    if len(texto) <= limite:
        return texto

    return (
        texto[:limite]
        + "\n..."
    )


def solicitar_opcion(
    pregunta,
    opcion_a,
):
    while True:
        print()
        print(
            pregunta
        )

        print()
        print(
            f"[A] {opcion_a}"
        )

        print(
            "[B] Cancelar"
        )

        print()

        respuesta = input(
            "Seleccione una opción: "
        )

        respuesta = (
            respuesta
            .strip()
            .lower()
        )

        if respuesta == "a":
            return True

        if respuesta == "b":
            return False

        print()
        print(
            "Opción no válida."
        )

        print(
            "Escriba A o B."
        )


def solicitar_opcion_conflicto():
    while True:
        print()
        print(
            "¿Qué desea hacer con "
            "este conflicto?"
        )

        print()
        print(
            "[A] Mantener ambas "
            "informaciones"
        )

        print(
            "[B] Reemplazar la "
            "información anterior"
        )

        print(
            "[C] Cancelar operación"
        )

        print()

        respuesta = input(
            "Seleccione una opción: "
        )

        respuesta = (
            respuesta
            .strip()
            .lower()
        )

        if respuesta == "a":
            return "mantener"

        if respuesta == "b":
            return "reemplazar"

        if respuesta == "c":
            return "cancelar"

        print()
        print(
            "Opción no válida."
        )

        print(
            "Escriba A, B o C."
        )


def restaurar_desde_snapshot(
    ruta_relativa,
):
    origen = (
        RUTA_SNAPSHOT
        / ruta_relativa
    )

    destino = (
        RUTA_CONOCIMIENTO
        / ruta_relativa
    )

    if not origen.exists():
        return False

    copiar_archivo(
        origen,
        destino,
    )

    return True


def eliminar_archivo_nuevo(
    ruta_relativa,
):
    ruta = (
        RUTA_CONOCIMIENTO
        / ruta_relativa
    )

    if not ruta.exists():
        return

    ruta.unlink()

    carpeta = ruta.parent

    while (
        carpeta
        != RUTA_CONOCIMIENTO
        and carpeta.exists()
    ):
        try:
            carpeta.rmdir()
        except OSError:
            break

        carpeta = carpeta.parent


def eliminar_archivo_activo(
    ruta_relativa,
):
    ruta = (
        RUTA_CONOCIMIENTO
        / ruta_relativa
    )

    if not ruta.exists():
        return False

    try:
        ruta.unlink()
    except OSError:
        return False

    return True


def restaurar_todos_los_cambios(
    cambios,
):
    for ruta in cambios[
        "nuevos"
    ]:
        eliminar_archivo_nuevo(
            ruta
        )

    for ruta in cambios[
        "modificados"
    ]:
        restaurar_desde_snapshot(
            ruta
        )

    for ruta in cambios[
        "eliminados"
    ]:
        restaurar_desde_snapshot(
            ruta
        )


def mostrar_modificacion(ruta):
    anterior = leer_snapshot(
        ruta
    )

    actual = leer_actual(
        ruta
    )

    print()
    print(
        "-" * 65
    )

    print(
        "POSIBLE REEMPLAZO DETECTADO"
    )

    print(
        "Archivo:",
        ruta,
    )

    print()
    print(
        "VERSIÓN ANTERIOR:"
    )

    print(
        resumir_texto(
            anterior
        )
    )

    print()
    print(
        "VERSIÓN NUEVA:"
    )

    print(
        resumir_texto(
            actual
        )
    )


def mostrar_cambios(cambios):
    nuevos = cambios[
        "nuevos"
    ]

    modificados = cambios[
        "modificados"
    ]

    eliminados = cambios[
        "eliminados"
    ]

    print()
    print(
        "=" * 65
    )

    print(
        "CAMBIOS EN EL CONOCIMIENTO"
    )

    print(
        "=" * 65
    )

    if nuevos:
        print()
        print(
            "INFORMACIÓN NUEVA:"
        )

        for ruta in nuevos:
            print(
                "+",
                ruta,
            )

    if modificados:
        print()
        print(
            "INFORMACIÓN MODIFICADA:"
        )

        for ruta in modificados:
            print(
                "~",
                ruta,
            )

    if eliminados:
        print()
        print(
            "INFORMACIÓN ELIMINADA:"
        )

        for ruta in eliminados:
            print(
                "-",
                ruta,
            )

    if (
        not nuevos
        and not modificados
        and not eliminados
    ):
        print()
        print(
            "No se detectaron cambios."
        )


def hay_cambios(cambios):
    return any(
        (
            cambios["nuevos"],
            cambios["modificados"],
            cambios["eliminados"],
        )
    )


def mostrar_conflicto(
    conflicto,
    indice,
    total,
):
    print()
    print(
        "=" * 65
    )

    print(
        f"CONFLICTO {indice} "
        f"DE {total}"
    )

    print(
        "=" * 65
    )

    tipo = conflicto.get(
        "tipo_conflicto",
        "desconocido",
    )

    print()
    print(
        "Tipo de conflicto:"
    )

    if tipo == "numerico":
        print(
            "Valores diferentes"
        )

    elif tipo == "polaridad":
        print(
            "Afirmación / negación"
        )

    else:
        print(
            tipo
        )

    print()
    print(
        "Archivo anterior:"
    )

    print(
        conflicto[
            "archivo_anterior"
        ]
    )

    print()
    print(
        "Archivo nuevo:"
    )

    print(
        conflicto[
            "archivo_nuevo"
        ]
    )

    print()
    print(
        "Información anterior:"
    )

    print(
        conflicto[
            "texto_anterior"
        ]
    )

    print()
    print(
        "Información nueva:"
    )

    print(
        conflicto[
            "texto_nuevo"
        ]
    )

    if tipo == "numerico":
        print()
        print(
            "Valor anterior:",
            conflicto[
                "valor_anterior"
            ],
            conflicto[
                "unidad"
            ],
        )

        print(
            "Valor nuevo:",
            conflicto[
                "valor_nuevo"
            ],
            conflicto[
                "unidad"
            ],
        )

    elif tipo == "polaridad":
        print()
        print(
            "Estado anterior:",
            conflicto[
                "polaridad_anterior"
            ],
        )

        print(
            "Estado nuevo:",
            conflicto[
                "polaridad_nueva"
            ],
        )

    print()
    print(
        "Similitud de contexto:",
        f"{conflicto['similitud']:.2f}",
    )


def resolver_conflictos(
    cambios,
):
    rutas_a_revisar = (
        cambios["nuevos"]
        + cambios["modificados"]
    )

    if not rutas_a_revisar:
        return True

    conflictos = detectar_conflictos(
        rutas_a_revisar
    )

    if not conflictos:
        return True

    print()
    print(
        "=" * 65
    )

    print(
        "POSIBLES CONFLICTOS "
        "DETECTADOS"
    )

    print(
        "=" * 65
    )

    print()
    print(
        "Se encontraron:",
        len(conflictos),
        "posible(s) conflicto(s).",
    )

    archivos_a_retirar = set()

    total = len(
        conflictos
    )

    for indice, conflicto in enumerate(
        conflictos,
        start=1,
    ):
        mostrar_conflicto(
            conflicto,
            indice,
            total,
        )

        decision = (
            solicitar_opcion_conflicto()
        )

        if decision == "cancelar":
            return False

        if decision == "mantener":
            continue

        archivo_anterior = conflicto[
            "archivo_anterior"
        ]

        archivos_a_retirar.add(
            archivo_anterior
        )

    if not archivos_a_retirar:
        return True

    print()
    print(
        "=" * 65
    )

    print(
        "ARCHIVOS ANTERIORES "
        "QUE SERÁN RETIRADOS"
    )

    print(
        "=" * 65
    )

    for ruta in sorted(
        archivos_a_retirar
    ):
        print(
            "-",
            ruta,
        )

    confirmado = solicitar_opcion(
        "Los archivos anteriores "
        "quedarán guardados en el "
        "historial y dejarán de estar "
        "activos. ¿Desea continuar?",
        "Confirmar reemplazo",
    )

    if not confirmado:
        return False

    retirados = []

    for ruta in sorted(
        archivos_a_retirar
    ):
        eliminado = (
            eliminar_archivo_activo(
                ruta
            )
        )

        if eliminado:
            retirados.append(
                ruta
            )

            print()
            print(
                "Archivo anterior "
                "retirado del "
                "conocimiento activo:"
            )

            print(
                ruta
            )

            continue

        print()
        print(
            "No fue posible retirar:"
        )

        print(
            ruta
        )

        print()
        print(
            "Restaurando archivos "
            "retirados durante "
            "esta operación..."
        )

        for ruta_retirada in retirados:
            restaurar_desde_snapshot(
                ruta_retirada
            )

        return False

    return True


def confirmar_nuevos(cambios):
    nuevos = cambios[
        "nuevos"
    ]

    if not nuevos:
        return True

    print()
    print(
        "=" * 65
    )

    print(
        "REVISIÓN DE INFORMACIÓN NUEVA"
    )

    print(
        "=" * 65
    )

    for ruta in nuevos:
        print()
        print(
            "Archivo nuevo:",
            ruta,
        )

        contenido = leer_actual(
            ruta
        )

        if contenido:
            print()
            print(
                resumir_texto(
                    contenido
                )
            )

        confirmado = solicitar_opcion(
            "¿Desea agregar esta "
            "información al RAG?",
            "Agregar información",
        )

        if not confirmado:
            return False

    return True


def revisar_modificaciones(cambios):
    modificados = cambios[
        "modificados"
    ]

    if not modificados:
        return True

    print()
    print(
        "=" * 65
    )

    print(
        "REVISIÓN DE MODIFICACIONES"
    )

    print(
        "=" * 65
    )

    for ruta in modificados:
        mostrar_modificacion(
            ruta
        )

        confirmado = solicitar_opcion(
            "¿Desea aceptar esta "
            "modificación?",
            "Aceptar modificación",
        )

        if not confirmado:
            return False

    return True


def confirmar_eliminaciones(
    cambios,
):
    eliminados = cambios[
        "eliminados"
    ]

    if not eliminados:
        return True

    print()
    print(
        "=" * 65
    )

    print(
        "CONFIRMACIÓN DE ELIMINACIONES"
    )

    print(
        "=" * 65
    )

    for ruta in eliminados:
        print()
        print(
            "Archivo:"
        )

        print(
            ruta
        )

        contenido_anterior = (
            leer_snapshot(
                ruta
            )
        )

        if contenido_anterior:
            print()
            print(
                "Contenido anterior:"
            )

            print(
                resumir_texto(
                    contenido_anterior
                )
            )

        confirmado = solicitar_opcion(
            "¿Desea retirar esta "
            "información del RAG?",
            "Retirar información",
        )

        if not confirmado:
            return False

    return True


def crear_backup_version(
    cambios,
):
    version_id = (
        obtener_id_version()
    )

    ruta_version = (
        RUTA_HISTORIAL
        / version_id
    )

    ruta_version.mkdir(
        parents=True,
        exist_ok=True,
    )

    rutas_respaldo = sorted(
        set(
            cambios["modificados"]
            + cambios["eliminados"]
        )
    )

    for ruta_relativa in (
        rutas_respaldo
    ):
        origen = (
            RUTA_SNAPSHOT
            / ruta_relativa
        )

        if not origen.exists():
            continue

        destino = (
            ruta_version
            / ruta_relativa
        )

        copiar_archivo(
            origen,
            destino,
        )

    manifiesto = {
        "version": version_id,
        "fecha": (
            obtener_fecha_utc()
            .isoformat(
                timespec="seconds"
            )
        ),
        "nuevos": (
            cambios["nuevos"]
        ),
        "modificados": (
            cambios["modificados"]
        ),
        "eliminados": (
            cambios["eliminados"]
        ),
    }

    ruta_manifiesto = (
        ruta_version
        / "cambios.json"
    )

    ruta_manifiesto.write_text(
        json.dumps(
            manifiesto,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return ruta_version


def limpiar_historial():
    if not RUTA_HISTORIAL.exists():
        return

    versiones = sorted(
        carpeta
        for carpeta
        in RUTA_HISTORIAL.iterdir()
        if carpeta.is_dir()
    )

    exceso = (
        len(versiones)
        - MAX_VERSIONES_HISTORIAL
    )

    if exceso <= 0:
        return

    print()
    print(
        "Limpiando versiones antiguas "
        "del historial..."
    )

    for carpeta in versiones[
        :exceso
    ]:
        shutil.rmtree(
            carpeta
        )

        print(
            "Versión antigua eliminada:",
            carpeta.name,
        )


def cancelar_y_restaurar(
    cambios_originales,
):
    restaurar_todos_los_cambios(
        cambios_originales
    )

    print()
    print(
        "Operación cancelada."
    )

    print(
        "Todos los cambios fueron "
        "revertidos al último estado "
        "aceptado."
    )


def sincronizar():
    print(
        "Analizando conocimiento..."
    )

    actuales = (
        analizar_conocimiento_actual()
    )

    print(
        "Archivos actuales:",
        len(actuales),
    )

    estado = cargar_estado()

    if estado is None:
        print()
        print(
            "No existe un estado anterior "
            "compatible."
        )

        print(
            "Se registrará el conocimiento "
            "actual como punto inicial."
        )

        guardar_estado(
            actuales
        )

        crear_snapshot_actual()

        print()
        print(
            "Estado inicial creado."
        )

        print(
            "Snapshot inicial creado."
        )

        return

    asegurar_snapshot()

    anteriores = estado[
        "archivos"
    ]

    cambios_originales = (
        comparar_estados(
            anteriores,
            actuales,
        )
    )

    mostrar_cambios(
        cambios_originales
    )

    if not hay_cambios(
        cambios_originales
    ):
        return

    conflictos_ok = (
        resolver_conflictos(
            cambios_originales
        )
    )

    if not conflictos_ok:
        cancelar_y_restaurar(
            cambios_originales
        )

        return

    actuales = (
        analizar_conocimiento_actual()
    )

    cambios = comparar_estados(
        anteriores,
        actuales,
    )

    print()
    print(
        "=" * 65
    )

    print(
        "CAMBIOS FINALES A APLICAR"
    )

    print(
        "=" * 65
    )

    mostrar_cambios(
        cambios
    )

    if not confirmar_nuevos(
        cambios
    ):
        cancelar_y_restaurar(
            cambios
        )

        return

    if not revisar_modificaciones(
        cambios
    ):
        cancelar_y_restaurar(
            cambios
        )

        return

    if not confirmar_eliminaciones(
        cambios
    ):
        cancelar_y_restaurar(
            cambios
        )

        return

    print()
    print(
        "Creando respaldo de "
        "la versión anterior..."
    )

    ruta_backup = (
        crear_backup_version(
            cambios
        )
    )

    limpiar_historial()

    print(
        "Backup creado en:"
    )

    print(
        ruta_backup
    )

    print()
    print(
        "Regenerando base vectorial..."
    )

    reconstruir_base()

    recargar_rag()

    actuales_actualizados = (
        analizar_conocimiento_actual()
    )

    guardar_estado(
        actuales_actualizados
    )

    crear_snapshot_actual()

    print()
    print(
        "=" * 65
    )

    print(
        "SINCRONIZACIÓN COMPLETADA"
    )

    print(
        "=" * 65
    )

    print(
        "Información nueva:",
        len(
            cambios["nuevos"]
        ),
    )

    print(
        "Información modificada:",
        len(
            cambios["modificados"]
        ),
    )

    print(
        "Información retirada:",
        len(
            cambios["eliminados"]
        ),
    )

    print()
    print(
        "Las versiones anteriores "
        "fueron respaldadas."
    )

    print(
        "El RAG ya utiliza el "
        "conocimiento actualizado."
    )


if __name__ == "__main__":
    sincronizar()