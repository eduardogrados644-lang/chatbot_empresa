
"""Prueba multiproceso aislada de atencion humana.

No modifica datos reales, ChromaDB ni documentos empresariales.
"""

import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Manager
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent


def preparar_copia(base):
    shutil.copy2(
        PROYECTO / "derivacion.py",
        base / "derivacion.py",
    )

    (base / "config.py").write_text(
        "UTC_OFFSET_HORAS = -5\n",
        encoding="utf-8",
    )

    (base / "config_sistema.py").write_text(
        'DIGITOS_CASO = 4\nPREFIJO_CASO = "CASO"\n',
        encoding="utf-8",
    )

    datos = base / "datos"
    datos.mkdir()

    for nombre in (
        "consultas_pendientes.json",
        "consultas_resueltas.json",
    ):
        (datos / nombre).write_text(
            "[]",
            encoding="utf-8",
        )


def trabajador(base, accion, usuario, mensaje, barrera):
    sys.path.insert(0, str(base))

    import derivacion

    ruta_importada = Path(derivacion.__file__).resolve()
    ruta_esperada = (base / "derivacion.py").resolve()

    if ruta_importada != ruta_esperada:
        raise RuntimeError(
            "Se importo derivacion.py fuera de la copia."
        )

    if Path(derivacion.RUTA_DATOS).resolve() != (
        base / "datos"
    ).resolve():
        raise RuntimeError(
            "La carpeta de datos no es la temporal."
        )

    barrera.wait(timeout=30)

    if accion == "crear":
        return derivacion.registrar_consulta(
            pregunta=mensaje,
            motivo="prueba_aislada",
            usuario_id=usuario,
        )

    if accion == "mensaje":
        caso = derivacion.agregar_mensaje_usuario(
            usuario,
            mensaje,
        )
        return caso is not None

    raise ValueError("Accion desconocida.")


def ejecutar_fase(base, accion, usuarios, mensajes):
    cantidad = len(usuarios)

    with Manager() as administrador:
        barrera = administrador.Barrier(cantidad)

        inicio = time.perf_counter()

        with ProcessPoolExecutor(
            max_workers=cantidad
        ) as ejecutor:
            tareas = [
                ejecutor.submit(
                    trabajador,
                    base,
                    accion,
                    usuarios[i],
                    mensajes[i],
                    barrera,
                )
                for i in range(cantidad)
            ]

            resultados = [
                tarea.result(timeout=45)
                for tarea in tareas
            ]

        duracion = time.perf_counter() - inicio

    return resultados, round(duracion, 3)


def leer_casos(base):
    ruta = base / "datos" / "consultas_pendientes.json"

    contenido = json.loads(
        ruta.read_text(encoding="utf-8")
    )

    if not isinstance(contenido, list):
        raise TypeError(
            "El archivo no contiene una lista JSON."
        )

    return contenido


def comprobar(condicion, descripcion):
    if not condicion:
        raise AssertionError(descripcion)

    print("OK:", descripcion)


def probar(cantidad):
    with tempfile.TemporaryDirectory(
        prefix="procesos_atencion_"
    ) as temporal:

        base = Path(temporal)
        preparar_copia(base)

        # 1. Clientes diferentes crean casos a la vez.
        usuarios = [
            f"cliente_{i}"
            for i in range(cantidad)
        ]

        preguntas = [
            f"Solicitud ficticia {i}"
            for i in range(cantidad)
        ]

        respuestas, tiempo = ejecutar_fase(
            base, "crear", usuarios, preguntas
        )

        casos = leer_casos(base)

        comprobar(
            len(casos) == cantidad,
            "Todos los clientes tienen un caso.",
        )

        comprobar(
            len({c["id"] for c in casos}) == cantidad,
            "Todos los identificadores son unicos.",
        )

        comprobar(
            {c["usuario_id"] for c in casos} == set(usuarios),
            "No faltan clientes.",
        )

        comprobar(
            all(r["creada"] for r in respuestas),
            "Cada cliente creo su propio caso.",
        )

        print("Tiempo de creacion:", tiempo, "s")

        # 2. Mensajes simultaneos de dos clientes.
        mensajes = [
            f"Mensaje ficticio {i}"
            for i in range(cantidad)
        ]

        destinatarios = [
            f"cliente_{i % 2}"
            for i in range(cantidad)
        ]

        respuestas, tiempo = ejecutar_fase(
            base, "mensaje", destinatarios, mensajes
        )

        comprobar(
            all(respuestas),
            "Todos los mensajes fueron registrados.",
        )

        casos = leer_casos(base)

        for cliente in ("cliente_0", "cliente_1"):
            caso = next(
                c for c in casos
                if c["usuario_id"] == cliente
            )

            esperados = {
                mensajes[i]
                for i in range(cantidad)
                if destinatarios[i] == cliente
            }

            guardados = [
                m["texto"]
                for m in caso["mensajes"][1:]
            ]

            comprobar(
                len(guardados) == len(esperados)
                and set(guardados) == esperados,
                f"Mensajes separados de {cliente}.",
            )

        print("Tiempo de mensajes:", tiempo, "s")

        # 3. Solicitudes concurrentes del mismo cliente.
        repetidos = [
            "cliente_compartido"
            for _ in range(cantidad)
        ]

        preguntas = [
            f"Solicitud repetida {i}"
            for i in range(cantidad)
        ]

        respuestas, tiempo = ejecutar_fase(
            base, "crear", repetidos, preguntas
        )

        casos = leer_casos(base)

        compartidos = [
            c for c in casos
            if c["usuario_id"] == "cliente_compartido"
        ]

        comprobar(
            len(compartidos) == 1,
            "No se crearon casos duplicados.",
        )

        comprobar(
            sum(bool(r["creada"]) for r in respuestas) == 1,
            "Solo una solicitud creo el caso.",
        )

        comprobar(
            len({c["id"] for c in casos}) == len(casos),
            "Los IDs siguen siendo unicos.",
        )

        print("Tiempo de solicitudes repetidas:", tiempo, "s")
        print()
        print("RESULTADO FINAL: PRUEBAS APROBADAS")


if __name__ == "__main__":
    cantidad = (
        int(sys.argv[1])
        if len(sys.argv) > 1
        else 5
    )

    if cantidad not in (2, 5, 10):
        raise ValueError(
            "Solo se permiten 2, 5 o 10 procesos."
        )

    print("PRUEBA MULTIPROCESO AISLADA")
    print("Procesos:", cantidad)
    print("Sin IA y sin datos reales.")
    print()

    probar(cantidad)
