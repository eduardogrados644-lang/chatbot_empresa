import base64
import hashlib
import json
import os
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from cache import limpiar_cache
from detector_conflictos import detectar_conflictos
from generar_embeddings import preparar_base
from servicios.procesador_modular import EXTRACTORES, procesar_documento_seguro
from servicios.rag_real import obtener_coleccion, recargar_rag
from servicios.versionado_rag import (
    RUTA_MANIFIESTO,
    bloqueo_sincronizacion,
    leer_coleccion_activa,
    publicar_coleccion_activa,
    restaurar_coleccion_anterior,
)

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
RUTA_TRANSACCION = RUTA_DATOS / ".sincronizacion_pendiente.json"
RUTA_SNAPSHOT_RESERVA = RUTA_DATOS / "conocimiento_aceptado.resguardo"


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
        for archivo in RUTA_CONOCIMIENTO.rglob("*")
        if archivo.is_file()
        and archivo.suffix.lower() in EXTRACTORES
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


def _guardar_json_atomico(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        descriptor, temporal = tempfile.mkstemp(
            prefix=".sincronizacion_", suffix=".tmp", dir=str(ruta.parent)
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and os.path.exists(temporal):
            os.unlink(temporal)


def _guardar_bytes_atomico(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        descriptor, temporal = tempfile.mkstemp(
            prefix=".estado_anterior_", suffix=".tmp", dir=str(ruta.parent)
        )
        with os.fdopen(descriptor, "wb") as archivo:
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and os.path.exists(temporal):
            os.unlink(temporal)


def preparar_snapshot_actual():
    RUTA_DATOS.mkdir(parents=True, exist_ok=True)
    ruta = Path(tempfile.mkdtemp(prefix=".snapshot_nuevo_", dir=RUTA_DATOS))
    preparado = False
    try:
        for archivo in buscar_archivos():
            copiar_archivo(archivo, ruta / archivo.relative_to(RUTA_CONOCIMIENTO))
        preparado = True
    finally:
        if not preparado:
            shutil.rmtree(ruta)
    return ruta


def publicar_snapshot_preparado(ruta_preparada):
    if RUTA_SNAPSHOT_RESERVA.exists():
        raise RuntimeError("Hay un respaldo de snapshot pendiente de recuperar.")
    if RUTA_SNAPSHOT.exists():
        os.replace(RUTA_SNAPSHOT, RUTA_SNAPSHOT_RESERVA)
    os.replace(ruta_preparada, RUTA_SNAPSHOT)


def _obtener_estado_anterior(datos):
    """Recupera los bytes exactos del estado, incluso con CRLF en Windows."""
    if "estado_anterior_base64" in datos:
        contenido = datos["estado_anterior_base64"]
        if contenido is None:
            return None
        if not isinstance(contenido, str):
            raise TypeError("El estado anterior codificado debe ser texto.")
        try:
            return base64.b64decode(contenido, validate=True)
        except ValueError as error:
            raise ValueError("El respaldo del estado anterior está dañado.") from error

    # Compatibilidad con diarios creados por la versión anterior.
    contenido = datos.get("estado_anterior")
    if contenido is None:
        return None
    if not isinstance(contenido, str):
        raise TypeError("El estado anterior debe ser texto.")
    return contenido.encode("utf-8")


def _restaurar_transaccion(datos):
    """Recupera el estado previo, incluso tras un corte durante el commit."""
    estado_anterior = _obtener_estado_anterior(datos)
    restaurar_coleccion_anterior(
        datos["coleccion_anterior"], datos["habia_manifiesto"]
    )
    recargar_rag()

    if datos["habia_snapshot"]:
        if RUTA_SNAPSHOT_RESERVA.exists():
            if RUTA_SNAPSHOT.exists():
                shutil.rmtree(RUTA_SNAPSHOT)
            os.replace(RUTA_SNAPSHOT_RESERVA, RUTA_SNAPSHOT)
        elif not RUTA_SNAPSHOT.exists():
            raise RuntimeError("Faltan ambos snapshots; requiere reparación manual.")
    elif RUTA_SNAPSHOT.exists():
        shutil.rmtree(RUTA_SNAPSHOT)

    if estado_anterior is None:
        RUTA_ESTADO.unlink(missing_ok=True)
    else:
        _guardar_bytes_atomico(RUTA_ESTADO, estado_anterior)
    RUTA_TRANSACCION.unlink()


def _recuperar_si_hay_transaccion():
    if not RUTA_TRANSACCION.exists():
        if RUTA_SNAPSHOT_RESERVA.exists():
            raise RuntimeError(
                "Quedó un snapshot de resguardo sin transacción. "
                "No se eliminará automáticamente."
            )
        return

    try:
        with RUTA_TRANSACCION.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeError("El registro de sincronización está dañado.") from error

    if not isinstance(datos, dict) or datos.get("version") != 1:
        raise RuntimeError("Registro de sincronización no reconocido.")
    if datos.get("completada") is True:
        if RUTA_SNAPSHOT_RESERVA.exists():
            ruta = RUTA_HISTORIAL / obtener_id_version()
            ruta.mkdir(parents=True, exist_ok=True)
            os.replace(
                RUTA_SNAPSHOT_RESERVA, ruta / "snapshot_completo_anterior"
            )
        RUTA_TRANSACCION.unlink()
        return

    _restaurar_transaccion(datos)
    print("Se recuperó una sincronización interrumpida.")


def verificar_snapshot(ruta_snapshot, archivos_esperados):
    """Comprueba que la copia contiene exactamente los archivos aprobados."""
    encontrados = {}
    for archivo in ruta_snapshot.rglob("*"):
        if archivo.is_file() and archivo.suffix.lower() in EXTRACTORES:
            relativa = archivo.relative_to(ruta_snapshot).as_posix()
            encontrados[relativa] = calcular_hash(archivo)

    esperados = {
        ruta: registro["hash"]
        for ruta, registro in archivos_esperados.items()
    }
    if encontrados != esperados:
        raise RuntimeError(
            "El snapshot no coincide con el estado de conocimiento esperado. "
            "No se actualizará el RAG."
        )


def _publicar_cambios_seguro(actuales, nombre_nuevo, ruta_respaldo=None):
    """Publica snapshot, estado y colección con diario de recuperación."""
    if RUTA_TRANSACCION.exists() or RUTA_SNAPSHOT_RESERVA.exists():
        raise RuntimeError("Hay una sincronización anterior sin resolver.")

    anterior = leer_coleccion_activa()
    preparado = preparar_snapshot_actual()
    verificado = False
    try:
        verificar_snapshot(preparado, actuales)
        verificado = True
    finally:
        if not verificado:
            shutil.rmtree(preparado)
    publicado = False
    transaccion_iniciada = False
    try:
        # La invalidación fallida no puede dejar activa información nueva.
        limpiar_cache()
        diario = {
            "version": 1,
            "completada": False,
            "coleccion_anterior": anterior,
            "habia_manifiesto": RUTA_MANIFIESTO.exists(),
            "habia_snapshot": RUTA_SNAPSHOT.exists(),
            "estado_anterior_base64": (
                base64.b64encode(RUTA_ESTADO.read_bytes()).decode("ascii")
                if RUTA_ESTADO.exists() else None
            ),
        }
        _guardar_json_atomico(RUTA_TRANSACCION, diario)
        transaccion_iniciada = True
        publicar_snapshot_preparado(preparado)
        guardar_estado(actuales)
        publicar_coleccion_activa(nombre_nuevo)
        recargar_rag()
        coleccion_activa = obtener_coleccion()
        if (
            coleccion_activa is None
            or coleccion_activa.name != nombre_nuevo
            or coleccion_activa.count() < 1
        ):
            raise RuntimeError("La colección nueva no pudo verificarse desde el RAG.")
        diario["completada"] = True
        _guardar_json_atomico(RUTA_TRANSACCION, diario)
        publicado = True

        if RUTA_SNAPSHOT_RESERVA.exists():
            if ruta_respaldo is None:
                ruta_respaldo = RUTA_HISTORIAL / obtener_id_version()
                ruta_respaldo.mkdir(parents=True, exist_ok=True)
            os.replace(
                RUTA_SNAPSHOT_RESERVA,
                ruta_respaldo / "snapshot_completo_anterior",
            )
        RUTA_TRANSACCION.unlink()
    finally:
        try:
            if transaccion_iniciada and not publicado:
                _recuperar_si_hay_transaccion()
        finally:
            if preparado.exists():
                shutil.rmtree(preparado)


def guardar_estado(archivos):
    _guardar_json_atomico(RUTA_ESTADO, crear_estado(archivos))


def cargar_estado():
    if not RUTA_ESTADO.exists():
        return None
    try:
        with RUTA_ESTADO.open("r", encoding="utf-8") as archivo:
            estado = json.load(archivo)
    except (json.JSONDecodeError, UnicodeError) as error:
        raise ValueError(
            "estado_conocimiento.json está dañado; se conservó sin cambios."
        ) from error

    if not isinstance(estado, dict) or not isinstance(
        estado.get("archivos"), dict
    ):
        raise TypeError("El estado de conocimiento tiene una estructura inválida.")

    for ruta, registro in estado["archivos"].items():
        partes = Path(ruta).parts if isinstance(ruta, str) else ()
        if (
            not partes
            or ruta.startswith(("/", "\\"))
            or "\\" in ruta
            or ":" in ruta
            or ".." in partes
            or not isinstance(registro, dict)
            or not isinstance(registro.get("hash"), str)
        ):
            raise ValueError("Estado de conocimiento con rutas o hashes inválidos.")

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
    """Actualización manual protegida; preferir sincronizar()."""
    preparado = preparar_snapshot_actual()
    reemplazado = False
    completado = False
    try:
        publicar_snapshot_preparado(preparado)
        reemplazado = True
        if RUTA_SNAPSHOT_RESERVA.exists():
            historial = RUTA_HISTORIAL / obtener_id_version()
            historial.mkdir(parents=True, exist_ok=True)
            os.replace(
                RUTA_SNAPSHOT_RESERVA,
                historial / "snapshot_completo_anterior",
            )
        completado = True
    finally:
        try:
            if not completado and RUTA_SNAPSHOT_RESERVA.exists():
                if reemplazado and RUTA_SNAPSHOT.exists():
                    shutil.rmtree(RUTA_SNAPSHOT)
                os.replace(RUTA_SNAPSHOT_RESERVA, RUTA_SNAPSHOT)
        finally:
            if preparado.exists():
                shutil.rmtree(preparado)


def asegurar_snapshot():
    if RUTA_SNAPSHOT.exists():
        return
    if RUTA_ESTADO.exists():
        raise RuntimeError(
            "Falta el snapshot aceptado. No se puede reconstruir a partir "
            "de documentos sin aprobar."
        )

    print()
    print(
        "Creando copia aceptada "
        "del conocimiento actual..."
    )

    crear_snapshot_actual()

    print(
        "Snapshot inicial creado."
    )


def _leer_contenido_para_revision(ruta):
    if not ruta.is_file():
        return ""

    resultado = procesar_documento_seguro(ruta)
    if resultado.get("exito") is not True:
        raise ValueError(
            f"No se pudo revisar {ruta.name}: "
            f"{resultado.get('error', 'Error desconocido')}"
        )
    return resultado["contenido"]


def leer_snapshot(ruta_relativa):
    ruta = RUTA_SNAPSHOT / ruta_relativa
    return _leer_contenido_para_revision(ruta)


def leer_actual(ruta_relativa):
    ruta = RUTA_CONOCIMIENTO / ruta_relativa
    return _leer_contenido_para_revision(ruta)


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
    """Sincroniza sin destruir la colección RAG activa.

    No elimina documentos del directorio conocimiento si falla la indexación.
    """
    with bloqueo_sincronizacion():
        _recuperar_si_hay_transaccion()
        print("Analizando conocimiento...")
        actuales = analizar_conocimiento_actual()
        print("Archivos actuales:", len(actuales))
        estado = cargar_estado()

        if estado is None:
            if RUTA_SNAPSHOT.exists():
                raise RuntimeError(
                    "Existe un snapshot, pero falta el estado. "
                    "Se requiere revisar el respaldo antes de inicializar."
                )
            print("Primera sincronización: generando índice inicial seguro.")
            nombre = preparar_base()
            _publicar_cambios_seguro(actuales, nombre)
            print("Conocimiento inicial indexado y activado.")
            return

        asegurar_snapshot()
        anteriores = estado["archivos"]
        verificar_snapshot(RUTA_SNAPSHOT, anteriores)
        cambios_originales = comparar_estados(anteriores, actuales)
        mostrar_cambios(cambios_originales)
        if not hay_cambios(cambios_originales):
            return

        if not resolver_conflictos(cambios_originales):
            cancelar_y_restaurar(cambios_originales)
            return

        actuales = analizar_conocimiento_actual()
        cambios = comparar_estados(anteriores, actuales)
        print("CAMBIOS FINALES A APLICAR")
        mostrar_cambios(cambios)
        if not confirmar_nuevos(cambios):
            cancelar_y_restaurar(cambios)
            return
        if not revisar_modificaciones(cambios):
            cancelar_y_restaurar(cambios)
            return
        if not confirmar_eliminaciones(cambios):
            cancelar_y_restaurar(cambios)
            return

        # Primero validar el índice provisional. La colección anterior permanece.
        nombre = preparar_base()
        ruta_backup = crear_backup_version(cambios)
        actuales_actualizados = analizar_conocimiento_actual()
        if actuales_actualizados != actuales:
            raise RuntimeError(
                "Los documentos cambiaron durante la preparación. "
                "No se activó el índice nuevo."
            )

        _publicar_cambios_seguro(
            actuales_actualizados, nombre, ruta_respaldo=ruta_backup
        )
        try:
            limpiar_historial()
        except OSError as error:
            # La sincronización sí concluyó; fallar aquí induciría un reintento.
            print("Aviso: no se pudo limpiar el historial:", error)

        print("SINCRONIZACIÓN COMPLETADA")
        print("Colección nueva activa:", nombre)
        print("Respaldo anterior en:", ruta_backup)
        print("Nuevos:", len(cambios["nuevos"]))
        print("Modificados:", len(cambios["modificados"]))
        print("Retirados:", len(cambios["eliminados"]))


if __name__ == "__main__":
    sincronizar()