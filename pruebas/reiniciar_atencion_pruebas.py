r"""Reinicia SOLO datos de atencion y sesiones de prueba con respaldo.

Desde la raiz de chatbot_whatsapp, con el chatbot cerrado:
    .venv\Scripts\python.exe pruebas\reiniciar_atencion_pruebas.py
    .venv\Scripts\python.exe pruebas\reiniciar_atencion_pruebas.py --aplicar

NO modifica conocimiento, ChromaDB, modelos, configuracion ni pruebas.
"""

import argparse
import json
import os
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_DATOS = RUTA_PROYECTO / "datos"
RUTA_RESPALDOS = RUTA_PROYECTO / "pruebas" / "respaldos_atencion"

# Los valores son los tipos JSON esperados por los modulos del proyecto.
ESTADOS = {
    "consultas_pendientes.json": [],
    "consultas_resueltas.json": [],
    "sesiones.json": {},
    "sesiones_empleados.json": {},
    "cache.json": {},
}


def comprobar_proyecto():
    for nombre in ("chatbot.py", "derivacion.py", "sesiones.py", "cache.py"):
        if not (RUTA_PROYECTO / nombre).is_file():
            raise RuntimeError(
                f"No parece ser la raiz correcta de chatbot_whatsapp: falta {nombre}."
            )


def leer_archivos():
    originales = {}
    for nombre, vacio in ESTADOS.items():
        ruta = RUTA_DATOS / nombre
        if not ruta.exists():
            originales[nombre] = None
            continue
        contenido = ruta.read_bytes()
        try:
            datos = json.loads(contenido.decode("utf-8-sig"))
        except (ValueError, UnicodeError) as error:
            raise RuntimeError(
                f"{ruta} no es JSON valido. No se modificara ningun archivo."
            ) from error
        if type(datos) is not type(vacio):
            raise RuntimeError(
                f"{ruta} tiene un tipo incorrecto; se cancela para no perder datos."
            )
        originales[nombre] = contenido
        print(f"{nombre}: {len(datos)} registro(s)")
    return originales


def escribir_atomico(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        descriptor, temporal = tempfile.mkstemp(
            prefix=".reinicio_atencion_", suffix=".tmp", dir=str(ruta.parent)
        )
        with os.fdopen(descriptor, "wb") as archivo:
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and os.path.exists(temporal):
            os.unlink(temporal)


def crear_respaldo(originales):
    RUTA_RESPALDOS.mkdir(parents=True, exist_ok=True)
    marca = datetime.now(UTC).strftime("%Y%m%d_%H%M%S_%f")
    ruta = RUTA_RESPALDOS / f"respaldo_atencion_{marca}.zip"
    temporal = ruta.with_suffix(".zip.tmp")
    try:
        with zipfile.ZipFile(temporal, "w", compression=zipfile.ZIP_DEFLATED) as zipf:
            for nombre, contenido in originales.items():
                if contenido is not None:
                    zipf.writestr(f"datos/{nombre}", contenido)
            zipf.writestr(
                "LEEME.txt",
                "Respaldo anterior al reinicio de pruebas de atencion.\n"
                "Para restaurarlo, con el chatbot cerrado, extrae los archivos "
                "de datos/ dentro de la carpeta datos/ del proyecto.\n"
                "ADVERTENCIA: restaurar reemplaza el estado creado desde el reinicio.\n",
            )
        os.replace(temporal, ruta)
    finally:
        if temporal.exists():
            temporal.unlink()
    return ruta


def reiniciar(originales):
    cambiados = []
    try:
        for nombre, vacio in ESTADOS.items():
            ruta = RUTA_DATOS / nombre
            contenido = (json.dumps(vacio, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            escribir_atomico(ruta, contenido)
            cambiados.append(nombre)
    except OSError:
        # Recupera el estado original en los archivos que alcanzaron a cambiar.
        for nombre in reversed(cambiados):
            anterior = originales[nombre]
            ruta = RUTA_DATOS / nombre
            if anterior is None:
                ruta.unlink(missing_ok=True)
            else:
                escribir_atomico(ruta, anterior)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--aplicar", action="store_true", help="Realiza el reinicio tras confirmacion."
    )
    opciones = parser.parse_args()
    comprobar_proyecto()
    print("REINICIO SELECTIVO DE ATENCION HUMANA (NO RAG)")
    print("Ejecuta solo con main.py y otros procesos del chatbot cerrados.\n")
    originales = leer_archivos()
    print("\nSe vaciaran: casos pendientes y resueltos, sesiones y cache.")
    print("No se tocaran: conocimiento/, chroma_db/, modelos ni configuracion.")
    if not opciones.aplicar:
        print("\nVISTA PREVIA: no se modifico nada.")
        print("Para aplicar: .venv\\Scripts\\python.exe pruebas\\reiniciar_atencion_pruebas.py --aplicar")
        return

    confirmacion = input("Para crear respaldo y reiniciar, escribe REINICIAR: ").strip()
    if confirmacion != "REINICIAR":
        print("Cancelado. No se modifico ningun archivo.")
        return

    respaldo = crear_respaldo(originales)
    print(f"Respaldo guardado en: {respaldo}")
    reiniciar(originales)
    print("Reinicio completado. Casos y sesiones vacios; proximo caso desde ID 1.")


if __name__ == "__main__":
    main()
