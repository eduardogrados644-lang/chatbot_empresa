
"""J&P - Panel de empleados estilo Chatwoot.

Extiende panel_admin_tablerv2.py sin modificarlo.

Incluye:
- Bandeja de casos con filtros.
- Conversacion principal ampliada.
- Panel lateral de detalles.
- Chat interno con administrador.
- Notificaciones de permisos.
- Historial de casos propios resueltos.
- Accesos de manager y auditoria autorizada.

Demostracion local. No envia mensajes a WhatsApp.

Ejecutar:
    python panel_empleado_chatwoot.py
"""

from urllib.parse import parse_qs, urlparse

import panel_admin_tablerv2 as admin

HTML_ADMIN = admin.construir_html_tabler
SERVIDOR_ADMIN = admin.ServidorTabler


# ==========================================
# HISTORIAL PRIVADO DEL EMPLEADO
# ==========================================

class ServidorEmpleado(SERVIDOR_ADMIN):

    def __init__(self, direccion, manejador_original):

        class ManejadorHistorial(manejador_original):

            def do_GET(self):
                ruta = urlparse(self.path)

                if ruta.path not in (
                    "/api/empleado/historial",
                    "/api/empleado/historial/caso",
                ):
                    return super().do_GET()

                try:
                    _, cuenta, _ = self.sesion()
                    self.solo_empleado(cuenta)

                    derivacion = admin.DERIVACION

                    resueltos = derivacion.cargar_lista(
                        derivacion.RUTA_RESUELTAS
                    )

                    # Nunca enviar historiales ajenos.
                    propios = [
                        caso
                        for caso in resueltos
                        if caso.get("empleado_id")
                        == cuenta["usuario"]
                        and caso.get("estado") == "resuelta"
                    ]

                    if ruta.path == "/api/empleado/historial":
                        propios.sort(
                            key=lambda caso: caso["id"],
                            reverse=True,
                        )

                        datos = {
                            "casos": [
                                {
                                    "id": caso["id"],
                                    "codigo": (
                                        derivacion.obtener_codigo_caso(caso)
                                    ),
                                    "resumen": caso.get("resumen", ""),
                                    "fecha": caso.get(
                                        "fecha_resolucion", ""
                                    ),
                                }
                                for caso in propios[:100]
                            ]
                        }

                        self.enviar(200, datos)
                        return

                    identificador = parse_qs(
                        ruta.query
                    ).get("id", [None])[0]

                    try:
                        identificador = int(identificador)

                    except (TypeError, ValueError) as error:
                        raise ValueError(
                            "Identificador de caso inválido."
                        ) from error

                    caso = next(
                        (
                            item
                            for item in propios
                            if item["id"] == identificador
                        ),
                        None,
                    )

                    if caso is None:
                        raise admin.base.PermisoDenegado(
                            "No tienes acceso a ese historial."
                        )

                    self.enviar(200, {
                        "id": caso["id"],
                        "codigo": derivacion.obtener_codigo_caso(caso),
                        "estado": "resuelta",
                        "resumen": caso.get("resumen", ""),
                        "fecha": caso.get("fecha_resolucion", ""),
                        "mensajes": caso.get("mensajes", []),
                    })

                except (
                    admin.base.AccesoDenegado,
                    admin.base.TokenInvalido,
                ):
                    self.enviar(
                        401,
                        {"error": "Inicia sesión nuevamente."},
                    )

                except admin.base.PermisoDenegado as error:
                    self.enviar(403, {"error": str(error)})

                except (TypeError, ValueError) as error:
                    self.enviar(400, {"error": str(error)})

        super().__init__(direccion, ManejadorHistorial)


# ==========================================
# CSS DEL EMPLEADO
# ==========================================

