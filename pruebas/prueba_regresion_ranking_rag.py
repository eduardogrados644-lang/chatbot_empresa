"Regresión no destructiva con registros del diagnóstico real de ranking."

"Los puntajes semánticos/léxicos se reproducen desde el diagnóstico histórico;"
"NO sustituye repetir las 100 consultas con ChromaDB real."


import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

BASE = Path(__file__).resolve().parent.parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

rag_real = importlib.import_module("servicios.rag_real")


CASOS_DIAGNOSTICO = [{'numero': 7,
  'pregunta': 'Quiero comprar un producto, ¿qué pasos sigo?',
  'consulta': 'Quiero comprar un producto, ¿qué pasos sigo? proceso de compra comprar pedido '
              'pasos compra',
  'fuente_esperada': 'comercial/proceso_compra.txt',
  'candidatos': [('comercial/proceso_compra.txt', 0.801974, 0.382566),
                 ('comercial/proceso_compra.txt', 0.57084, 0.570977),
                 ('faq/preguntas_frecuentes.txt', 0.434002, 0.477496),
                 ('logistica/envios.txt', 0.320452, 0.57387),
                 ('logistica/envios.txt', 0.27939, 0.635316),
                 ('politicas/garantia.txt', 0.266876, 0.52031),
                 ('productos/marcas_y_disponibilidad.txt', 0.24683, 0.570426),
                 ('productos/marcas_y_disponibilidad.txt', 0.24104, 0.5849)]},
 {'numero': 14,
  'pregunta': '¿Qué hace la empresa?',
  'consulta': '¿Qué hace la empresa? identidad empresa giro actividad negocio a que se dedica',
  'fuente_esperada': 'empresa/identidad.txt',
  'candidatos': [('empresa/identidad.txt', 0.59677, 0.386646),
                 ('empresa/identidad.txt', 0.561651, 0.658118),
                 ('empresa/identidad.txt', 0.48519, 0.665597),
                 ('empresa/ubicaciones.txt', 0.350971, 0.586858),
                 ('empresa/contacto.txt', 0.334909, 0.627013),
                 ('empresa/contacto.txt', 0.313484, 0.680577),
                 ('planes/micro_empresa.txt', 0.288139, 0.693939),
                 ('planes/micro_empresa.txt', 0.278606, 0.717771)]},
 {'numero': 23,
  'pregunta': '¿Puedo recoger mi pedido?',
  'consulta': '¿Puedo recoger mi pedido?',
  'fuente_esperada': 'logistica/recojo.txt',
  'candidatos': [('logistica/recojo.txt', 0.571861, 0.770347),
                 ('logistica/envios.txt', 0.567176, 0.58206),
                 ('comercial/proceso_compra.txt', 0.486546, 0.533634),
                 ('logistica/envios.txt', 0.232014, 0.669964),
                 ('logistica/envios.txt', 0.230769, 0.673078),
                 ('logistica/envios.txt', 0.224009, 0.689978),
                 ('faq/preguntas_frecuentes.txt', 0.205631, 0.485922),
                 ('faq/preguntas_frecuentes.txt', 0.167894, 0.580266)]},
 {'numero': 24,
  'pregunta': '¿Tienen recojo?',
  'consulta': '¿Tienen recojo? recojo recoger retiro pedido recoger compra',
  'fuente_esperada': 'logistica/recojo.txt',
  'candidatos': [('comercial/proceso_compra.txt', 0.562105, 0.544738),
                 ('logistica/recojo.txt', 0.471026, 0.647435),
                 ('logistica/recojo.txt', 0.43811, 0.729725),
                 ('logistica/envios.txt', 0.386278, 0.659305),
                 ('logistica/envios.txt', 0.37889, 0.648929),
                 ('faq/preguntas_frecuentes.txt', 0.369304, 0.451741),
                 ('logistica/envios.txt', 0.246073, 0.634817),
                 ('logistica/envios.txt', 0.231323, 0.671693)]},
 {'numero': 25,
  'pregunta': '¿Cómo funciona el recojo de productos?',
  'consulta': '¿Cómo funciona el recojo de productos?',
  'fuente_esperada': 'logistica/recojo.txt',
  'candidatos': [('logistica/recojo.txt', 0.645517, 0.586208),
                 ('logistica/envios.txt', 0.504012, 0.73997),
                 ('politicas/garantia.txt', 0.479586, 0.551036),
                 ('productos/categorias.txt', 0.467921, 0.580197),
                 ('productos/marcas_y_disponibilidad.txt', 0.45866, 0.603351),
                 ('productos/marcas_y_disponibilidad.txt', 0.449159, 0.627103),
                 ('productos/categorias.txt', 0.441938, 0.645156),
                 ('faq/preguntas_frecuentes.txt', 0.440673, 0.648318)]},
 {'numero': 70,
  'pregunta': '¿Tienen servicio de seguridad electrónica?',
  'consulta': '¿Tienen servicio de seguridad electrónica? seguridad electronica instalacion '
              'sistemas seguridad',
  'fuente_esperada': 'servicios/seguridad_electronica.txt',
  'candidatos': [('servicios/soporte_remoto.txt', 0.779274, 0.501816),
                 ('servicios/seguridad_electronica.txt', 0.769262, 0.276844),
                 ('servicios/seguridad_electronica.txt', 0.745113, 0.337219),
                 ('servicios/soporte_in_situ.txt', 0.628455, 0.628863),
                 ('servicios/ciberseguridad.txt', 0.529391, 0.426522),
                 ('servicios/ciberseguridad.txt', 0.469524, 0.326189),
                 ('servicios/soporte_ti.txt', 0.456495, 0.558761),
                 ('servicios/recuperacion_datos.txt', 0.442197, 0.644508)]},
 {'numero': 72,
  'pregunta': '¿Tienen soporte in situ?',
  'consulta': '¿Tienen soporte in situ? soporte in situ presencial tecnico presencial',
  'fuente_esperada': 'servicios/soporte_in_situ.txt',
  'candidatos': [('faq/preguntas_frecuentes.txt', 0.642101, 0.294747),
                 ('servicios/soporte_in_situ.txt', 0.604682, 0.538296),
                 ('servicios/soporte_ti.txt', 0.600506, 0.548736),
                 ('servicios/soporte_in_situ.txt', 0.585444, 0.58639),
                 ('faq/preguntas_frecuentes.txt', 0.52242, 0.29395),
                 ('servicios/soporte_remoto.txt', 0.472394, 0.569015),
                 ('servicios/soporte_remoto.txt', 0.461221, 0.596947),
                 ('servicios/soporte_ti.txt', 0.44668, 0.633301)]},
 {'numero': 73,
  'pregunta': '¿Tienen soporte remoto?',
  'consulta': '¿Tienen soporte remoto? soporte remoto asistencia a distancia',
  'fuente_esperada': 'servicios/soporte_remoto.txt',
  'candidatos': [('servicios/soporte_ti.txt', 0.680716, 0.498211),
                 ('servicios/soporte_remoto.txt', 0.644885, 0.587788),
                 ('faq/preguntas_frecuentes.txt', 0.637841, 0.155399),
                 ('servicios/soporte_remoto.txt', 0.626633, 0.633417),
                 ('faq/preguntas_frecuentes.txt', 0.575031, 0.312424),
                 ('servicios/soporte_in_situ.txt', 0.49635, 0.584125),
                 ('servicios/soporte_ti.txt', 0.471644, 0.64589),
                 ('servicios/soporte_in_situ.txt', 0.467268, 0.656831)]}]


