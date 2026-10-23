
"""Prueba aislada de conversaciones humanas completas y concurrentes."""

import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Manager
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent
CLIENTES = 5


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


def trabajador(base, indice, barrera):
    sys.path.insert(0, str(base))

    import derivacion

    modulo = Path(derivacion.__file__).resolve()
    esperado = (base / "derivacion.py").resolve()

    if modulo != esperado:
        raise RuntimeError(
            "Se importo el modulo fuera de la carpeta temporal."
        )

    if Path(derivacion.RUTA_DATOS).resolve() != (
        base / "datos"
    ).resolve():
        raise RuntimeError(
            "Se detecto una ruta de datos incorrecta."
        )

    usuario = f"cliente_{indice:02d}"
    empleado = f"empleado_{indice:02d}"

    # Todos los procesos empiezan juntos.
    barrera.wait(timeout=30)

    creado = derivacion.registrar_consulta(
        pregunta=f"Inicio {usuario}",
        motivo="prueba_integracion",
        usuario_id=usuario,
    )

    identificador = creado["id"]

    repetido = derivacion.registrar_consulta(
        pregunta=f"Intento duplicado {usuario}",
        motivo="prueba_integracion",
        usuario_id=usuario,
    )

    seguimiento = derivacion.agregar_mensaje_usuario(
        usuario,
        f"Seguimiento {usuario}",
    )

    barrera.wait(timeout=30)

    asignado = derivacion.tomar_consulta(
        identificador,
        empleado,
    )

    detalle = derivacion.agregar_mensaje_usuario(
        usuario,
        f"Detalle {usuario}",
    )

    mensaje_intruso = derivacion.agregar_mensaje_empleado(
        identificador,
        "empleado_intruso",
        f"Mensaje intruso {usuario}",
    )

    cierre_intruso = derivacion.resolver_consulta(
        identificador,
        "empleado_intruso",
        f"Cierre intruso {usuario}",
    )

    respuesta = derivacion.agregar_mensaje_empleado(
        identificador,
        empleado,
        f"Respuesta {usuario}",
    )

    barrera.wait(timeout=30)

    cerrado = derivacion.resolver_consulta(
        identificador,
        empleado,
        f"Cierre {usuario}",
    )

    mensaje_tardio = derivacion.agregar_mensaje_usuario(
        usuario,
        f"Mensaje posterior {usuario}",
    )

    # Esperar a que todos terminen su primer caso.
    barrera.wait(timeout=30)

    nuevo = derivacion.registrar_consulta(
        pregunta=f"Nuevo caso {usuario}",
        motivo="segunda_consulta",
        usuario_id=usuario,
    )

    return {
        "usuario": usuario,
        "empleado": empleado,
        "creado": creado,
        "repetido": repetido,
        "seguimiento_ok": seguimiento is not None,
        "asignado_ok": (
            asignado is not None
            and asignado.get("empleado_id") == empleado
            and asignado.get("estado") == "en_atencion"
        ),
        "detalle_ok": detalle is not None,
        "intruso_rechazado": (
            mensaje_intruso is None
            and cierre_intruso is None
        ),
        "respuesta_ok": respuesta is not None,
        "cerrado_ok": cerrado is not None,
        "mensaje_tardio_rechazado": mensaje_tardio is None,
        "nuevo": nuevo,
    }


def leer_json(ruta):
    datos = json.loads(
        ruta.read_text(encoding="utf-8")
    )

    if not isinstance(datos, list):
        raise TypeError(
            "El archivo no contiene una lista JSON."
        )

    return datos


def comprobar(condicion, descripcion):
    if not condicion:
        raise AssertionError(descripcion)

    print("OK:", descripcion)