ESTILO_EMPLEADO = r"""
<style>
body:has(#app.emp-ready:not([hidden])) > header {
    display: none !important;
}

#app.emp-ready {
    width: 100%;
    max-width: none;
    min-height: 100vh;
    margin: 0;
    padding: 0;
    background: #f3f6fb;
    color: #24344b;
}

.emp-shell {
    display: grid;
    grid-template-columns: 225px minmax(0,1fr);
    min-height: 100vh;
}

.emp-sidebar {
    position: sticky;
    top: 0;
    height: 100vh;
    overflow-y: auto;
    padding: 23px 13px;
    background: #17283f;
    color: #d1deec;
}

.emp-brand {
    padding: 3px 12px 27px;
    color: white;
    font-size: 24px;
    font-weight: 800;
}

.emp-brand small {
    display: block;
    color: #a9b9ce;
    font-size: 11px;
    font-weight: 400;
    margin-top: 5px;
}

.emp-navigation {
    display: grid;
    gap: 5px;
}

.emp-navigation button {
    display: flex;
    align-items: center;
    gap: 11px;
    width: 100%;
    padding: 12px 13px;
    background: transparent;
    color: #c8d6e8;
    border: none;
    border-radius: 9px;
    font-size: 13px;
    font-weight: 600;
    text-align: left;
}

.emp-navigation button:hover {
    background: #2a4261;
    color: white;
}

.emp-navigation button.activo {
    background: #315b88;
    color: white;
}

.emp-icon {
    width: 19px;
    height: 19px;
    flex: 0 0 19px;
}

.emp-main {
    display: flex;
    flex-direction: column;
    min-width: 0;
    width: 100%;
    padding: 0 23px 22px;
}

.emp-header {
    min-height: 82px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    border-bottom: 1px solid #e0e7f0;
    margin-bottom: 18px;
}

.emp-header h1 {
    color: #23364e;
    margin: 0;
    font-size: 21px;
}

.emp-header p {
    margin: 5px 0 0;
    color: #74849a;
    font-size: 12px;
}

.emp-actions {
    display: flex;
    align-items: center;
    gap: 10px;
}

.emp-bell {
    position: relative;
    display: grid;
    place-items: center;
    height: 42px;
    width: 42px;
    background: white;
    color: #344964;
    border: 1px solid #dce5f0;
    border-radius: 10px;
}

.emp-badge {
    position: absolute;
    top: -5px;
    right: -5px;
    min-width: 19px;
    padding: 3px 5px;
    background: #e13d56;
    color: white;
    font-size: 10px;
    border-radius: 20px;
}

.emp-identity {
    display: flex;
    align-items: center;
    gap: 9px;
    background: white;
    border: 1px solid #dce5ef;
    border-radius: 10px;
    padding: 8px 11px;
    font-size: 12px;
    font-weight: 700;
}

.emp-avatar {
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: 9px;
    background: #e5f0ff;
    color: #2064b8;
    font-weight: 800;
}

.emp-view {
    width: 100%;
    min-width: 0;
}

.emp-view[hidden] {
    display: none !important;
}

.emp-heading {
    font-size: 18px;
    color: #21354f;
    margin: 0 0 15px;
}

.emp-card {
    background: white;
    border: 1px solid #e0e7ef;
    border-radius: 12px;
    padding: 20px;
}

.emp-overview #estadoSistema {
    color: #55708a;
    font-size: 12px;
}

.emp-overview .estadisticas {
    display: grid;
    grid-template-columns: repeat(5,minmax(0,1fr));
    gap: 12px;
    margin: 0 0 20px;
}

.emp-overview .estadistica {
    background: white;
    border-color: #e1e7f1;
}

.emp-overview .estadistica strong {
    color: #203b61;
    font-size: 27px;
}

.emp-helper {
    color: #6b7c93;
    font-size: 13px;
    line-height: 1.7;
}

.emp-case-grid {
    display: grid;
    grid-template-columns:
        minmax(240px, 300px)
        minmax(0, 1fr)
        minmax(205px, 250px);
    gap: 12px;
    align-items: stretch;
    height: calc(100vh - 159px);
    min-height: 590px;
}

.emp-case-grid > .panel,
.emp-case-grid > .emp-card {
    min-width: 0;
    min-height: 0;
    border-radius: 12px;
}

#empCaseLeft {
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

#empCaseLeft #listaCasos {
    min-height: 100px;
    flex: 1;
    overflow-y: auto;
    padding-right: 3px;
}

#empCaseLeft .caso {
    font-weight: normal;
    overflow-wrap: anywhere;
}

#empCaseLeft .caso.activo {
    border-color: #3c83d5;
    background: #eaf3ff;
}

#empCaseLeft > .acciones {
    flex-shrink: 0;
}

#empCaseConversation {
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

#empCaseConversation #tituloCaso {
    flex-shrink: 0;
    overflow-wrap: anywhere;
}

#empCaseConversation #datosCaso {
    flex-shrink: 0;
    font-size: 12px;
    color: #64758c;
}

#empCaseConversation #mensajes {
    flex: 1;
    min-height: 130px;
    height: auto;
    overflow-y: auto;
    background: #f6f9fd;
    margin: 13px 0;
    padding: 14px;
}

#empCaseConversation .editor {
    flex-shrink: 0;
}

#empCaseConversation > .acciones {
    flex-shrink: 0;
}

#empCaseConversation .aviso {
    flex-shrink: 0;
    font-size: 11px;
    padding: 8px;
}

#empCaseMeta {
    overflow-y: auto;
}

.emp-meta-item {
    margin: 15px 0;
    padding-bottom: 13px;
    border-bottom: 1px solid #eef1f5;
    font-size: 13px;
}

.emp-meta-item small {
    display: block;
    margin-bottom: 6px;
    color: #7a8ba0;
}

.emp-meta-item strong {
    display: block;
    overflow-wrap: anywhere;
}

.emp-filterbar {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 12px;
}

.emp-filterbar button {
    background: #edf2f8;
    color: #36506e;
    padding: 8px 11px;
    font-size: 11px;
}

.emp-filterbar button.activo {
    background: #2169c6;
    color: white;
}

.emp-scroll-view {
    max-width: 1080px;
    margin: 0 auto;
}

.emp-scroll-view > .panel {
    margin: 0 0 15px !important;
}

#internoEmpleado .mensajes {
    height: min(52vh, 470px);
    overflow-y: auto;
}

#internoEmpleado .mensaje,
#internoEmpleadoMensajes .mensaje {
    max-width: 78%;
    margin: 9px 22% 9px 0;
}

#internoEmpleadoMensajes .mensaje.empleado {
    margin: 9px 0 9px 22%;
    background: #e6f1ff;
    border-color: #c2dcff;
}

.emp-history-grid {
    display: grid;
    grid-template-columns: minmax(240px,310px) minmax(0,1fr);
    gap: 13px;
}

.emp-history-list {
    display: grid;
    align-content: start;
    gap: 8px;
    max-height: 65vh;
    overflow-y: auto;
}

.emp-history-button {
    padding: 12px;
    border: 1px solid #dfe7f1;
    background: white;
    color: #253b57;
    border-radius: 9px;
    text-align: left;
    font-weight: normal;
}

.emp-history-button strong {
    display: block;
    margin-bottom: 6px;
}

.emp-history-button small {
    display: block;
    margin-top: 7px;
}

.emp-history-button:hover {
    background: #edf5ff;
}

.emp-history-messages {
    height: 48vh;
    min-height: 250px;
    overflow-y: auto;
    background: #f6f9fd;
    border-radius: 9px;
    padding: 12px;
}

.emp-footer {
    margin-top: 20px;
    color: #8493a6;
    font-size: 11px;
}

@media (max-width: 1300px) {
    .emp-case-grid {
        grid-template-columns: 270px minmax(0,1fr);
    }

    #empCaseMeta {
        display: none;
    }
}

@media (max-width: 1000px) {
    .emp-overview .estadisticas {
        grid-template-columns: repeat(3,minmax(0,1fr));
    }

    .emp-case-grid {
        grid-template-columns: 240px minmax(0,1fr);
    }
}

@media (max-width: 760px) {
    .emp-shell {
        grid-template-columns: 1fr;
    }

    .emp-sidebar {
        position: static;
        height: auto;
    }

    .emp-navigation {
        grid-template-columns: repeat(2,1fr);
    }

    .emp-main {
        padding: 0 13px 20px;
    }

    .emp-header {
        flex-wrap: wrap;
        padding: 13px 0;
    }

    .emp-case-grid,
    .emp-history-grid {
        grid-template-columns: 1fr;
        height: auto;
    }

    #empCaseLeft {
        max-height: 380px;
    }

    #empCaseConversation {
        min-height: 580px;
    }

    .emp-overview .estadisticas {
        grid-template-columns: repeat(2,minmax(0,1fr));
    }
}
</style>
"""


