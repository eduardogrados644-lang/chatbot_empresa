
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

# ==========================================
# CONFIGURACION DEL PROYECTO
# ==========================================

RUTA_PROYECTO = (
    Path(__file__).resolve().parent.parent
)

if str(RUTA_PROYECTO) not in sys.path:
    sys.path.insert(
        0,
        str(RUTA_PROYECTO)
    )

import sesiones_empleados as s

# ==========================================
# PRUEBAS DE SEGURIDAD
# ==========================================

def ejecutar_pruebas():

    print("=" * 45)
    print("PRUEBAS - SESIONES DE EMPLEADOS")
    print("=" * 45)

    with tempfile.TemporaryDirectory() as carpeta:

        ruta_prueba = (
            Path(carpeta)
            / "sesiones_empleados.json"
        )

        # Redirigir almacenamiento a una
        # carpeta temporal independiente
        with patch.object(
            s,
            "RUTA_SESIONES",
            ruta_prueba,
        ):

            # ==================================
            # PRUEBA 1: CREAR SESION
            # ==================================

            print("\nPRUEBA 1: Crear sesión")

            s.establecer_caso_activo(
                "empleado_1",
                10,
            )

            assert s.obtener_caso_activo(
                "empleado_1"
            ) == 10

            print("OK: Caso activo registrado")

            # ==================================
            # PRUEBA 2: SELECCION
            # ==================================

            print("\nPRUEBA 2: Selección de casos")

            s.activar_seleccion(
                "empleado_1"
            )

            assert s.esperando_seleccion(
                "empleado_1"
            ) is True

            s.desactivar_seleccion(
                "empleado_1"
            )

            assert s.esperando_seleccion(
                "empleado_1"
            ) is False

            print("OK: Selección correcta")

            # ==================================
            # PRUEBA 3: CONFIRMAR CIERRE
            # ==================================

            print("\nPRUEBA 3: Confirmación de cierre")

            s.solicitar_cierre(
                "empleado_1",
                10,
            )

            assert s.obtener_cierre_pendiente(
                "empleado_1"
            ) == 10

            s.cancelar_cierre(
                "empleado_1"
            )

            assert s.obtener_cierre_pendiente(
                "empleado_1"
            ) is None

            print("OK: Cierre controlado")

            # ==================================
            # PRUEBA 4: AISLAMIENTO
            # ==================================

            print("\nPRUEBA 4: Sesiones separadas")

            s.establecer_caso_activo(
                "empleado_2",
                20,
            )

            assert s.obtener_caso_activo(
                "empleado_1"
            ) == 10

            assert s.obtener_caso_activo(
                "empleado_2"
            ) == 20

            print("OK: Empleados independientes")

            # ==================================
            # PRUEBA 5: CONCURRENCIA
            # ==================================

            print("\nPRUEBA 5: Acceso simultáneo")

            def crear_empleado(numero):
                s.establecer_caso_activo(
                    f"empleado_{numero + 10}",
                    numero + 100,
                )

            with ThreadPoolExecutor(
                max_workers=8
            ) as ejecutor:
                list(
                    ejecutor.map(
                        crear_empleado,
                        range(30),
                    )
                )

            sesiones = s.cargar_sesiones()

            assert len(sesiones) == 32

            for numero in range(30):
                identificador = (
                    f"empleado_{numero + 10}"
                )

                assert s.obtener_caso_activo(
                    identificador
                ) == numero + 100

            print("OK: 30 empleados registrados")
            print("OK: Sin actualizaciones perdidas")

            # ==================================
            # PRUEBA 6: ID NUMERICO
            # ==================================

            print("\nPRUEBA 6: ID numérico")

            s.establecer_caso_activo(
                500,
                999,
            )

            assert s.obtener_caso_activo(
                500
            ) == 999

            assert s.obtener_caso_activo(
                "500"
            ) == 999

            print("OK: Identificador consistente")

            # ==================================
            # PRUEBA 7: FALLO DE GUARDADO
            # ==================================

            print("\nPRUEBA 7: Fallo de escritura")

            contenido_anterior = (
                ruta_prueba.read_text(
                    encoding="utf-8"
                )
            )

            with patch.object(
                s.os,
                "replace",
                side_effect=OSError(
                    "Fallo simulado de escritura"
                ),
            ):

                try:
                    s.establecer_caso_activo(
                        "empleado_error",
                        1234,
                    )

                except OSError:
                    pass

                else:
                    raise AssertionError(
                        "No se detectó el fallo simulado."
                    )

            contenido_actual = (
                ruta_prueba.read_text(
                    encoding="utf-8"
                )
            )

            assert (
                contenido_actual
                == contenido_anterior
            )

            print("OK: Archivo original conservado")

            # ==================================
            # PRUEBA 8: JSON DAÑADO
            # ==================================

            print("\nPRUEBA 8: JSON dañado")

            texto_danado = "{json_invalido"

            ruta_prueba.write_text(
                texto_danado,
                encoding="utf-8",
            )

            error_detectado = False

            try:
                s.cargar_sesiones()

            except ValueError:
                error_detectado = True

            assert error_detectado is True

            assert ruta_prueba.read_text(
                encoding="utf-8"
            ) == texto_danado

            print("OK: Archivo dañado conservado")

            # ==================================
            # PRUEBA 9: TIPO INCORRECTO
            # ==================================

            print("\nPRUEBA 9: Tipo de datos")

            ruta_prueba.write_text(
                "[]",
                encoding="utf-8",
            )

            tipo_detectado = False

            try:
                s.cargar_sesiones()

            except TypeError:
                tipo_detectado = True

            assert tipo_detectado is True

            assert ruta_prueba.read_text(
                encoding="utf-8"
            ) == "[]"

            print("OK: Tipo incorrecto detectado")

    print("\n" + "=" * 45)
    print("TODAS LAS PRUEBAS COMPLETADAS")
    print("=" * 45)


if __name__ == "__main__":
    ejecutar_pruebas()