def verificar_resultados(base, resultados):
    pendientes = leer_json(
        base / "datos" / "consultas_pendientes.json"
    )

    resueltas = leer_json(
        base / "datos" / "consultas_resueltas.json"
    )

    comprobar(
        len(resueltas) == CLIENTES,
        "Todos los casos iniciales fueron resueltos.",
    )

    comprobar(
        len(pendientes) == CLIENTES,
        "Cada cliente pudo abrir un nuevo caso.",
    )

    todas = pendientes + resueltas

    comprobar(
        len({caso["id"] for caso in todas})
        == len(todas),
        "No existen identificadores duplicados.",
    )

    mapa_pendientes = {
        caso["usuario_id"]: caso
        for caso in pendientes
    }

    mapa_resueltas = {
        caso["usuario_id"]: caso
        for caso in resueltas
    }

    esperados = {
        f"cliente_{i:02d}"
        for i in range(CLIENTES)
    }

    comprobar(
        set(mapa_pendientes) == esperados
        and set(mapa_resueltas) == esperados,
        "Todos los clientes estan identificados.",
    )

    for resultado in resultados:
        usuario = resultado["usuario"]
        empleado = resultado["empleado"]

        creado = resultado["creado"]
        repetido = resultado["repetido"]
        nuevo = resultado["nuevo"]

        comprobar(
            creado["creada"] is True
            and repetido["creada"] is False
            and repetido["id"] == creado["id"],
            f"Sin duplicados para {usuario}.",
        )

        comprobar(
            resultado["seguimiento_ok"]
            and resultado["detalle_ok"]
            and resultado["asignado_ok"]
            and resultado["respuesta_ok"]
            and resultado["cerrado_ok"],
            f"Flujo completo correcto para {usuario}.",
        )

        comprobar(
            resultado["intruso_rechazado"],
            f"Empleado no autorizado rechazado: {usuario}.",
        )

        comprobar(
            resultado["mensaje_tardio_rechazado"],
            f"El caso cerrado no acepta nuevos mensajes: {usuario}.",
        )

        cerrado = mapa_resueltas[usuario]
        abierto = mapa_pendientes[usuario]

        mensajes_esperados = [
            ("usuario", f"Inicio {usuario}"),
            ("usuario", f"Seguimiento {usuario}"),
            ("usuario", f"Detalle {usuario}"),
            ("empleado", f"Respuesta {usuario}"),
            ("empleado", f"Cierre {usuario}"),
        ]

        mensajes_reales = [
            (m.get("origen"), m.get("texto"))
            for m in cerrado["mensajes"]
        ]

        comprobar(
            cerrado["id"] == creado["id"]
            and cerrado["estado"] == "resuelta"
            and cerrado["empleado_id"] == empleado
            and mensajes_reales == mensajes_esperados,
            f"Historial sin mezclas para {usuario}.",
        )

        comprobar(
            nuevo["creada"] is True
            and abierto["id"] == nuevo["id"]
            and abierto["id"] != cerrado["id"]
            and abierto["estado"] == "pendiente"
            and len(abierto["mensajes"]) == 1
            and abierto["mensajes"][0]["texto"]
            == f"Nuevo caso {usuario}",
            f"Nuevo caso independiente para {usuario}.",
        )


def principal():
    print("PRUEBA DE FLUJO HUMANO CONCURRENTE")
    print("5 procesos, datos ficticios, sin IA.")
    print()

    with tempfile.TemporaryDirectory(
        prefix="flujo_humano_"
    ) as temporal:

        base = Path(temporal)
        preparar_copia(base)

        inicio = time.perf_counter()

        with Manager() as administrador:
            barrera = administrador.Barrier(CLIENTES)

            with ProcessPoolExecutor(
                max_workers=CLIENTES
            ) as ejecutor:

                tareas = [
                    ejecutor.submit(
                        trabajador,
                        base,
                        indice,
                        barrera,
                    )
                    for indice in range(CLIENTES)
                ]

                resultados = [
                    tarea.result(timeout=90)
                    for tarea in tareas
                ]

        verificar_resultados(base, resultados)

        duracion = time.perf_counter() - inicio

        print()
        print(
            "Tiempo total:",
            round(duracion, 3),
            "segundos",
        )
        print(
            "RESULTADO FINAL: PRUEBAS APROBADAS"
        )


if __name__ == "__main__":
    principal()