# ==========================================
# JAVASCRIPT DEL EMPLEADO
# ==========================================

SCRIPT_EMPLEADO = r"""
<script>
"use strict";

(function() {

  const el = id => document.getElementById(id);
  const app = el("app");

  if (!app) return;

  let seccionActual = "bandeja";
  let filtroActual = "todos";
  let notificando = false;
  let historialCargando = false;

  const secciones = {
    resumen: "Inicio",
    bandeja: "Bandeja",
    mios: "Mis casos",
    pendientes: "Pendientes",
    interno: "Chat interno",
    historial: "Historial",
    notificaciones: "Notificaciones",
    manager: "Gestionar accesos",
    auditoria: "Auditoría"
  };

  const rutas = {
    resumen:
      '<rect x="3" y="3" width="7" height="9" rx="1"/>' +
      '<rect x="14" y="3" width="7" height="5" rx="1"/>' +
      '<rect x="14" y="12" width="7" height="9" rx="1"/>' +
      '<rect x="3" y="16" width="7" height="5" rx="1"/>',

    bandeja:
      '<rect x="3" y="5" width="18" height="15" rx="2"/>' +
      '<path d="M3 13h5l2 3h4l2-3h5"/>',

    mios:
      '<path d="M9 12l2 2 4-4"/>' +
      '<circle cx="12" cy="12" r="9"/>',

    pendientes:
      '<circle cx="12" cy="12" r="9"/>' +
      '<path d="M12 7v5l3 2"/>',

    interno:
      '<path d="M21 11a8 8 0 0 1-8 8' +
      'c-1.4 0-2.7-.3-3.9-.9L3 21l2-6' +
      'A8 8 0 1 1 21 11z"/>',

    historial:
      '<path d="M3 12a9 9 0 1 0 3-6.7"/>' +
      '<path d="M3 3v6h6M12 7v5l3 2"/>',

    notificaciones:
      '<path d="M18 8a6 6 0 0 0-12 0' +
      'c0 7-3 7-3 9h18c0-2-3-2-3-9"/>' +
      '<path d="M10 21h4"/>',

    manager:
      '<circle cx="12" cy="7" r="4"/>' +
      '<path d="M4 21v-2a8 8 0 0 1 16 0v2' +
      'M18 3v4M16 5h4"/>',

    auditoria:
      '<rect x="4" y="3" width="16" height="18" rx="2"/>' +
      '<path d="M8 8h8M8 12h8M8 16h5"/>'
  };

  function nodo(tipo, clase="", texto) {
    const elemento = document.createElement(tipo);

    if (clase) elemento.className = clase;
    if (texto !== undefined) elemento.textContent = texto;

    return elemento;
  }

  function icono(nombre) {
    const svg = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "svg"
    );

    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.8");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");

    svg.classList.add("emp-icon");
    svg.innerHTML = rutas[nombre] || "";

    return svg;
  }

  function crearVista(nombre, clase="") {
    const vista = nodo("section", "emp-view " + clase);
    vista.dataset.seccion = nombre;
    return vista;
  }

  // ========================================
  // CONSTRUIR LA DISTRIBUCION
  // ========================================

  const contenido = app.querySelector(".contenido");
  const estado = el("estadoSistema");
  const estadisticas = app.querySelector(".estadisticas");

  const listaOriginal = el("listaCasos");
  const conversacionOriginal = el("mensajes");

  const interno = el("internoEmpleado");
  const notificaciones = el("notificacionesEmpleado");
  const manager = el("managerPanel");
  const auditoria = el("auditoriaEmpleado");

  if (
    !contenido ||
    !estado ||
    !estadisticas ||
    !listaOriginal ||
    !conversacionOriginal ||
    !interno ||
    !notificaciones ||
    !manager ||
    !auditoria
  ) {
    console.error(
      "J&P: faltan elementos necesarios del panel del empleado."
    );
    return;
  }

  const izquierda = contenido.children[0];
  const derecha = contenido.children[1];

  if (!izquierda || !derecha) return;

  const shell = nodo("div", "emp-shell");
  const sidebar = nodo("aside", "emp-sidebar");

  const marca = nodo("div", "emp-brand", "J&P");
  marca.appendChild(
    nodo("small", "", "Espacio de atención")
  );

  sidebar.appendChild(marca);

  const navegacion = nodo(
    "nav",
    "emp-navigation"
  );

  navegacion.setAttribute(
    "aria-label",
    "Menú del empleado"
  );

  for (const [clave, nombre] of Object.entries(secciones)) {
    const boton = nodo("button");

    boton.type = "button";
    boton.dataset.nav = clave;

    boton.appendChild(icono(clave));
    boton.appendChild(nodo("span", "", nombre));

    boton.addEventListener("click", () => {
      ir(clave);
    });

    navegacion.appendChild(boton);
  }

  sidebar.appendChild(navegacion);

  const principal = nodo("div", "emp-main");
  const cabecera = nodo("div", "emp-header");

  const titulo = nodo("div");
  const encabezado = nodo(
    "h1",
    "",
    "Centro de atención"
  );

  encabezado.id = "empTitulo";

  titulo.appendChild(encabezado);

  const subtitulo = nodo(
    "p",
    "",
    "Gestiona tus conversaciones y casos asignados"
  );

  titulo.appendChild(subtitulo);

  const acciones = nodo("div", "emp-actions");

  const campana = nodo("button", "emp-bell");
  campana.type = "button";
  campana.setAttribute(
    "aria-label",
    "Abrir notificaciones"
  );

  campana.appendChild(icono("notificaciones"));

  const contador = nodo("span", "emp-badge", "0");
  contador.id = "empContador";
  contador.hidden = true;

  campana.appendChild(contador);
  campana.addEventListener(
    "click",
    () => ir("notificaciones")
  );

  const identidad = nodo("div", "emp-identity");
  identidad.appendChild(
    nodo("div", "emp-avatar", "JP")
  );

  const nombre = nodo("span", "", "Empleado");
  nombre.id = "empNombre";
  identidad.appendChild(nombre);

  const salir = nodo(
    "button",
    "secundario",
    "Salir"
  );

  salir.type = "button";
  salir.addEventListener("click", () => {
    el("salir").click();
  });

  acciones.append(campana, identidad, salir);
  cabecera.append(titulo, acciones);
  principal.appendChild(cabecera);

  const vistas = {};

  for (const clave of Object.keys(secciones)) {
    vistas[clave] = crearVista(
      clave,
      [
        "interno",
        "manager",
        "auditoria",
        "notificaciones"
      ].includes(clave) ? "emp-scroll-view" : ""
    );
  }

  // ========================================
  // RESUMEN
  // ========================================

  vistas.resumen.appendChild(
    nodo("h2", "emp-heading", "Resumen de tu actividad")
  );

  const resumen = nodo("div", "emp-overview");
  resumen.append(estado, estadisticas);

  const ayuda = nodo("div", "emp-card");
  ayuda.appendChild(
    nodo("h2", "", "Tu espacio de trabajo")
  );

  ayuda.appendChild(
    nodo(
      "p",
      "emp-helper",
      "Desde la bandeja puedes tomar consultas pendientes, " +
      "responder tus casos asignados y cerrar una conversación " +
      "cuando hayas terminado. Los casos de otros empleados " +
      "respetan los permisos del sistema."
    )
  );

  vistas.resumen.append(resumen, ayuda);

  // ========================================
  // BANDEJA Y CONVERSACION
  // ========================================

  izquierda.id = "empCaseLeft";
  derecha.id = "empCaseConversation";

  const filtro = nodo("div", "emp-filterbar");

  for (const [clave, nombre] of [
    ["todos", "Todos"],
    ["mios", "Mis casos"],
    ["pendientes", "Pendientes"],
    ["otros", "Otros"]
  ]) {
    const boton = nodo("button", "", nombre);

    boton.type = "button";
    boton.dataset.filtro = clave;

    boton.addEventListener("click", () => {
      filtroActual = clave;
      aplicarFiltro();
    });

    filtro.appendChild(boton);
  }

  const subtituloLista = nodo(
    "small",
    "",
    "Selecciona un caso para consultar su estado."
  );

  izquierda.insertBefore(
    filtro,
    listaOriginal
  );

  izquierda.insertBefore(
    subtituloLista,
    listaOriginal
  );

  const vacioFiltro = nodo(
    "p",
    "emp-helper",
    "No hay casos en este filtro."
  );

  vacioFiltro.id = "empSinCasos";
  vacioFiltro.hidden = true;
  izquierda.insertBefore(
    vacioFiltro,
    listaOriginal.nextSibling
  );

  const metadatos = nodo("aside", "emp-card");
  metadatos.id = "empCaseMeta";

  function itemMeta(titulo, valor) {
    const item = nodo("div", "emp-meta-item");

    item.appendChild(nodo("small", "", titulo));
    item.appendChild(nodo("strong", "", valor));

    return item;
  }

  function actualizarDetalles() {
    metadatos.replaceChildren();

    metadatos.appendChild(
      nodo("h2", "", "Detalles del caso")
    );

    const caso = casos.find(
      c => c.id === casoSeleccionado
    );

    if (!caso) {
      metadatos.appendChild(
        nodo(
          "p",
          "emp-helper",
          "Selecciona un caso para consultar sus detalles."
        )
      );
      return;
    }

    const responsable = caso.empleado_nombre ||
      (
        caso.estado === "pendiente"
          ? "Sin asignar"
          : caso.ajeno || caso.solo_lectura
            ? "Otro empleado"
            : "Tú"
      );

    metadatos.append(
      itemMeta("Código", caso.codigo),
      itemMeta(
        "Estado",
        caso.estado === "en_atencion"
          ? "En atención"
          : "Pendiente"
      ),
      itemMeta("Responsable", responsable),
      itemMeta(
        "Acceso",
        caso.ajeno
          ? "Conversación restringida"
          : caso.solo_lectura
            ? "Solo lectura"
            : "Según tus permisos"
      )
    );
  }

  const grilla = nodo("div", "emp-case-grid");
  grilla.append(izquierda, derecha, metadatos);

  const encabezadoCasos = nodo(
    "h2",
    "emp-heading",
    "Bandeja de atención"
  );

  encabezadoCasos.id = "empTituloCasos";

  vistas.bandeja.append(
    encabezadoCasos,
    grilla
  );

  // Mis casos y pendientes usan la misma bandeja.
  // No se duplican las conversaciones ni sus botones.

  // ========================================
  // CHAT INTERNO
  // ========================================

  vistas.interno.appendChild(
    nodo(
      "h2",
      "emp-heading",
      "Comunicación interna"
    )
  );

  vistas.interno.appendChild(interno);

  // ========================================
  // NOTIFICACIONES
  // ========================================

  vistas.notificaciones.appendChild(
    nodo(
      "h2",
      "emp-heading",
      "Notificaciones"
    )
  );

  vistas.notificaciones.appendChild(notificaciones);

  // ========================================
  // MANAGER Y AUDITORIA
  // ========================================

  vistas.manager.appendChild(
    nodo(
      "h2",
      "emp-heading",
      "Gestión de accesos"
    )
  );

  vistas.manager.appendChild(manager);

  vistas.auditoria.appendChild(
    nodo(
      "h2",
      "emp-heading",
      "Auditoría"
    )
  );

  vistas.auditoria.appendChild(auditoria);

  // ========================================
  // HISTORIAL DE CASOS RESUELTOS
  // ========================================

  vistas.historial.appendChild(
    nodo(
      "h2",
      "emp-heading",
      "Mis casos resueltos"
    )
  );

  const historialGrid = nodo(
    "div",
    "emp-history-grid"
  );

  const historialIzq = nodo(
    "section",
    "emp-card"
  );

  const historialDer = nodo(
    "section",
    "emp-card"
  );

  const recargar = nodo(
    "button",
    "secundario",
    "Actualizar historial"
  );

  recargar.type = "button";

  const listaHistorial = nodo(
    "div",
    "emp-history-list"
  );

  listaHistorial.id = "empListaHistorial";
  listaHistorial.style.marginTop = "14px";

  historialIzq.append(
    recargar,
    listaHistorial
  );

  const tituloHistorial = nodo(
    "h2",
    "",
    "Selecciona un caso resuelto"
  );

  const infoHistorial = nodo(
    "p",
    "emp-helper",
    "El historial es de solo lectura."
  );

  const mensajesHistorial = nodo(
    "div",
    "emp-history-messages"
  );

  historialDer.append(
    tituloHistorial,
    infoHistorial,
    mensajesHistorial
  );

  historialGrid.append(
    historialIzq,
    historialDer
  );

  vistas.historial.appendChild(historialGrid);

  async function abrirHistorico(id) {
    try {
      const resultado = await peticion(
        "/api/empleado/historial/caso?id=" +
        encodeURIComponent(id)
      );

      tituloHistorial.textContent = (
        resultado.codigo + " · Resuelto"
      );

      infoHistorial.textContent = (
        resultado.fecha || "Fecha no disponible"
      );

      mensajesHistorial.replaceChildren();

      for (const mensaje of resultado.mensajes) {
        const propio = mensaje.origen === "empleado";

        const burbuja = nodo(
          "div",
          "mensaje" + (propio ? " empleado" : "")
        );

        burbuja.appendChild(
          nodo(
            "small",
            "",
            mensaje.origen + " · " + (mensaje.fecha || "")
          )
        );

        burbuja.appendChild(
          nodo("div", "", mensaje.texto || "")
        );

        mensajesHistorial.appendChild(burbuja);
      }

      if (!resultado.mensajes.length) {
        mensajesHistorial.appendChild(
          nodo(
            "p",
            "emp-helper",
            "No hay mensajes guardados en este caso."
          )
        );
      }

    } catch (error) {
      aviso(error.message, "error");
    }
  }

  async function cargarHistorial() {
    if (
      app.hidden ||
      historialCargando
    ) return;

    historialCargando = true;

    listaHistorial.replaceChildren(
      nodo(
        "p",
        "emp-helper",
        "Cargando tus casos resueltos..."
      )
    );

    try {
      const datos = await peticion(
        "/api/empleado/historial"
      );

      listaHistorial.replaceChildren();

      for (const caso of datos.casos) {
        const boton = nodo(
          "button",
          "emp-history-button"
        );

        boton.type = "button";

        boton.appendChild(
          nodo("strong", "", caso.codigo)
        );

        boton.appendChild(
          nodo("span", "", caso.resumen)
        );

        boton.appendChild(
          nodo("small", "", caso.fecha || "")
        );

        boton.addEventListener(
          "click",
          () => abrirHistorico(caso.id)
        );

        listaHistorial.appendChild(boton);
      }

      if (!datos.casos.length) {
        listaHistorial.appendChild(
          nodo(
            "p",
            "emp-helper",
            "Todavía no tienes casos resueltos."
          )
        );
      }

    } catch (error) {
      listaHistorial.replaceChildren(
        nodo(
          "p",
          "emp-helper",
          "No se pudo cargar el historial."
        )
      );

      aviso(error.message, "error");

    } finally {
      historialCargando = false;
    }
  }

  recargar.addEventListener(
    "click",
    cargarHistorial
  );

  // ========================================
  // FINALIZAR ESTRUCTURA
  // ========================================

  for (const vista of Object.values(vistas)) {
    principal.appendChild(vista);
  }

  principal.appendChild(
    nodo(
      "div",
      "emp-footer",
      "J&P · Demostración local · Sin WhatsApp real"
    )
  );

  shell.append(sidebar, principal);

  // Los controles originales mantienen sus IDs,
  // eventos y restricciones del servidor.
  app.replaceChildren(shell);
  app.classList.add("emp-ready");

  // ========================================
  // FILTRAR BANDEJA SIN RECREAR CASOS
  // ========================================

  function aplicarFiltro() {
    const botones = Array.from(
      listaOriginal.querySelectorAll(":scope > button.caso")
    );

    let cantidadVisible = 0;

    botones.forEach((boton, indice) => {
      const caso = casos[indice];

      if (!caso) {
        boton.hidden = false;
        return;
      }

      const mio = (
        caso.estado === "en_atencion" &&
        !caso.ajeno &&
        !caso.solo_lectura
      );

      let visible = true;

      if (filtroActual === "mios") {
        visible = mio;

      } else if (filtroActual === "pendientes") {
        visible = caso.estado === "pendiente";

      } else if (filtroActual === "otros") {
        visible = Boolean(
          caso.ajeno || caso.solo_lectura
        );
      }

      boton.hidden = !visible;

      if (visible) cantidadVisible++;
    });

    vacioFiltro.hidden = (
      cantidadVisible > 0 ||
      casos.length === 0
    );

    document.querySelectorAll(
      "[data-filtro]"
    ).forEach(boton => {
      boton.classList.toggle(
        "activo",
        boton.dataset.filtro === filtroActual
      );
    });

    actualizarDetalles();
  }

  // La función original dibuja nuevamente las tarjetas
  // durante la actualización; aplicamos el filtro después.
  const observador = new MutationObserver(
    aplicarFiltro
  );

  observador.observe(
    listaOriginal,
    {childList: true}
  );

  // ========================================
  // NAVEGACION
  // ========================================

  function ir(nombre) {
    if (
      nombre === "manager" &&
      manager.hidden
    ) {
      nombre = "bandeja";
    }

    if (
      nombre === "auditoria" &&
      auditoria.hidden
    ) {
      nombre = "bandeja";
    }

    seccionActual = nombre;

    for (const [clave, vista] of Object.entries(vistas)) {
      // Mis casos y pendientes comparten vista.
      const mismoPanel = (
        ["bandeja", "mios", "pendientes"].includes(nombre) &&
        clave === "bandeja"
      );

      vista.hidden = !(
        clave === nombre ||
        mismoPanel
      );
    }

    for (const boton of navegacion.querySelectorAll("button")) {
      const activo = boton.dataset.nav === nombre;

      boton.classList.toggle("activo", activo);

      if (activo) {
        boton.setAttribute("aria-current", "page");
      } else {
        boton.removeAttribute("aria-current");
      }
    }

    encabezado.textContent = secciones[nombre];

    if (nombre === "mios") {
      filtroActual = "mios";

    } else if (nombre === "pendientes") {
      filtroActual = "pendientes";

    } else if (nombre === "bandeja") {
      filtroActual = "todos";
    }

    if (
      ["bandeja", "mios", "pendientes"].includes(nombre)
    ) {
      encabezadoCasos.textContent = secciones[nombre];
      aplicarFiltro();
    }

    if (nombre === "historial") {
      cargarHistorial();
    }

    if (nombre === "interno") {
      actualizarChatEmpleado().catch(() => {});
    }

    if (nombre === "notificaciones") {
      cargarNotificaciones().catch(() => {});
    }

    if (nombre === "manager") {
      window.cargarManager().catch(() => {});
    }

    if (nombre === "auditoria") {
      window.cargarAuditoriaEmpleado().catch(() => {});
    }
  }

  // ========================================
  // PERMISOS Y CONTADORES
  // ========================================

  function refrescarPermisos() {
    const botonManager = navegacion.querySelector(
      '[data-nav="manager"]'
    );

    const botonAuditoria = navegacion.querySelector(
      '[data-nav="auditoria"]'
    );

    botonManager.hidden = manager.hidden;
    botonAuditoria.hidden = auditoria.hidden;

    if (
      seccionActual === "manager" &&
      manager.hidden
    ) {
      ir("bandeja");
    }

    if (
      seccionActual === "auditoria" &&
      auditoria.hidden
    ) {
      ir("bandeja");
    }
  }

  async function refrescarAvisos() {
    if (app.hidden || notificando) return;

    notificando = true;

    try {
      const datos = await peticion(
        "/api/notificaciones"
      );

      contador.textContent = datos.sin_leer > 99
        ? "99+"
        : String(datos.sin_leer);

      contador.hidden = datos.sin_leer === 0;

    } catch (error) {
      if (error.estado === 401) {
        console.warn(
          "J&P: sesión no disponible."
        );
      }
    } finally {
      notificando = false;
    }
  }

  // ========================================
  // INTEGRAR INICIO DE SESION ORIGINAL
  // ========================================

  const mostrarCuentaOriginal = window.mostrarCuenta;

  window.mostrarCuenta = async function(datos) {
    await mostrarCuentaOriginal(datos);

    if (datos.rol === "empleado") {
      nombre.textContent = (
        datos.empleado_nombre || "Empleado"
      );

      ir("bandeja");
      refrescarPermisos();
      refrescarAvisos();
    }
  };

  // Si se restaura una sesión existente,
  // mantener visible la bandeja.
  if (!app.hidden) {
    nombre.textContent = (
      el("usuarioActual").textContent || "Empleado"
    );

    ir("bandeja");
  }

  setInterval(() => {
    if (app.hidden) return;

    refrescarPermisos();
    aplicarFiltro();
    refrescarAvisos();

  }, 3000);

})();
</script>
"""


# ==========================================
# CONSERVAR LA VERSION DEL ADMINISTRADOR
# ==========================================

def construir_html_empleado():
    pagina = HTML_ADMIN()

    if isinstance(pagina, str):
        pagina = pagina.encode("utf-8")

    if pagina.count(b"</body>") != 1:
        raise RuntimeError(
            "La estructura del HTML original cambió."
        )

    agregado = (
        ESTILO_EMPLEADO + SCRIPT_EMPLEADO
    ).encode("utf-8")

    return pagina.replace(
        b"</body>",
        agregado + b"</body>",
        1,
    )


def principal():
    # Conservar el administrador Tabler existente.
    # Añadir solamente la vista del empleado.
    admin.construir_html_tabler = construir_html_empleado

    # Incorporar rutas seguras de historial propio.
    admin.ServidorTabler = ServidorEmpleado

    print()
    print("========================================")
    print(" J&P - CENTRO DE ATENCION")
    print("========================================")
    print("Administrador: diseño Tabler existente")
    print("Empleado: diseño estilo Chatwoot")
    print("Historial privado y casos persistentes")
    print("http://127.0.0.1:8766")
    print("Demostración local")
    print()

    admin.principal()


if __name__ == "__main__":
    principal()
