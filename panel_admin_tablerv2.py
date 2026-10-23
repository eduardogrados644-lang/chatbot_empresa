
"""J&P - Panel administrador mejorado.

Interfaz de demostracion local con:
- Barra lateral y navegacion estable.
- Resumen separado de empleados y casos.
- Selector dinamico de empleados activos.
- Notificaciones persistentes en SQLite.
- Iconos SVG sin dependencias externas.
- Correccion de burbujas del chat interno.

Conserva los modulos originales del proyecto.

Ejecutar:
    python panel_admin_tablerv2.py

Abrir:
    http://127.0.0.1:8766
"""

import json
import secrets
import time
from urllib.parse import urlparse

import panel_empleados_seguro_demo as base

HTML_ORIGINAL = base.construir_html
INICIAR_ORIGINAL = base.iniciar_panel
SERVIDOR_ORIGINAL = base.ThreadingHTTPServer

SEGURIDAD = None
DERIVACION = None


# ==========================================
# BASE DE DATOS DE NOTIFICACIONES
# ==========================================

def preparar_notificaciones(seguridad):
    with seguridad.bloqueo, seguridad._conexion() as bd:
        bd.execute("""
            CREATE TABLE IF NOT EXISTS alertas_admin (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clave TEXT NOT NULL UNIQUE,
                tipo TEXT NOT NULL,
                titulo TEXT NOT NULL,
                detalle TEXT NOT NULL,
                destino TEXT NOT NULL,
                caso_id INTEGER,
                empleado TEXT,
                fecha REAL NOT NULL,
                leida INTEGER NOT NULL DEFAULT 0
            )
        """)

        bd.execute("""
            CREATE TABLE IF NOT EXISTS estado_alertas_admin (
                clave TEXT PRIMARY KEY,
                valor TEXT NOT NULL
            )
        """)


def leer_estado(bd, clave):
    fila = bd.execute(
        "SELECT valor FROM estado_alertas_admin WHERE clave=?",
        (clave,),
    ).fetchone()
    return fila["valor"] if fila else None


def guardar_estado(bd, clave, valor):
    bd.execute("""
        INSERT INTO estado_alertas_admin (clave, valor)
        VALUES (?, ?)
        ON CONFLICT(clave) DO UPDATE SET
            valor=excluded.valor
    """, (clave, valor))