class ColeccionSimulada:
    def __init__(self, caso):
        self.caso = caso
        self.puntajes = {}
        self.filas = []
        for n, (fuente, puntaje, distancia) in enumerate(caso["candidatos"]):
            identificador = f"fragmento-{n}"
            self.puntajes[identificador] = puntaje
            ruta = Path(fuente)
            self.filas.append((
                identificador,
                {"source": fuente, "category": ruta.parent.as_posix(),
                 "topic": ruta.stem, "content_role": "contenido"},
                distancia,
            ))

    def count(self):
        return len(self.filas)

    def query(self, query_texts, n_results, include):
        if query_texts != [self.caso["consulta"]]:
            raise AssertionError(
                f"Consulta inesperada: {query_texts[0]!r}. "
                f"Esperada: {self.caso['consulta']!r}"
            )
        filas = self.filas[:n_results]
        return {
            "documents": [[fila[0] for fila in filas]],
            "metadatas": [[fila[1] for fila in filas]],
            "distances": [[fila[2] for fila in filas]],
        }


class PruebasRegresionRanking(unittest.TestCase):
    def _verificar(self, caso):
        coleccion = ColeccionSimulada(caso)

        def puntaje_guardado(pregunta, documento, metadata, distancia, tema, objetos):
            return coleccion.puntajes[documento]

        with (
            patch.object(rag_real, "obtener_coleccion", return_value=coleccion),
            patch.object(
                rag_real,
                "calcular_puntaje_hibrido",
                side_effect=puntaje_guardado,
            ),
        ):
            respuesta = rag_real.consultar_rag(caso["pregunta"])

        self.assertTrue(respuesta["encontrado"])
        self.assertEqual(respuesta["fuentes"][0], caso["fuente_esperada"])

    def test_01_ocho_casos_del_diagnostico(self):
        for caso in CASOS_DIAGNOSTICO:
            with self.subTest(caso=caso["numero"]):
                self._verificar(caso)

    def test_02_pasos_compra_prevalece_frente_a_catalogo(self):
        self.assertEqual(
            rag_real.detectar_tema("Quiero comprar un producto, ¿qué pasos sigo?"),
            "compra",
        )
        self.assertEqual(
            rag_real.detectar_tema("¿Qué productos venden?"),
            "producto",
        )

    def test_03_identidad_empresa(self):
        self.assertEqual(rag_real.detectar_tema("¿Qué hace la empresa?"), "identidad")

    def test_04_recojo_pedido_no_se_expande(self):
        consulta = "¿Puedo recoger mi pedido?"
        self.assertEqual(rag_real.expandir_consulta(consulta, "recojo"), consulta)

    def test_05_recojo_productos_no_se_expande(self):
        consulta = "¿Cómo funciona el recojo de productos?"
        self.assertEqual(rag_real.expandir_consulta(consulta, "recojo"), consulta)

    def test_06_recojo_corto_conserva_expansion(self):
        consulta = rag_real.expandir_consulta("¿Tienen recojo?", "recojo")
        self.assertIn("retiro", consulta)

    def test_07_bono_solo_para_tema_exacto(self):
        self.assertEqual(rag_real.bonificacion_fuente_especifica(
            "soporte_remoto", {"topic": "soporte_remoto"}), 0.11)
        self.assertEqual(rag_real.bonificacion_fuente_especifica(
            "soporte_remoto", {"topic": "soporte_ti"}), 0.0)

    def test_08_bono_no_se_aplica_a_reglas(self):
        self.assertEqual(rag_real.bonificacion_fuente_especifica(
            "recojo", {"topic": "recojo", "content_role": "regla"}), 0.0)

    def test_09_bono_no_se_aplica_a_otros_temas(self):
        self.assertEqual(rag_real.bonificacion_fuente_especifica(
            "garantia", {"topic": "garantia"}), 0.0)

    def test_10_el_bono_no_aprueba_resultados_debiles(self):
        caso = {"pregunta": "¿Tienen recojo?", "consulta":
                rag_real.expandir_consulta("¿Tienen recojo?", "recojo"),
                "candidatos": [("logistica/recojo.txt", 0.23, 0.5)]}
        coleccion = ColeccionSimulada(caso)
        with (
            patch.object(rag_real, "obtener_coleccion", return_value=coleccion),
            patch.object(rag_real, "calcular_puntaje_hibrido", return_value=0.23),
        ):
            respuesta = rag_real.consultar_rag(caso["pregunta"])
        self.assertFalse(respuesta["encontrado"])

    def test_11_consultas_dinamicas_siguen_rechazadas(self):
        respuesta = rag_real.consultar_rag("¿Cuál es el precio actual de Bitcoin?")
        self.assertFalse(respuesta["encontrado"])

    def test_12_bono_inexistente_no_eleva_score(self):
        self.assertEqual(rag_real.bonificacion_fuente_especifica(
            None, {"topic": "recojo"}), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
