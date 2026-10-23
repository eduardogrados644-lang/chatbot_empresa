
"""Pruebas aisladas de recuperacion de casos.

No utiliza IA ni ChromaDB.
No modifica archivos reales de atencion.
"""

import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

PROYECTO = Path(__file__).resolve().parent.parent


def preparar_copia(base):
    original = PROYECTO / "derivacion.py"

    if not original.is_file():
        raise FileNotFoundError(
            "No se encontro derivacion.py"
        )

    shutil.copy2(
        original,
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

    ruta_modulo = base / "derivacion.py"

    especificacion = (
        importlib.util.spec_from_file_location(
            "derivacion_aislada",
            ruta_modulo,
        )
    )

    if (
        especificacion is None
        or especificacion.loader is None
    ):
        raise RuntimeError(
            "No se pudo cargar la copia temporal."
        )

    modulo = importlib.util.module_from_spec(
        especificacion
    )

    sys.path.insert(0, str(base))

    try:
        especificacion.loader.exec_module(modulo)
    finally:
        sys.path.pop(0)

    if (
        Path(modulo.__file__).resolve()
        != ruta_modulo.resolve()
        or Path(modulo.RUTA_DATOS).resolve()
        != datos.resolve()
    ):
        raise RuntimeError(
            "La prueba no esta completamente aislada."
        )

    return modulo


def leer_json(ruta):
    return json.loads(
        ruta.read_text(encoding="utf-8")
    )


def verificar(condicion, descripcion):
    if not condicion:
        raise AssertionError(descripcion)

    print("OK:", descripcion)


def probar_interrupcion(etapa):
    with tempfile.TemporaryDirectory(
        prefix="recuperacion_atencion_"
    ) as temporal:

        base = Path(temporal)
        modulo = preparar_copia(base)

        registro = modulo.registrar_consulta(
            pregunta="Consulta ficticia",
            motivo="prueba_recuperacion",
            usuario_id="cliente_ficticio",
        )

        identificador = registro["id"]

        modulo.tomar_consulta(
            identificador,
            "empleado_ficticio",
        )

        escritura_original = (
            modulo._guardar_lista_atomica
        )

        error_esperado = "Interrupcion simulada"

        def escritura_interrumpida(ruta, datos):
            if (
                Path(ruta)
                == modulo.RUTA_RESUELTAS
            ):
                if etapa == "antes":
                    raise OSError(error_esperado)

                escritura_original(ruta, datos)
                raise OSError(error_esperado)

            escritura_original(ruta, datos)

        modulo._guardar_lista_atomica = (
            escritura_interrumpida
        )

        try:
            try:
                modulo.resolver_consulta(
                    identificador,
                    "empleado_ficticio",
                    "Cierre ficticio",
                )
            except OSError as error:
                verificar(
                    str(error) == error_esperado,
                    "Se detecto la interrupcion simulada.",
                )
            else:
                raise AssertionError(
                    "No se produjo la interrupcion."
                )
        finally:
            modulo._guardar_lista_atomica = (
                escritura_original
            )

        ruta_transaccion = (
            modulo._ruta_transaccion()
        )

        verificar(
            ruta_transaccion.exists(),
            "El registro de recuperacion permanece.",
        )

        # Esta lectura activa la recuperacion.
        pendientes = (
            modulo.listar_consultas_pendientes()
        )

        resueltas = leer_json(
            modulo.RUTA_RESUELTAS
        )

        verificar(
            len(pendientes) == 0,
            "El caso salio de pendientes.",
        )

        verificar(
            len(resueltas) == 1,
            "El caso aparece una sola vez en resueltas.",
        )

        caso = resueltas[0]

        verificar(
            caso["id"] == identificador
            and caso["estado"] == "resuelta",
            "Se conservo el identificador y el estado.",
        )

        verificar(
            caso["usuario_id"] == "cliente_ficticio"
            and caso["empleado_id"]
            == "empleado_ficticio",
            "Se conservaron cliente y empleado.",
        )

        verificar(
            caso["mensajes"][-1]["texto"]
            == "Cierre ficticio",
            "Se conservo el mensaje de cierre.",
        )

        verificar(
            not ruta_transaccion.exists(),
            "Se limpio el registro tras recuperar.",
        )


def probar_transaccion_danada():
    with tempfile.TemporaryDirectory(
        prefix="transaccion_danada_"
    ) as temporal:

        base = Path(temporal)
        modulo = preparar_copia(base)

        modulo.registrar_consulta(
            pregunta="Consulta ficticia",
            motivo="prueba",
            usuario_id="cliente_1",
        )

        antes_pendientes = (
            modulo.RUTA_PENDIENTES.read_bytes()
        )

        antes_resueltas = (
            modulo.RUTA_RESUELTAS.read_bytes()
        )

        ruta_transaccion = (
            modulo._ruta_transaccion()
        )

        ruta_transaccion.write_text(
            "{json_incompleto",
            encoding="utf-8",
        )

        try:
            modulo.listar_consultas_pendientes()
        except RuntimeError:
            print(
                "OK: Se rechazo la transaccion danada."
            )
        else:
            raise AssertionError(
                "Se acepto una transaccion danada."
            )

        verificar(
            modulo.RUTA_PENDIENTES.read_bytes()
            == antes_pendientes
            and modulo.RUTA_RESUELTAS.read_bytes()
            == antes_resueltas,
            "No se modificaron los casos existentes.",
        )

        verificar(
            ruta_transaccion.exists(),
            "Se conservo el registro danado.",
        )


def probar_pendientes_danados():
    with tempfile.TemporaryDirectory(
        prefix="pendientes_danados_"
    ) as temporal:

        base = Path(temporal)
        modulo = preparar_copia(base)

        contenido_danado = "{json_incompleto"

        modulo.RUTA_PENDIENTES.write_text(
            contenido_danado,
            encoding="utf-8",
        )

        try:
            modulo.listar_consultas_pendientes()
        except ValueError:
            print(
                "OK: Se detecto el JSON danado."
            )
        else:
            raise AssertionError(
                "Se acepto un JSON danado."
            )

        verificar(
            modulo.RUTA_PENDIENTES.read_text(
                encoding="utf-8"
            ) == contenido_danado,
            "El archivo danado no fue sobrescrito.",
        )


def principal():
    print("PRUEBA DE RECUPERACION AISLADA")
    print("Sin IA, sin ChromaDB y sin datos reales.")

    print("\n1. Fallo antes de guardar resueltas")
    probar_interrupcion("antes")

    print("\n2. Fallo despues de guardar resueltas")
    probar_interrupcion("despues")

    print("\n3. Registro de recuperacion danado")
    probar_transaccion_danada()

    print("\n4. Archivo de pendientes danado")
    probar_pendientes_danados()

    print("\nRESULTADO FINAL: PRUEBAS APROBADAS")


if __name__ == "__main__":
    principal()