def registrar_alerta(
    bd,
    clave,
    tipo,
    titulo,
    detalle,
    destino="notificaciones",
    caso_id=None,
    empleado=None,
):
    bd.execute("""
        INSERT OR IGNORE INTO alertas_admin (
            clave, tipo, titulo, detalle,
            destino, caso_id, empleado, fecha
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        clave, tipo, titulo, detalle,
        destino, caso_id, empleado, time.time(),
    ))


# ==========================================
# NOTIFICACIONES DE AUDITORIA
# ==========================================

def revisar_auditoria(bd):
    anterior = leer_estado(bd, "auditoria_id")

    if anterior is None:
        fila = bd.execute("""
            SELECT COALESCE(MAX(id), 0) AS id
            FROM auditoria
        """).fetchone()

        guardar_estado(
            bd, "auditoria_id", str(fila["id"])
        )
        return

    filas = bd.execute("""
        SELECT id, accion, actor, objetivo
        FROM auditoria
        WHERE id > ?
        ORDER BY id ASC
        LIMIT 500
    """, (int(anterior),)).fetchall()

    nombres = {
        fila["usuario"]: fila["nombre"]
        for fila in bd.execute(
            "SELECT usuario, nombre FROM usuarios"
        ).fetchall()
    }

    ultimo = int(anterior)

    for evento in filas:
        ultimo = evento["id"]
        accion = evento["accion"]
        actor = evento["actor"]
        objetivo = evento["objetivo"]

        nombre_actor = nombres.get(actor, actor)
        nombre_objetivo = nombres.get(objetivo, objetivo)

        tipo = None
        titulo = ""
        detalle = ""
        destino = "notificaciones"
        empleado = None

        if accion == "inicio_correcto" and actor != "administrador":
            tipo = "empleados"
            titulo = "Empleado conectado"
            detalle = nombre_actor + " inició sesión."
            destino = "empleados"

        elif accion == "sesion_cerrada" and actor != "administrador":
            tipo = "empleados"
            titulo = "Empleado desconectado"
            detalle = nombre_actor + " cerró sesión."
            destino = "empleados"

        elif accion == "mensaje_interno" and actor != "administrador":
            tipo = "chat"
            titulo = "Nuevo mensaje interno"
            detalle = nombre_actor + " escribió al administrador."
            destino = "interno"
            empleado = actor

        elif accion == "empleado_invitado":
            tipo = "empleados"
            titulo = "Invitación creada"
            detalle = "Se invitó a " + nombre_objetivo + "."
            destino = "empleados"

        elif accion == "cuenta_activada":
            tipo = "empleados"
            titulo = "Cuenta activada"
            detalle = "Se activó la cuenta de " + nombre_objetivo + "."
            destino = "empleados"

        elif accion == "empleado_desactivado":
            tipo = "empleados"
            titulo = "Cuenta desactivada"
            detalle = nombre_objetivo + " perdió el acceso."
            destino = "empleados"

        elif accion == "permisos_modificados":
            tipo = "empleados"
            titulo = "Permisos actualizados"
            detalle = "Se actualizaron los accesos de " + nombre_objetivo + "."
            destino = "empleados"

        elif accion in (
            "inicio_rechazado",
            "acceso_bloqueado",
            "clave_cambiada",
            "restablecimiento",
        ):
            tipo = "seguridad"
            titulo = "Actividad de seguridad"
            detalle = accion.replace("_", " ") + ": " + nombre_actor

        if tipo:
            registrar_alerta(
                bd,
                "auditoria:" + str(evento["id"]),
                tipo,
                titulo,
                detalle,
                destino,
                empleado=empleado,
            )

    guardar_estado(bd, "auditoria_id", str(ultimo))


# ==========================================
# NOTIFICACIONES DE CASOS
# ==========================================

def obtener_estado_casos():
    """Leer los archivos de casos fuera del bloqueo SQLite."""

    abiertos = DERIVACION.listar_consultas_pendientes()
    resueltos = DERIVACION.cargar_lista(
        DERIVACION.RUTA_RESUELTAS
    )

    estado = {}

    for caso in abiertos + resueltos:
        mensajes = caso.get("mensajes") or []
        identificador = str(caso["id"])

        estado[identificador] = {
            "estado": caso.get("estado", ""),
            "mensajes": len(mensajes),
            "responsable": caso.get("empleado_id"),
            "ultimo_origen": (
                mensajes[-1].get("origen", "")
                if mensajes else ""
            ),
        }

    return estado


def revisar_casos(bd, actual):
    anterior_texto = leer_estado(bd, "casos")

    if anterior_texto is None:
        guardar_estado(
            bd,
            "casos",
            json.dumps(actual, ensure_ascii=False),
        )
        return

    anterior = json.loads(anterior_texto)

    for identificador, nuevo in actual.items():
        viejo = anterior.get(identificador)
        numero = int(identificador)
        codigo = "CASO-" + identificador.zfill(4)

        if viejo is None:
            registrar_alerta(
                bd,
                "caso:nuevo:" + identificador,
                "casos",
                "Nuevo caso registrado",
                codigo + " ingresó al sistema.",
                "casos",
                numero,
            )
            continue

        if viejo["estado"] != nuevo["estado"]:
            if nuevo["estado"] == "en_atencion":
                registrar_alerta(
                    bd,
                    "caso:asignado:" + identificador,
                    "casos",
                    "Caso asignado",
                    codigo + " está en atención por "
                    + str(nuevo["responsable"] or "un empleado") + ".",
                    "casos",
                    numero,
                )

            elif nuevo["estado"] == "resuelta":
                registrar_alerta(
                    bd,
                    "caso:resuelto:" + identificador,
                    "casos",
                    "Caso resuelto",
                    codigo + " fue cerrado.",
                    "casos",
                    numero,
                )

        if (
            nuevo["mensajes"] > viejo["mensajes"]
            and nuevo["ultimo_origen"] == "usuario"
        ):
            registrar_alerta(
                bd,
                "caso:mensaje:" + identificador
                + ":" + str(nuevo["mensajes"]),
                "casos",
                "Nuevo mensaje de cliente",
                codigo + " recibió un mensaje.",
                "casos",
                numero,
            )

    guardar_estado(
        bd,
        "casos",
        json.dumps(actual, ensure_ascii=False),
    )


def obtener_notificaciones():
    estado_casos = obtener_estado_casos()

    with SEGURIDAD.bloqueo, SEGURIDAD._conexion() as bd:
        revisar_auditoria(bd)
        revisar_casos(bd, estado_casos)

        bd.execute("""
            DELETE FROM alertas_admin
            WHERE id NOT IN (
                SELECT id FROM alertas_admin
                ORDER BY id DESC LIMIT 300
            )
        """)

        filas = bd.execute("""
            SELECT id, tipo, titulo, detalle,
                   destino, caso_id, empleado,
                   fecha, leida
            FROM alertas_admin
            ORDER BY id DESC
            LIMIT 80
        """).fetchall()

        sin_leer = bd.execute("""
            SELECT COUNT(*) AS total
            FROM alertas_admin
            WHERE leida=0
        """).fetchone()["total"]

    return {
        "notificaciones": [dict(fila) for fila in filas],
        "sin_leer": sin_leer,
    }


def marcar_notificaciones(datos):
    identificador = datos.get("id")

    if identificador is not None and type(identificador) is not int:
        raise ValueError("Identificador incorrecto.")

    with SEGURIDAD.bloqueo, SEGURIDAD._conexion() as bd:
        if identificador is None:
            bd.execute("""
                UPDATE alertas_admin
                SET leida=1 WHERE leida=0
            """)
        else:
            bd.execute("""
                UPDATE alertas_admin
                SET leida=1 WHERE id=?
            """, (identificador,))

    return {"mensaje": "Notificaciones marcadas como leídas."}


# ==========================================
# RUTAS HTTP ADICIONALES
# ==========================================

class ServidorTabler(SERVIDOR_ORIGINAL):

    def __init__(self, direccion, manejador_original):

        class ManejadorTabler(manejador_original):

            def do_GET(self):
                ruta = urlparse(self.path).path

                if ruta != "/api/admin/notificaciones":
                    return super().do_GET()

                try:
                    cuenta = self.sesion()[1]
                    self.solo_admin(cuenta)

                    self.enviar(200, obtener_notificaciones())

                except (base.AccesoDenegado, base.TokenInvalido):
                    self.enviar(401, {"error": "Inicia sesión."})

                except base.PermisoDenegado as error:
                    self.enviar(403, {"error": str(error)})

                except (ValueError, TypeError) as error:
                    self.enviar(400, {"error": str(error)})

            def do_POST(self):
                if self.path != "/api/admin/notificaciones/leer":
                    return super().do_POST()

                try:
                    _, cuenta, csrf = self.sesion()
                    self.solo_admin(cuenta)

                    if not secrets.compare_digest(
                        self.headers.get("X-CSRF-Token", ""),
                        csrf,
                    ):
                        raise base.PermisoDenegado(
                            "Token CSRF incorrecto."
                        )

                    datos = self.leer_json()
                    self.enviar(
                        200,
                        marcar_notificaciones(datos),
                    )

                except (base.AccesoDenegado, base.TokenInvalido):
                    self.enviar(401, {"error": "Inicia sesión."})

                except base.PermisoDenegado as error:
                    self.enviar(403, {"error": str(error)})

                except (ValueError, TypeError) as error:
                    self.enviar(400, {"error": str(error)})

        super().__init__(direccion, ManejadorTabler)


# ==========================================
# CSS - ESTRUCTURA ESTABLE
# ==========================================

ESTILO_TABLER = r"""
<style>
[hidden] {
    display: none !important;
}

#adminPanel.tb-ui {
    display: grid;
    grid-template-columns: 236px minmax(0, 1fr);
    width: 100%;
    max-width: none !important;
    min-height: 100vh;
    margin: 0 !important;
    padding: 0 !important;
    border: none;
    border-radius: 0;
    background: #f4f7fb;
    color: #24344b;
}

