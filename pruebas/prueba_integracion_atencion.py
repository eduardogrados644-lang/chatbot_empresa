"""Prueba aislada del flujo cliente -> empleado -> cierre.

Copia módulos a una carpeta temporal; no toca la carpeta datos/ real.
La IA, el RAG y la caché se sustituyen por simulaciones.
"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RUTA_PROYECTO = Path(__file__).resolve().parent.parent

MODULOS_REALES = (
    "chatbot.py",
    "derivacion.py",
    "gestion_empleados.py",
    "sesiones.py",
    "sesiones_empleados.py",
    "normalizador.py",
)

CONFIG_FICTICIA = '''
UTC_OFFSET_HORAS = -5
MENSAJE_CONFIRMACION_HUMANA_INVALIDA = "Confirma con si o no"
MENSAJE_CONTINUAR_BOT = "Continuamos con el bot"
MENSAJE_DERIVACION_EXISTENTE = "Caso ya abierto"
MENSAJE_DERIVACION_NUEVA = "Caso creado"
MENSAJE_EN_ATENCION = "En atencion"
MENSAJE_OFRECER_HUMANO = "Ofrecemos asesor"
MENSAJE_PENDIENTE = "Pendiente"
MENSAJE_REINTENTAR_CONSULTA = "Reintenta"
MENSAJE_ATENCION_FINALIZADA = "Atencion finalizada"
MENSAJE_ATENCION_INICIADA = "Atencion iniciada"


def buscar_empleado(numero):
    empleados = {
        "numero_empleado_1": "empleado_1",
        "numero_empleado_2": "empleado_2",
    }
    identificador = empleados.get(numero)
    if identificador is None:
        return None
    return {"id": identificador, "activo": True}
'''

CONFIG_SISTEMA_FICTICIA = '''
UTC_OFFSET_HORAS = -5
DIGITOS_CASO = 4
PREFIJO_CASO = "CASO"
MAX_CASOS_SIMULTANEOS = 3
MAX_FALLOS_ANTES_HUMANO = 2
'''

DETECTOR_FICTICIO = '''
def detectar_intencion(mensaje):
    solicitud = "asesor" in mensaje.lower()
    return {
        "requiere_humano": solicitud,
        "ofrecer_humano": False,
        "intencion": "solicitud_asesor" if solicitud else "consulta_normal",
        "categoria": "general",
        "origen": "prueba",
        "confianza": 1.0,
    }


def interpretar_confirmacion(mensaje):
    return mensaje.lower().strip() in ("si", "sí")
'''

BLOQUEAR_IA = '''
def generar_respuesta(*args, **kwargs):
    raise AssertionError("La IA no debe ejecutarse en esta prueba")
'''

BLOQUEAR_RAG = '''
def consultar_rag(*args, **kwargs):
    raise AssertionError("El RAG no debe ejecutarse en esta prueba")
'''

BLOQUEAR_CACHE = '''
def buscar_cache(*args, **kwargs):
    raise AssertionError("La cache no debe ejecutarse en esta prueba")


def guardar_cache(*args, **kwargs):
    raise AssertionError("La cache no debe ejecutarse en esta prueba")
'''

EJERCICIO = '''
import chatbot as bot
import derivacion as d
import gestion_empleados as g
import sesiones_empleados as se

CLIENTE = "cliente_ficticio"
EMPLEADO = "numero_empleado_1"
OTRO = "numero_empleado_2"

# 1. El cliente solicita un asesor.
respuesta = bot.procesar_mensaje(
    "Necesito hablar con un asesor", CLIENTE
)
casos = d.listar_consultas_pendientes()
assert len(casos) == 1, "No se registro exactamente un caso"
caso_id = casos[0]["id"]
assert str(caso_id) in respuesta or "Caso creado" in respuesta
print("OK: caso creado desde el chatbot")

# 2. Mientras esta pendiente, el siguiente mensaje se guarda.
bot.procesar_mensaje("Primer seguimiento privado", CLIENTE)
caso = d.obtener_consulta_pendiente(caso_id)
assert len(caso["mensajes"]) == 2
print("OK: seguimiento guardado")

# 3. Empleado toma el caso.
seleccion = g.procesar_comando_empleado(
    f"tomar {caso_id}", EMPLEADO
)
assert seleccion["enviar_usuario"] is True
caso = d.obtener_consulta_pendiente(caso_id)
assert caso["estado"] == "en_atencion"
assert caso["empleado_id"] == "empleado_1"
assert se.obtener_caso_activo("empleado_1") == caso_id
print("OK: empleado asignado y caso activo")

# 4. El empleado ajeno no puede tomar ni leer la conversacion.
rechazo = g.procesar_comando_empleado(
    f"tomar {caso_id}", OTRO
)
assert rechazo["enviar_usuario"] is False
assert se.obtener_caso_activo("empleado_2") is None
lectura = g.procesar_comando_empleado(
    f"ver {caso_id}", OTRO
)
assert "Primer seguimiento privado" not in lectura["mensaje_empleado"]
print("OK: acceso de otro empleado bloqueado")

# 5. Durante atencion humana, el bot solo registra mensajes.
respuesta = bot.procesar_mensaje("Segundo seguimiento privado", CLIENTE)
caso = d.obtener_consulta_pendiente(caso_id)
assert len(caso["mensajes"]) == 3
assert "atencion" in respuesta.lower()
print("OK: mensajes registrados sin ejecutar IA/RAG/cache")

# 6. El empleado responde.
respuesta = g.procesar_comando_empleado(
    "Estamos revisando su caso", EMPLEADO
)
assert respuesta["enviar_usuario"] is True
assert respuesta["usuario_id"] == CLIENTE
assert respuesta["mensaje_usuario"] == "Estamos revisando su caso"
caso = d.obtener_consulta_pendiente(caso_id)
assert len(caso["mensajes"]) == 4
print("OK: respuesta humana registrada")

# 7. Confirma el cierre y comprueba persistencia.
solicitud = g.procesar_comando_empleado("cerrar", EMPLEADO)
assert "confirm" in solicitud["mensaje_empleado"].lower()
cierre = g.procesar_comando_empleado("si", EMPLEADO)
assert cierre["enviar_usuario"] is True
assert d.obtener_consulta_pendiente(caso_id) is None
resueltas = d.cargar_lista(d.RUTA_RESUELTAS)
assert len(resueltas) == 1
assert resueltas[0]["id"] == caso_id
assert resueltas[0]["estado"] == "resuelta"
assert len(resueltas[0]["mensajes"]) == 4
assert se.obtener_caso_activo("empleado_1") is None
assert se.obtener_cierre_pendiente("empleado_1") is None
print("OK: cierre y persistencia correctos")
'''


def crear_archivo(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido.strip() + "\n", encoding="utf-8")


class PruebaIntegracionAtencion(unittest.TestCase):
    def test_flujo_completo_en_carpeta_aislada(self):
        with tempfile.TemporaryDirectory(prefix="chatbot_integracion_") as temporal:
            directorio = Path(temporal)

            # Solo se leen los archivos del proyecto; nunca se ejecutan alli.
            for nombre in MODULOS_REALES:
                origen = RUTA_PROYECTO / nombre
                self.assertTrue(origen.is_file(), f"Falta {nombre}")
                shutil.copy2(origen, directorio / nombre)

            # El modulo RAG nuevo pertenece a la carpeta servicios/ existente.
            (directorio / "servicios").mkdir(parents=True, exist_ok=True)
            shutil.copy2(
                RUTA_PROYECTO / "servicios" / "versionado_rag.py",
                directorio / "servicios" / "versionado_rag.py",
            )

            # Configuracion ficticia, sin credenciales ni archivos de empresa.
            crear_archivo(directorio / "config.py", CONFIG_FICTICIA)
            crear_archivo(
                directorio / "config_sistema.py", CONFIG_SISTEMA_FICTICIA
            )
            crear_archivo(directorio / "cache.py", BLOQUEAR_CACHE)
            crear_archivo(directorio / "servicios" / "__init__.py", "")
            crear_archivo(
                directorio / "servicios" / "detector_intencion.py",
                DETECTOR_FICTICIO,
            )
            crear_archivo(directorio / "servicios" / "ia.py", BLOQUEAR_IA)
            crear_archivo(directorio / "servicios" / "rag.py", BLOQUEAR_RAG)
            crear_archivo(
                directorio / "servicios" / "validador_respuesta.py",
                'RESPUESTA_SIN_DATO = "SIN_DATO"',
            )

            resultado = subprocess.run(
                [sys.executable, "-c", EJERCICIO],
                cwd=directorio,
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )

            self.assertEqual(
                resultado.returncode,
                0,
                "La prueba de integración falló:\n"
                + resultado.stdout + "\n" + resultado.stderr,
            )
            print("\n" + resultado.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
