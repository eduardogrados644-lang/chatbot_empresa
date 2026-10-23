
"""Pruebas aisladas de concurrencia del sistema de atencion humana.

No carga la IA, no utiliza ChromaDB y no modifica datos reales.
Utiliza exclusivamente copias temporales de derivacion.py.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, BrokenBarrierError

PROYECTO = Path(__file__).resolve().parent.parent
ARCHIVO_ORIGINAL = PROYECTO / "derivacion.py"

ESCENARIOS = (
    ("secuencial", 5),
    ("normal", 2),
    ("normal", 5),
    ("normal", 10),
    ("forzado", 2),
    ("forzado", 5),
    ("forzado", 10),
)


def preparar_copia(raiz):
    raiz.mkdir(parents=True, exist_ok=True)

    shutil.copy2(
        ARCHIVO_ORIGINAL,
        raiz / "derivacion.py",
    )

    (raiz / "config.py").write_text(
        "UTC_OFFSET_HORAS = -5\n",
        encoding="utf-8",
    )

    (raiz / "config_sistema.py").write_text(
        'DIGITOS_CASO = 4\nPREFIJO_CASO = "CASO"\n',
        encoding="utf-8",
    )

    datos = raiz / "datos"
    datos.mkdir()

    for nombre in (
        "consultas_pendientes.json",
        "consultas_resueltas.json",
    ):
        (datos / nombre).write_text(
            "[]",
            encoding="utf-8",
        )


def ejecutar_aislado(modo, cantidad, raiz):
    sys.path.insert(0, str(raiz))

    import derivacion as modulo

    ruta_esperada = (raiz / "derivacion.py").resolve()
    ruta_importada = Path(modulo.__file__).resolve()

    if ruta_importada != ruta_esperada:
        raise RuntimeError(
            "Se intento importar el modulo original."
        )

    if (
        Path(modulo.RUTA_DATOS).resolve()
        != (raiz / "datos").resolve()
    ):
        raise RuntimeError(
            "Los datos no apuntan a la carpeta temporal."
        )

    if modo == "forzado":
        barrera_ids = Barrier(cantidad)
        siguiente_original = modulo.obtener_siguiente_id

        def siguiente_simultaneo():
            identificador = siguiente_original()
            barrera_ids.wait(timeout=15)
            return identificador

        modulo.obtener_siguiente_id = siguiente_simultaneo

    def crear_caso(indice):
        usuario = f"cliente_ficticio_{indice:03d}"

        resultado = modulo.registrar_consulta(
            pregunta=f"Consulta ficticia {indice}",
            motivo="prueba_concurrencia",
            usuario_id=usuario,
        )

        return {
            "usuario": usuario,
            "id": resultado["id"],
            "creada": resultado["creada"],
        }

    inicio = time.perf_counter()

    if modo == "secuencial":
        respuestas = [
            crear_caso(indice)
            for indice in range(cantidad)
        ]
    else:
        barrera_inicio = Barrier(cantidad)

        def trabajador(indice):
            usuario = f"cliente_ficticio_{indice:03d}"

            try:
                barrera_inicio.wait(timeout=15)
                return crear_caso(indice)

            except (
                BrokenBarrierError,
                OSError,
                ValueError,
                TypeError,
            ) as error:
                return {
                    "usuario": usuario,
                    "error": (
                        f"{type(error).__name__}: {error}"
                    ),
                }

        with ThreadPoolExecutor(
            max_workers=cantidad
        ) as ejecutor:
            respuestas = list(
                ejecutor.map(
                    trabajador,
                    range(cantidad),
                )
            )

    duracion = time.perf_counter() - inicio

    ruta_pendientes = (
        raiz / "datos" / "consultas_pendientes.json"
    )

    try:
        guardados = json.loads(
            ruta_pendientes.read_text(
                encoding="utf-8"
            )
        )
        json_valido = isinstance(guardados, list)

    except (OSError, ValueError):
        guardados = []
        json_valido = False

    ids_guardados = [
        caso.get("id")
        for caso in guardados
        if isinstance(caso, dict)
    ]

    usuarios_guardados = {
        caso.get("usuario_id")
        for caso in guardados
        if isinstance(caso, dict)
    }

    usuarios_esperados = {
        f"cliente_ficticio_{indice:03d}"
        for indice in range(cantidad)
    }

    ids_respuestas = [
        respuesta["id"]
        for respuesta in respuestas
        if "id" in respuesta
    ]

    errores = [
        respuesta
        for respuesta in respuestas
        if "error" in respuesta
    ]

    correcto = (
        json_valido
        and len(guardados) == cantidad
        and len(set(ids_guardados)) == cantidad
        and len(ids_respuestas) == cantidad
        and len(set(ids_respuestas)) == cantidad
        and usuarios_guardados == usuarios_esperados
        and not errores
        and all(
            respuesta.get("creada") is True
            for respuesta in respuestas
        )
    )

    resultado = {
        "modo": modo,
        "clientes": cantidad,
        "guardados": len(guardados),
        "ids_unicos": len(set(ids_guardados)),
        "faltantes": len(
            usuarios_esperados - usuarios_guardados
        ),
        "errores": len(errores),
        "json_valido": json_valido,
        "duracion": round(duracion, 3),
        "correcto": correcto,
    }

    print(
        "RESULTADO_PRUEBA="
        + json.dumps(resultado)
    )


def ejecutar_escenario(modo, cantidad):
    with tempfile.TemporaryDirectory(
        prefix="atencion_concurrente_"
    ) as temporal:

        raiz = Path(temporal)
        preparar_copia(raiz)

        entorno = os.environ.copy()
        entorno.pop("PYTHONPATH", None)
        entorno.pop("PYTHONHOME", None)
        entorno["PYTHONDONTWRITEBYTECODE"] = "1"

        proceso = subprocess.run(
            [
                sys.executable,
                "-B",
                str(Path(__file__).resolve()),
                "--aislado",
                modo,
                str(cantidad),
                str(raiz),
            ],
            cwd=raiz,
            env=entorno,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )

        if proceso.returncode != 0:
            return {
                "modo": modo,
                "clientes": cantidad,
                "correcto": False,
                "error": proceso.stderr[-600:],
            }

        for linea in proceso.stdout.splitlines():
            if linea.startswith("RESULTADO_PRUEBA="):
                return json.loads(
                    linea.split("=", 1)[1]
                )

        return {
            "modo": modo,
            "clientes": cantidad,
            "correcto": False,
            "error": "No se recibio un resultado valido.",
        }


def principal():
    if not ARCHIVO_ORIGINAL.is_file():
        print("ERROR: No se encontro derivacion.py")
        return

    print("PRUEBA AISLADA DE CONCURRENCIA")
    print("Sin IA y sin modificar los datos empresariales.")
    print()

    for modo, cantidad in ESCENARIOS:
        try:
            resultado = ejecutar_escenario(
                modo,
                cantidad,
            )

        except subprocess.TimeoutExpired:
            resultado = {
                "modo": modo,
                "clientes": cantidad,
                "correcto": False,
                "error": "Tiempo de espera agotado.",
            }

        estado = (
            "OK"
            if resultado["correcto"]
            else "RIESGO / FALLO"
        )

        print(
            f"{modo:12} | "
            f"{cantidad:2} clientes | "
            f"{estado}"
        )

        if "error" in resultado:
            print("  Error:", resultado["error"])

        else:
            print(
                "  Casos guardados:",
                resultado["guardados"],
            )
            print(
                "  IDs unicos:",
                resultado["ids_unicos"],
            )
            print(
                "  Clientes faltantes:",
                resultado["faltantes"],
            )
            print(
                "  Errores:",
                resultado["errores"],
            )
            print(
                "  Tiempo:",
                resultado["duracion"],
                "s",
            )

        print()

    print("Pruebas terminadas.")
    print("Los escenarios forzados simulan")
    print("la coincidencia exacta al asignar IDs.")
    print("Sus fallos revelan riesgos potenciales,")
    print("no una tasa real de errores en produccion.")


if __name__ == "__main__":
    if (
        len(sys.argv) == 5
        and sys.argv[1] == "--aislado"
    ):
        ejecutar_aislado(
            sys.argv[2],
            int(sys.argv[3]),
            Path(sys.argv[4]).resolve(),
        )
    else:
        principal()