body:has(#adminPanel.tb-ui:not([hidden])) > header {
    display: none;
}

.tb-sidebar {
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    padding: 24px 13px;
    background: #18283f;
    color: #d1deed;
}

.tb-brand {
    margin: 0 12px 29px;
    color: white;
    font-size: 24px;
    font-weight: 800;
}

.tb-brand small {
    display: block;
    margin-top: 5px;
    color: #a8b9cd;
    font-size: 11px;
    font-weight: 400;
}

.tb-nav {
    display: grid;
    gap: 5px;
}

.tb-nav button {
    display: flex;
    align-items: center;
    gap: 12px;
    width: 100%;
    padding: 12px 13px;
    border: none;
    border-radius: 9px;
    background: transparent;
    color: #c7d5e6;
    font-size: 13px;
    font-weight: 600;
    text-align: left;
}

.tb-nav button:hover {
    background: #294361;
    color: white;
}

.tb-nav button.activo {
    background: #315b89;
    color: white;
}

.tb-icon {
    width: 20px;
    height: 20px;
    flex: 0 0 20px;
}

.tb-main {
    min-width: 0;
    width: 100%;
    padding: 26px 30px 40px;
}

.tb-main > h2,
.tb-main > p {
    display: none !important;
}

.tb-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 14px;
    margin-bottom: 25px;
}

.tb-top h1 {
    margin: 0;
    font-size: 23px;
    color: #20314a;
}

.tb-subtitle {
    margin: 6px 0 0;
    color: #77879b;
    font-size: 12px;
}

.tb-actions {
    display: flex;
    align-items: center;
    gap: 10px;
}

.tb-user {
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 7px 12px;
    background: white;
    border: 1px solid #e0e7f1;
    border-radius: 10px;
    font-size: 12px;
    font-weight: 700;
}

.tb-avatar {
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: 9px;
    background: #e5efff;
    color: #2063b4;
}

.tb-bell {
    display: grid;
    place-items: center;
    position: relative;
    width: 43px;
    height: 43px;
    background: white;
    color: #31465e;
    border: 1px solid #d9e4f0;
    border-radius: 10px;
}

.tb-bell:hover {
    background: #edf5ff;
    color: #1766c5;
}

.tb-count {
    position: absolute;
    top: -6px;
    right: -6px;
    min-width: 19px;
    padding: 3px 5px;
    background: #df4055;
    color: white;
    border-radius: 999px;
    font-size: 10px;
}

.tb-view-title {
    margin: 0 0 17px;
    font-size: 19px;
    color: #263750;
}

#adminPanel.tb-ui .estadisticas {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
    margin-bottom: 20px;
}

.tb-metrics {
    min-width: 0;
    padding: 19px;
    background: white;
    border: 1px solid #e1e8f2;
    border-radius: 13px;
}

.tb-metrics h2 {
    margin: 0 0 16px;
    font-size: 16px;
    color: #273b55;
}

.tb-stat-tiles {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 11px;
}

#adminPanel .tb-stat-tiles .estadistica {
    min-width: 0;
    margin: 0;
    padding: 18px 15px;
    border: 1px solid #e1e8f1;
    border-radius: 10px;
    background: #fafcff;
}

.tb-stat-tiles .estadistica strong {
    display: block;
    margin-top: 9px;
    font-size: 29px;
    color: #203b5d;
}

.tb-stat-tiles .estadistica small {
    color: #708299;
    font-size: 12px;
}

.tb-overview,
.tb-selector {
    margin-bottom: 18px;
    padding: 19px;
    background: white;
    border: 1px solid #e0e7f0;
    border-radius: 12px;
}

.tb-overview p {
    color: #697c91;
    line-height: 1.6;
}

#adminPanel.tb-ui .contenido {
    display: block !important;
    width: 100%;
    margin: 0;
}

#adminPanel.tb-ui .contenido > .panel {
    display: block;
    width: 100%;
    max-width: none;
    margin: 0;
    padding: 22px;
    border: 1px solid #e0e7f0;
    border-radius: 12px;
    background: #fff;
}

#adminPanel.tb-ui .contenido > .panel[hidden] {
    display: none !important;
}

.tb-part-hide,
.tb-case-hide {
    display: none !important;
}

.tb-filtros {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 0 0 18px;
}

.tb-filtros button {
    background: #edf2f9;
    color: #38506b;
    font-size: 12px;
}

.tb-filtros button.activo {
    background: #2168c5;
    color: white;
}

.tb-notif-view {
    width: 100%;
    padding: 22px;
    background: white;
    border: 1px solid #e1e8f1;
    border-radius: 12px;
}

