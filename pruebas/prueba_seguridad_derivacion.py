
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

# ==========================================
# CONFIGURAR RUTA DEL PROYECTO
# ==========================================

RUTA_PROYECTO = (
    Path(__file__).resolve().parent.parent
)

RUTA_DERIVACION = (
    RUTA_PROYECTO / "derivacion.py"
)

# Verificar que existe el archivo principal
if not RUTA_DERIVACION.is_file():
    raise FileNotFoundError(
        "No se encontró derivacion.py en: "
        + str(RUTA_PROYECTO)
    )

# Permitir importar modulos de la carpeta principal
if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(
        0,
        str(RUTA_PROYECTO)
    )

import derivacion as d

# ==========================================
# PRUEBAS DE SEGURIDAD
# ==========================================

def ejecutar_pruebas():

    print("=" * 45)
    print("PRUEBAS DE SEGURIDAD - DERIVACION")
    print("=" * 45)

    # Crear una carpeta temporal independiente
    with tempfile.TemporaryDirectory() as carpeta:

        datos = Path(carpeta)

        ruta_pendientes = (
            datos / "consultas_pendientes.json"
        )

        ruta_resueltas = (
            datos / "consultas_resueltas.json"
        )

        # Cambiar las rutas SOLO durante la prueba
        with ExitStack() as cambios:

            cambios.enter_context(
                patch.object(
                    d,
                    "RUTA_DATOS",
                    datos
                )
            )

            cambios.enter_context(
                patch.object(
                    d,
                    "RUTA_PENDIENTES",
                    ruta_pendientes
                )
            )

            cambios.enter_context(
                patch.object(
                    d,
                    "RUTA_RESUELTAS",
                    ruta_resueltas
                )
            )

            print("\nDatos de prueba aislados.")
            print("No se modificaran los casos reales.")

            # ==================================
            # PRUEBA 1: REGISTRAR CONSULTA
            # ==================================

            print("\nPRUEBA 1: Registrar consulta")

            caso = d.registrar_consulta(
                pregunta="Necesito informacion",
                motivo="Atencion humana",
                usuario_id="cliente_prueba"
            )

            assert caso["creada"] is True

            print("OK: Consulta registrada")

            # ==================================
            # PRUEBA 2: EVITAR DUPLICADOS
            # ==================================

            print("\nPRUEBA 2: Evitar duplicados")

            repetido = d.registrar_consulta(
                pregunta="Otra pregunta",
                motivo="Seguimiento",
                usuario_id="cliente_prueba"
            )

            assert repetido["creada"] is False
            assert repetido["id"] == caso["id"]

            print("OK: No se duplico la consulta")

            # ==================================
            # PRUEBA 3: ATENCION HUMANA
            # ==================================

            print("\nPRUEBA 3: Atencion humana")

            mensaje = d.agregar_mensaje_usuario(
                "cliente_prueba",
                "Necesito hablar con un asesor"
            )

            assert mensaje is not None

            tomada = d.tomar_consulta(
                caso["id"],
                "empleado_prueba"
            )

            assert tomada is not None
            assert tomada["estado"] == "en_atencion"

            respuesta = d.agregar_mensaje_empleado(
                caso["id"],
                "empleado_prueba",
                "Estoy revisando su solicitud"
            )

            assert respuesta is not None
            assert len(respuesta["mensajes"]) == 3

            print("OK: Atencion humana correcta")

            # ==================================
            # PRUEBA 4: CERRAR CONSULTA
            # ==================================

            print("\nPRUEBA 4: Cerrar consulta")

            resultado = d.resolver_consulta(
                caso["id"],
                "empleado_prueba",
                "Caso solucionado"
            )

            assert resultado is not None
            assert resultado["estado"] == "resuelta"

            pendiente = d.obtener_consulta_pendiente(
                caso["id"]
            )

            assert pendiente is None

            resueltas = d.cargar_lista(
                d.RUTA_RESUELTAS
            )

            assert any(
                consulta["id"] == caso["id"]
                for consulta in resueltas
            )

            print("OK: Consulta resuelta")

            # ==================================
            # PRUEBA 5: CLIENTES SIMULTANEOS
            # ==================================

            print("\nPRUEBA 5: Clientes simultaneos")

            def crear_cliente(numero):

                return d.registrar_consulta(
                    pregunta="Consulta de prueba",
                    motivo="Simulacion",
                    usuario_id=f"cliente_{numero}"
                )

            with ThreadPoolExecutor(
                max_workers=8
            ) as ejecutor:

                resultados = list(
                    ejecutor.map(
                        crear_cliente,
                        range(20)
                    )
                )

            ids = [
                resultado["id"]
                for resultado in resultados
            ]

            assert len(ids) == 20
            assert len(set(ids)) == 20

            pendientes = d.listar_consultas_pendientes()

            assert len(pendientes) == 20

            print("OK: 20 clientes registrados")
            print("OK: Identificadores unicos")

            # ==================================
            # PRUEBA 6: RECUPERACION
            # ==================================

            print("\nPRUEBA 6: Recuperacion de cierre")

            caso_extra = d.registrar_consulta(
                pregunta="Prueba de recuperacion",
                motivo="Simulacion",
                usuario_id="cliente_recuperacion"
            )

            d.tomar_consulta(
                caso_extra["id"],
                "empleado_prueba"
            )

            guardar_original = (
                d._guardar_lista_atomica
            )

            fallo = {
                "ocurrio": False
            }

            def simular_fallo(ruta, contenido):

                if (
                    Path(ruta) == d.RUTA_RESUELTAS
                    and not fallo["ocurrio"]
                ):

                    fallo["ocurrio"] = True

                    raise OSError(
                        "Fallo simulado de escritura"
                    )

                return guardar_original(
                    ruta,
                    contenido
                )

            with patch.object(
                d,
                "_guardar_lista_atomica",
                side_effect=simular_fallo
            ):

                try:

                    d.resolver_consulta(
                        caso_extra["id"],
                        "empleado_prueba"
                    )

                except OSError:
                    pass

                else:
                    raise AssertionError(
                        "No se produjo el fallo simulado."
                    )

            assert fallo["ocurrio"] is True

            # Recuperar el cierre interrumpido
            resueltas = d.cargar_lista(
                d.RUTA_RESUELTAS
            )

            assert any(
                consulta["id"] == caso_extra["id"]
                for consulta in resueltas
            )

            assert d.obtener_consulta_pendiente(
                caso_extra["id"]
            ) is None

            assert not d._ruta_transaccion().exists()

            print("OK: Cierre recuperado correctamente")

            # ==================================
            # PRUEBA 7: JSON DANADO
            # ==================================

            print("\nPRUEBA 7: JSON danado")

            contenido_danado = "{json_invalido"

            ruta_pendientes.write_text(
                contenido_danado,
                encoding="utf-8"
            )

            error_detectado = False

            try:

                d.listar_consultas_pendientes()

            except ValueError:
                error_detectado = True

            assert error_detectado is True

            contenido_actual = (
                ruta_pendientes.read_text(
                    encoding="utf-8"
                )
            )

            assert contenido_actual == contenido_danado

            print("OK: Archivo danado conservado")

            # ==================================
            # PRUEBA 8: TIPO INCORRECTO
            # ==================================

            print("\nPRUEBA 8: Tipo de datos incorrecto")

            ruta_pendientes.write_text(
                "{}",
                encoding="utf-8"
            )

            tipo_detectado = False

            try:

                d.listar_consultas_pendientes()

            except TypeError:
                tipo_detectado = True

            assert tipo_detectado is True

            assert ruta_pendientes.read_text(
                encoding="utf-8"
            ) == "{}"

            print("OK: Tipo incorrecto detectado")

    # ==========================================
    # RESULTADO FINAL
    # ==========================================

    print("\n" + "=" * 45)
    print("TODAS LAS PRUEBAS COMPLETADAS")
    print("=" * 45)


# ==========================================
# EJECUTAR PRUEBAS
# ==========================================

if __name__ == "__main__":
    ejecutar_pruebas()