.tb-alertas {
    display: grid;
    gap: 10px;
    margin-top: 16px;
}

.tb-alerta {
    width: 100%;
    padding: 15px;
    background: #fff;
    color: #273b55;
    border: 1px solid #dce5ef;
    border-radius: 10px;
    text-align: left;
    font-weight: normal;
}

.tb-alerta.nueva {
    border-left: 4px solid #176acb;
}

.tb-alerta:hover {
    background: #f3f8ff;
}

.tb-alerta strong,
.tb-alerta span,
.tb-alerta small {
    display: block;
    margin-bottom: 5px;
}

.tb-alerta span {
    color: #61748a;
    line-height: 1.5;
}

.tb-empty {
    padding: 22px;
    color: #73849a;
    border: 1px dashed #d9e2ed;
    border-radius: 10px;
    text-align: center;
}

.tb-select-label {
    display: block;
    margin-bottom: 9px;
    font-weight: 700;
    font-size: 13px;
}

.tb-select-line {
    display: flex;
    align-items: center;
    gap: 12px;
    max-width: 480px;
}

.tb-select-line select {
    flex: 1;
    width: 100%;
    padding: 12px;
    background: #fff;
    border: 1px solid #cbd7e5;
    border-radius: 9px;
    font-size: 13px;
}

.tb-select-help {
    display: block;
    margin-top: 10px;
    color: #72849a;
    font-size: 12px;
}

.tb-dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    min-width: 10px;
    border-radius: 50%;
    background: #a0a9b7;
}

.tb-dot.online {
    background: #23b875;
}

.tb-dot.offline {
    background: #e35761;
}

.tb-dot.pending {
    background: #e8ad43;
}

.tb-status {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    font-weight: 700;
}

#admInternoMensajes {
    height: 380px;
}

#admInternoMensajes .mensaje,
#internoEmpleadoMensajes .mensaje {
    max-width: 76%;
    margin: 9px 24% 9px 0;
    background: white;
}

#admInternoMensajes .mensaje.empleado,
#internoEmpleadoMensajes .mensaje.empleado {
    margin: 9px 0 9px 24%;
    background: #e6f1ff;
    border-color: #c2dcff;
}

.tb-footer {
    margin-top: 23px;
    color: #8594a7;
    font-size: 11px;
}

@media(max-width: 1120px) {
    #adminPanel.tb-ui .estadisticas {
        grid-template-columns: 1fr;
    }
}

@media(max-width: 760px) {
    #adminPanel.tb-ui {
        grid-template-columns: 1fr;
    }

    .tb-sidebar {
        position: relative;
        height: auto;
    }

    .tb-nav {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .tb-main {
        padding: 16px;
    }

    .tb-stat-tiles {
        grid-template-columns: 1fr;
    }
}
</style>
"""


# ==========================================
# JAVASCRIPT - SIN DESMONTAR EL DOM ORIGINAL
# ==========================================

SCRIPT_TABLER = r"""
<script>
"use strict";

(function () {
  const el = id => document.getElementById(id);

  let vista = "resumen";
  let filtroCaso = "pendiente";
  let filtroAlerta = "todas";
  let alertas = [];
  let personalActivo = [];

  let ultimaAlerta = null;
  let cargandoExtras = false;
  let huellaSelector = "";

  const nombres = {
    resumen: "Resumen",
    casos: "Casos",
    empleados: "Empleados",
    interno: "Chat interno",
    notificaciones: "Notificaciones",
    auditoria: "Auditoría"
  };

  const paths = {
    resumen:
      '<rect x="3" y="3" width="7" height="9" rx="1"/>' +
      '<rect x="14" y="3" width="7" height="5" rx="1"/>' +
      '<rect x="14" y="12" width="7" height="9" rx="1"/>' +
      '<rect x="3" y="16" width="7" height="5" rx="1"/>',

    casos:
      '<rect x="3" y="5" width="18" height="15" rx="2"/>' +
      '<path d="M3 9h18M9 5V3h6v2M9 14h6"/>',

    empleados:
      '<circle cx="9" cy="7" r="4"/>' +
      '<path d="M2 21v-2a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v2' +
      'M17 4a4 4 0 0 1 0 7.8M22 21v-2a4 4 0 0 0-3-3.8"/>',

    interno:
      '<path d="M21 11.5a8.5 8.5 0 0 1-12.3 7.6L3 21l1.9-5.7' +
      'A8.5 8.5 0 1 1 21 11.5z"/>',

    notificaciones:
      '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/>' +
      '<path d="M10 21h4"/>',

    auditoria:
      '<circle cx="12" cy="12" r="9"/>' +
      '<path d="M12 7v5l3 2"/>'
  };

  const nuevo = (tag, clase="", texto) => {
    const nodo = document.createElement(tag);
    if (clase) nodo.className = clase;
    if (texto !== undefined) nodo.textContent = texto;
    return nodo;
  };

  function icono(tipo) {
    const svg = document.createElementNS(
      "http://www.w3.org/2000/svg", "svg"
    );

    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.8");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");

    svg.classList.add("tb-icon");

    // Los SVG son constantes locales, no contenido del usuario.
    svg.innerHTML = paths[tipo] || "";

    return svg;
  }

  let panel;
  let estadisticas;
  let contenido;
  let empleados;
  let derecha;
  let nodosDerecha = [];
  let chatSeccion;

  // ========================================
  // MONTAJE SEGURO
  // ========================================

  function montar() {
    panel = el("adminPanel");

    if (!panel) return false;

    estadisticas = panel.querySelector(".estadisticas");
    contenido = panel.querySelector(".contenido");

    if (!estadisticas || !contenido) {
      console.error("J&P: faltan estadísticas o contenido.");
      return false;
    }

    empleados = contenido.children[0];
    derecha = contenido.children[1];

    if (!empleados || !derecha) {
      console.error("J&P: faltan secciones originales.");
      return false;
    }

    const tarjetas = Array.from(
      estadisticas.querySelectorAll(".estadistica")
    );

    if (tarjetas.length !== 6) {
      console.error("J&P: se esperaban seis indicadores.");
      return false;
    }

    nodosDerecha = Array.from(derecha.children);

    chatSeccion = nodosDerecha.find(nodo =>
      nodo.querySelector &&
      nodo.querySelector("#admInternoMensajes")
    );

    const auditoriaIndice = nodosDerecha.findIndex(nodo =>
      nodo.tagName === "H2" &&
      nodo.textContent.includes("Historial de actividad")
    );

    const resueltosIndice = nodosDerecha.findIndex(nodo =>
      nodo.tagName === "H2" &&
      nodo.textContent.includes("Historial de casos resueltos")
    );

    const chatIndice = nodosDerecha.indexOf(chatSeccion);

    if (
      !chatSeccion ||
      auditoriaIndice < 0 ||
      resueltosIndice < 0 ||
      chatIndice < 0
    ) {
      console.error("J&P: estructura del panel no compatible.");
      return false;
    }

    // Clasificar nodos sin sacarlos del contenedor.
    nodosDerecha.forEach((nodo, indice) => {
      let seccion = "casos";

      if (nodo === chatSeccion) {
        seccion = "interno";
      } else if (indice >= auditoriaIndice) {
        seccion = "auditoria";
      }

      nodo.dataset.tbArea = seccion;

      if (seccion === "casos") {
        if (nodo.id === "admVisor") {
          nodo.dataset.tbCaso = "visor";
        } else {
          nodo.dataset.tbCaso = (
            indice >= resueltosIndice
              ? "resueltos"
              : "abiertos"
          );
        }
      }
    });

    // Construir la barra lateral.
    const sidebar = nuevo("aside", "tb-sidebar");
    const marca = nuevo("div", "tb-brand", "J&P");

    marca.appendChild(
      nuevo("small", "", "Centro de administración")
    );

    sidebar.appendChild(marca);

    const nav = nuevo("nav", "tb-nav");
    nav.setAttribute("aria-label", "Menú administrador");

    for (const [clave, etiqueta] of Object.entries(nombres)) {
      const boton = nuevo("button");
      boton.type = "button";
      boton.dataset.ir = clave;
      boton.appendChild(icono(clave));
      boton.appendChild(nuevo("span", "", etiqueta));
      boton.addEventListener("click", () => ir(clave));
      nav.appendChild(boton);
    }

    sidebar.appendChild(nav);

    // Construir encabezado sin eliminar el anterior aún.
    const main = nuevo("div", "tb-main");
    const top = nuevo("div", "tb-top");
    const textos = nuevo("div");

    textos.appendChild(
      nuevo("h1", "", "Centro de administración")
    );

    const actualizacion = el("admActualizado");
    const subtitulo = nuevo("p", "tb-subtitle");
    subtitulo.appendChild(actualizacion);
    textos.appendChild(subtitulo);

    const acciones = nuevo("div", "tb-actions");

    const campana = nuevo("button", "tb-bell");
    campana.type = "button";
    campana.title = "Notificaciones";
    campana.setAttribute(
      "aria-label", "Abrir notificaciones"
    );

    campana.appendChild(icono("notificaciones"));

    const contador = nuevo("span", "tb-count", "0");
    contador.id = "tbContador";
    contador.hidden = true;
    campana.appendChild(contador);

    campana.addEventListener("click", () => {
      ir("notificaciones");
    });

    const usuario = nuevo("div", "tb-user");
    usuario.appendChild(
      nuevo("div", "tb-avatar", "JP")
    );

    const nombreUsuario = nuevo(
      "span", "", "Administrador"
    );
    nombreUsuario.id = "tbNombreAdmin";
    usuario.appendChild(nombreUsuario);

    const salir = nuevo("button", "secundario", "Salir");
    salir.type = "button";
    salir.addEventListener("click", () => {
      el("salir").click();
    });

    acciones.append(campana, usuario, salir);
    top.append(textos, acciones);

    // Preparar el resto de controles antes de montar.
    const overview = nuevo("div", "tb-overview");
    overview.id = "tbOverview";

    overview.appendChild(
      nuevo("h2", "", "Actividad del sistema")
    );

    const preview = nuevo(
      "p", "", "Consultando notificaciones..."
    );
    preview.id = "tbVistaPrevia";
    overview.appendChild(preview);

    const controlesCasos = nuevo("div", "tb-filtros");
    controlesCasos.id = "tbFiltrosCasos";

    for (const [clave, nombre] of [
      ["pendiente", "Pendientes"],
      ["en_atencion", "En atención"],
      ["resuelta", "Resueltos"]
    ]) {
      const boton = nuevo("button", "", nombre);
      boton.type = "button";
      boton.dataset.filtroCaso = clave;
      boton.addEventListener("click", () => {
        filtroCaso = clave;
        aplicarFiltroCasos();
      });
      controlesCasos.appendChild(boton);
    }

    // Insertar el selector dentro del chat existente.
    const selector = nuevo("div", "tb-selector");
    const label = nuevo(
      "label", "tb-select-label", "Seleccionar empleado"
    );
    label.htmlFor = "tbEmpleadoSelect";

    const linea = nuevo("div", "tb-select-line");

    const indicador = nuevo("span", "tb-dot");
    indicador.id = "tbEstadoEmpleado";

    const select = nuevo("select");
    select.id = "tbEmpleadoSelect";
    select.appendChild(
      new Option("Selecciona un empleado", "")
    );

    select.addEventListener("change", () => {
      seleccionarEmpleado(select.value);
    });

    linea.append(indicador, select);

    selector.append(
      label,
      linea,
      nuevo(
        "small",
        "tb-select-help",
        "Empleados con cuenta activa. " +
        "El estado se actualiza automáticamente."
      )
    );

    const avisos = nuevo("section", "tb-notif-view");
    avisos.id = "tbNotificaciones";
    avisos.hidden = true;

    avisos.appendChild(
      nuevo("h2", "tb-view-title", "Notificaciones")
    );

    const filtrosAlertas = nuevo("div", "tb-filtros");

    for (const [clave, nombre] of [
      ["todas", "Todas"],
      ["sin_leer", "Sin leer"],
      ["casos", "Casos"],
      ["empleados", "Empleados"],
      ["chat", "Mensajes"],
      ["seguridad", "Seguridad"]
    ]) {
      const boton = nuevo("button", "", nombre);
      boton.type = "button";
      boton.dataset.filtroAlerta = clave;
      boton.addEventListener("click", () => {
        filtroAlerta = clave;
        pintarAlertas();
      });
      filtrosAlertas.appendChild(boton);
    }

    avisos.appendChild(filtrosAlertas);

    const marcar = nuevo(
      "button", "secundario", "Marcar todas como leídas"
    );

    marcar.type = "button";
    marcar.addEventListener("click", () => {
      marcarLeidas(null);
    });

    avisos.appendChild(marcar);

    const lista = nuevo("div", "tb-alertas");
    lista.id = "tbListaAlertas";
    avisos.appendChild(lista);

    // Construir grupos de estadísticas.
    function grupo(titulo, elementos) {
      const contenedor = nuevo("section", "tb-metrics");
      contenedor.appendChild(nuevo("h2", "", titulo));

      const grid = nuevo("div", "tb-stat-tiles");

      elementos.forEach(elemento => {
        grid.appendChild(elemento);
      });

      contenedor.appendChild(grid);
      return contenedor;
    }

    const originales = Array.from(panel.children);

    try {
      const grupoEquipo = grupo(
        "Resumen del equipo",
        tarjetas.slice(0, 3)
      );

      const grupoCasos = grupo(
        "Resumen de casos",
        tarjetas.slice(3, 6)
      );

      estadisticas.replaceChildren(
        grupoEquipo, grupoCasos
      );

      // Reubicar solamente el contenedor principal
      // completo, no cada sección original.
      main.appendChild(top);

      originales.forEach(nodo => {
        main.appendChild(nodo);
      });

      main.appendChild(overview);
      main.appendChild(avisos);

      main.appendChild(
        nuevo(
          "div",
          "tb-footer",
          "J&P · Demostración local · Sin WhatsApp real"
        )
      );

      panel.replaceChildren(sidebar, main);

      // Añadir controles a sus secciones ya montadas.
      derecha.insertBefore(
        controlesCasos,
        derecha.firstChild
      );

      chatSeccion.insertBefore(
        selector,
        chatSeccion.children[2] || null
      );

      el("admInternoTexto").disabled = true;
      el("admInternoEnviar").disabled = true;

      panel.classList.add("tb-ui");

      // Botón de chat desde la lista de empleados.
      el("admEmpleados").addEventListener("click", evento => {
        const boton = evento.target.closest("button");

        if (
          boton &&
          boton.textContent.trim() === "Mensaje interno"
        ) {
          ir("interno");

          // El manejador original establece el empleado.
          queueMicrotask(() => {
            actualizarSeleccionado();
          });
        }
      });

      ir("resumen");
      return true;

    } catch (error) {
      console.error("J&P: error construyendo panel", error);

      // Recuperar el panel original si el montaje falla.
      estadisticas.replaceChildren(...tarjetas);
      panel.replaceChildren(...originales);
      panel.classList.remove("tb-ui");

      return false;
    }
  }

  // ========================================
  // NAVEGACION SIN MOVER CONTENIDOS
  // ========================================

  function ir(nombre) {
    vista = nombre;

    const resumen = nombre === "resumen";
    const empleadosVisible = nombre === "empleados";

    estadisticas.hidden = !resumen;
    empleados.hidden = !empleadosVisible;

    const mostrarDerecha = [
      "casos", "interno", "auditoria"
    ].includes(nombre);

    derecha.hidden = !mostrarDerecha;

    const overview = el("tbOverview");
    const avisos = el("tbNotificaciones");
    const controles = el("tbFiltrosCasos");

    overview.hidden = !resumen;
    avisos.hidden = nombre !== "notificaciones";
    controles.hidden = nombre !== "casos";

    nodosDerecha.forEach(nodo => {
      nodo.classList.toggle(
        "tb-part-hide",
        nodo.dataset.tbArea !== nombre
      );
    });

    document.querySelectorAll(
      ".tb-nav button"
    ).forEach(boton => {
      const activo = boton.dataset.ir === nombre;
      boton.classList.toggle("activo", activo);

      if (activo) {
        boton.setAttribute("aria-current", "page");
      } else {
        boton.removeAttribute("aria-current");
      }
    });

    if (nombre === "casos") {
      aplicarFiltroCasos();
    }

    if (nombre === "notificaciones") {
      pintarAlertas();
    }
  }

  // ========================================
  // FILTROS DE CASOS
  // ========================================

  function aplicarFiltroCasos() {
    document.querySelectorAll(
      "[data-filtro-caso]"
    ).forEach(boton => {
      boton.classList.toggle(
        "activo",
        boton.dataset.filtroCaso === filtroCaso
      );
    });

    nodosDerecha.forEach(nodo => {
      const tipo = nodo.dataset.tbCaso;

      if (!tipo || tipo === "visor") return;

      nodo.classList.toggle(
        "tb-case-hide",
        tipo === "resueltos"
          ? filtroCaso !== "resuelta"
          : filtroCaso === "resuelta"
      );
    });

    const lista = el("admCasos");

    Array.from(lista.children).forEach(fila => {
      const titulo = fila.querySelector("strong");
      const texto = titulo ? titulo.textContent : "";

      if (texto.startsWith("Sin casos")) {
        fila.hidden = false;
        return;
      }

      fila.hidden = !texto.includes(
        "· " + filtroCaso
      );
    });
  }

  // ========================================
  // SELECTOR DINAMICO DEL CHAT INTERNO
  // ========================================

  function actualizarSeleccionado() {
    const select = el("tbEmpleadoSelect");
    const indicador = el("tbEstadoEmpleado");

    const empleado = personalActivo.find(
      e => e.usuario === adminChatSeleccionado
    );

    const disponible = Boolean(empleado);

    if (disponible) {
      select.value = empleado.usuario;
    } else {
      select.value = "";
    }

    indicador.className = "tb-dot";

    if (empleado) {
      indicador.classList.add(
        empleado.conectado ? "online" : "offline"
      );
    }

    el("admInternoTexto").disabled = !disponible;
    el("admInternoEnviar").disabled = !disponible;
  }

  function seleccionarEmpleado(usuario) {
    const empleado = personalActivo.find(
      e => e.usuario === usuario
    );

    if (!empleado) {
      adminChatSeleccionado = null;
      actualizarSeleccionado();
      return;
    }

    const cambio = adminChatSeleccionado !== usuario;
    adminChatSeleccionado = usuario;

    if (cambio) {
      const chat = el("admInternoMensajes");
      chat.replaceChildren();
      delete chat.dataset.huella;
    }

    actualizarSeleccionado();

    actualizarChatAdmin().catch(error => {
      aviso(error.message, "error");
    });
  }

  function actualizarSelector(personal) {
    personalActivo = personal.filter(e =>
      e.rol === "empleado" &&
      e.estado_cuenta === "activa"
    ).sort((a, b) =>
      a.nombre.localeCompare(b.nombre, "es")
    );

    const disponibles = new Set(
      personalActivo.map(e => e.usuario)
    );

    if (
      adminChatSeleccionado &&
      !disponibles.has(adminChatSeleccionado)
    ) {
      adminChatSeleccionado = null;

      const chat = el("admInternoMensajes");
      chat.replaceChildren();
      delete chat.dataset.huella;

      el("admInternoDestino").textContent =
        "Selecciona un empleado.";
    }

    const firma = JSON.stringify(
      personalActivo.map(e => [
        e.usuario, e.nombre, e.conectado
      ])
    );

    const select = el("tbEmpleadoSelect");

    if (firma !== huellaSelector) {
      huellaSelector = firma;
      select.replaceChildren();

      select.appendChild(
        new Option(
          personalActivo.length
            ? "Selecciona un empleado"
            : "No hay empleados activos",
          ""
        )
      );

      for (const e of personalActivo) {
        const estado = e.conectado
          ? "🟢 Conectado"
          : "🔴 Desconectado";

        select.appendChild(
          new Option(
            e.nombre + " — " + estado,
            e.usuario
          )
        );
      }
    }

    actualizarSeleccionado();
  }

  // ========================================
  // ESTADOS DE EMPLEADOS
  // ========================================

  function pintarEstados() {
    const filas = el("admEmpleados").querySelectorAll(
      ".caso"
    );

    filas.forEach(fila => {
      const detalle = Array.from(fila.children).find(
        nodo =>
          nodo.tagName === "DIV" &&
          !nodo.classList.contains("acciones")
      );

      if (!detalle) return;

      const texto = detalle.textContent;
      let clase = "pending";

      if (texto === "Conectado") {
        clase = "online";
      } else if (
        texto === "Activo · desconectado" ||
        texto === "desactivada"
      ) {
        clase = "offline";
      }

      const estado = nuevo("span", "tb-status");
      estado.appendChild(
        nuevo("span", "tb-dot " + clase)
      );
      estado.appendChild(
        nuevo("span", "", texto)
      );

      detalle.replaceChildren(estado);
    });
  }

  // ========================================
  // NOTIFICACIONES
  // ========================================

  function pintarAlertas() {
    document.querySelectorAll(
      "[data-filtro-alerta]"
    ).forEach(boton => {
      boton.classList.toggle(
        "activo",
        boton.dataset.filtroAlerta === filtroAlerta
      );
    });

    const lista = el("tbListaAlertas");
    lista.replaceChildren();

    const filtradas = alertas.filter(n => {
      if (filtroAlerta === "todas") return true;
      if (filtroAlerta === "sin_leer") return !n.leida;
      return n.tipo === filtroAlerta;
    });

    for (const n of filtradas) {
      const boton = nuevo(
        "button",
        "tb-alerta" + (!n.leida ? " nueva" : "")
      );

      boton.type = "button";
      boton.appendChild(
        nuevo("strong", "", n.titulo)
      );
      boton.appendChild(
        nuevo("span", "", n.detalle)
      );
      boton.appendChild(
        nuevo(
          "small",
          "",
          new Date(n.fecha * 1000).toLocaleString("es-PE")
        )
      );

      boton.addEventListener("click", async () => {
        if (!n.leida) {
          await marcarLeidas(n.id);
        }

        if (n.destino === "interno") {
          ir("interno");

          if (n.empleado) {
            seleccionarEmpleado(n.empleado);
          }

        } else if (n.destino === "casos") {
          filtroCaso = n.titulo === "Caso resuelto"
            ? "resuelta"
            : n.titulo === "Caso asignado"
              ? "en_atencion"
              : "pendiente";

          ir("casos");

          if (n.caso_id) {
            abrirCasoAdmin(n.caso_id).catch(() => {});
          }

        } else {
          ir(
            n.destino in nombres
              ? n.destino
              : "notificaciones"
          );
        }
      });

      lista.appendChild(boton);
    }

    if (!filtradas.length) {
      lista.appendChild(
        nuevo(
          "div", "tb-empty",
          "No hay notificaciones en esta categoría."
        )
      );
    }
  }

  async function marcarLeidas(id) {
    try {
      await peticion(
        "/api/admin/notificaciones/leer",
        "POST",
        id === null ? {} : {id}
      );

      await cargarAlertas();

    } catch (error) {
      aviso(error.message, "error");
    }
  }

  async function cargarAlertas() {
    if (el("adminPanel").hidden) return;

    try {
      const datos = await peticion(
        "/api/admin/notificaciones"
      );

      alertas = datos.notificaciones;

      const mayor = alertas.length
        ? alertas[0].id
        : 0;

      if (
        ultimaAlerta !== null &&
        mayor > ultimaAlerta
      ) {
        aviso("Tienes nuevas notificaciones.");
      }

      ultimaAlerta = mayor;

      const contador = el("tbContador");
      contador.textContent = datos.sin_leer > 99
        ? "99+"
        : String(datos.sin_leer);

      contador.hidden = datos.sin_leer === 0;

      el("tbVistaPrevia").textContent =
        datos.sin_leer
          ? "Tienes " + datos.sin_leer +
            " notificación(es) sin leer."
          : "No tienes notificaciones pendientes.";

      if (vista === "notificaciones") {
        pintarAlertas();
      }

    } catch (error) {
      if (error.estado === 401) {
        desconectarVista("La sesión venció.");
      } else {
        console.error(
          "J&P: error cargando notificaciones",
          error
        );
      }
    }
  }

  // ========================================
  // BURBUJAS DEL CHAT INTERNO
  // ========================================

  crearMensajeInterno = function(destino, mensaje) {
    const propio =
      mensaje.remitente_usuario === identidadEsperada;

    const bloque = nuevo(
      "div",
      "mensaje" + (propio ? " empleado" : "")
    );

    const fecha = new Date(
      mensaje.fecha * 1000
    ).toLocaleString("es-PE");

    bloque.appendChild(
      nuevo(
        "small",
        "",
        (
          mensaje.remitente_usuario === "administrador"
            ? "Administrador"
            : "Empleado"
        ) + " · " + fecha
      )
    );

    bloque.appendChild(
      nuevo("div", "", mensaje.texto)
    );

    destino.appendChild(bloque);
  };

  // ========================================
  // INICIALIZAR Y CONECTAR CON EL ORIGINAL
  // ========================================

  if (!montar()) {
    console.error(
      "J&P: se conservó la interfaz original."
    );
    return;
  }

  const cargarOriginal = window.cargarAdministracion;

  window.cargarAdministracion = async function() {
    await cargarOriginal();

    if (
      el("adminPanel").hidden ||
      cargandoExtras
    ) return;

    cargandoExtras = true;

    try {
      const resultado = await peticion(
        "/api/admin/personal"
      );

      pintarEstados();
      aplicarFiltroCasos();
      actualizarSelector(resultado.personal);
      await cargarAlertas();

    } catch (error) {
      console.error(
        "J&P: error actualizando el administrador",
        error
      );
    } finally {
      cargandoExtras = false;
    }
  };

  const cuentaOriginal = window.mostrarCuenta;

  window.mostrarCuenta = async function(datos) {
    await cuentaOriginal(datos);

    if (datos.rol === "administrador") {
      el("tbNombreAdmin").textContent =
        datos.empleado_nombre || "Administrador";

      ir("resumen");
    }
  };

})();
</script>
"""


# ==========================================
# CONSTRUIR HTML
# ==========================================

def construir_html_tabler():
    pagina = HTML_ORIGINAL()

    if not isinstance(pagina, bytes):
        pagina = pagina.encode("utf-8")

    contenido = (
        ESTILO_TABLER + SCRIPT_TABLER
    ).encode("utf-8")

    if pagina.count(b"</body>") != 1:
        raise RuntimeError(
            "Cambió la estructura HTML del panel original."
        )

    return pagina.replace(
        b"</body>",
        contenido + b"</body>",
        1,
    )


# ==========================================
# ARRANCAR PANEL
# ==========================================

def iniciar_panel_tabler(
    derivacion,
    gestion,
    seguridad,
    clave_inicial_admin,
):
    global SEGURIDAD, DERIVACION

    SEGURIDAD = seguridad
    DERIVACION = derivacion

    preparar_notificaciones(seguridad)

    return INICIAR_ORIGINAL(
        derivacion,
        gestion,
        seguridad,
        clave_inicial_admin,
    )


def principal():
    base.construir_html = construir_html_tabler
    base.iniciar_panel = iniciar_panel_tabler
    base.ThreadingHTTPServer = ServidorTabler

    print()
    print("====================================")
    print(" J&P - ADMINISTRADOR TABLER V2")
    print("====================================")
    print("Panel: http://127.0.0.1:8766")
    print("Demostración local")
    print("Archivos originales sin modificar")
    print()

    base.principal()


if __name__ == "__main__":
    principal()
