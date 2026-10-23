"""Panel web de empleados J&P: DEMOSTRACION LOCAL, SIN ENVIO A WHATSAPP.

Se ejecuta en 127.0.0.1:8765 y usa copias temporales de los modulos
empresariales. No escribe en datos/ ni requiere iniciar la IA.
No publicar en internet: la autenticacion de demostracion no es apta
para produccion.
"""

import json
import secrets
import shutil
import sys
import tempfile
import threading
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PROYECTO = Path(__file__).resolve().parent
PUERTO = 8765
CUENTAS = {
    "empleado_1": {"id": "empleado_demo_1", "nombre": "Empleado 1"},
    "empleado_2": {"id": "empleado_demo_2", "nombre": "Empleado 2"},
}
MODULOS = (
    "derivacion.py",
    "gestion_empleados.py",
    "sesiones_empleados.py",
    "normalizador.py",
)

CONFIG_FICTICIA = '''
UTC_OFFSET_HORAS = -5
MENSAJE_ATENCION_FINALIZADA = "Atencion finalizada"
MENSAJE_ATENCION_INICIADA = "Atencion iniciada"

def buscar_empleado(numero):
    empleados = {
        "empleado_1": "empleado_demo_1",
        "empleado_2": "empleado_demo_2",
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

HTML = r'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>J&P | Centro de atención</title>
<style>
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:#f3f6fa;color:#172335;font:14px Arial,sans-serif}
header{background:#12253e;color:white;padding:18px 24px;display:flex;align-items:center;justify-content:space-between}
h1{margin:0;font-size:21px}h2{font-size:17px;margin:0 0 12px}
small{color:#738196}header small{color:#c4d1e0}
button{border:0;background:#1864c9;color:white;padding:10px 14px;border-radius:8px;cursor:pointer;font-weight:bold}
button:disabled{opacity:.45;cursor:default}
button.secundario{background:#eef2f8;color:#234}button.peligro{background:#b42b3b}
button:focus-visible,textarea:focus-visible,input:focus-visible{outline:3px solid #89bbff;outline-offset:2px}
input,textarea,select{width:100%;padding:11px;border:1px solid #cbd5e1;border-radius:8px;font:inherit}
textarea{min-height:77px;resize:vertical;padding-right:60px}
.panel{background:white;border:1px solid #e2e7ef;border-radius:12px;padding:17px}
#login{max-width:370px;margin:55px auto}#login input{margin:8px 0 14px}
#app{max-width:1250px;margin:auto;padding:20px}
.estadisticas{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-bottom:17px}
.estadistica strong{display:block;font-size:29px;margin-top:8px}
.contenido{display:grid;grid-template-columns:340px minmax(0,1fr);gap:16px}
.caso{display:block;width:100%;padding:12px;border:1px solid #e4e9f0;border-radius:9px;margin-top:9px;background:white;color:#172335;text-align:left;font-weight:normal}
.caso.bloqueado{border-style:dashed;background:#f6f7fa;color:#57677c}.caso.bloqueado:hover{background:#eff1f5}
.caso:hover{background:#f1f6ff}.caso.activo{border-color:#1864c9;background:#edf5ff}
.caso strong{display:block;margin-bottom:5px}.estado{font-size:12px;color:#47627d;margin-top:5px}
.mensajes{height:310px;overflow-y:auto;background:#f7f9fc;padding:12px;border-radius:8px;margin:15px 0}
.mensaje{background:white;border:1px solid #dce5ef;border-radius:9px;padding:10px;margin:9px 0;white-space:pre-wrap;overflow-wrap:anywhere}
.mensaje.empleado{margin-left:12%;border-color:#bed6ff;background:#ecf4ff}
.mensaje small{display:block;margin-bottom:5px}.acciones{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.editor{position:relative}.editor .enviar-icono{position:absolute;right:10px;bottom:13px;width:38px;height:38px;display:flex;align-items:center;justify-content:center;font-size:20px;padding:0}
.ayuda-teclado{display:block;margin-top:5px;color:#65768a;font-size:12px}
.aviso{margin-top:13px;padding:12px;background:#fff4dd;border-radius:8px;color:#7e5605}
#estadoSistema{margin:8px 0 15px;color:#47627d}
.notificacion{position:fixed;right:20px;bottom:20px;z-index:500;max-width:380px;width:calc(100% - 40px);padding:14px 17px;border-radius:10px;background:#176447;color:white;box-shadow:0 6px 24px #0002;line-height:1.5}
.notificacion.error{background:#a52d3b}
/* Dialogo centrado: siempre visible, independientemente del scroll */
.superposicion{position:fixed;inset:0;z-index:1000;background:rgba(12,26,46,.72);display:flex;align-items:center;justify-content:center;padding:18px}
.dialogo{width:min(100%,440px);background:white;border-radius:15px;padding:26px;box-shadow:0 20px 70px #0004}
.dialogo h2{color:#9c2835;margin-bottom:12px}.dialogo p{line-height:1.65}
.dialogo .acciones{justify-content:flex-end;margin-top:22px}
@media(max-width:760px){.estadisticas{grid-template-columns:repeat(2,1fr)}.contenido{grid-template-columns:1fr}header{padding:14px}.dialogo{padding:21px}}
</style>
</head>
<body>
<header>
  <div><h1>J&P | Centro de atención</h1><small>Demostración local · datos ficticios</small></div>
  <div class="acciones" style="align-items:center;margin:0"><span id="usuarioActual">Sin sesión</span><button id="salir" type="button" class="secundario" hidden>Cerrar sesión</button></div>
</header>
<section id="login" class="panel">
  <h2>Acceso de demostración</h2>
  <p>Elige un empleado ficticio. Cada cuenta tiene contraseña propia.</p>
  <label for="empleadoLogin">Cuenta de demostración</label>
  <select id="empleadoLogin"><option value="empleado_1">Empleado 1</option><option value="empleado_2">Empleado 2</option></select>
  <p>Introduce la contraseña mostrada en la consola.</p>
  <input id="clave" type="password" autocomplete="off" placeholder="Contraseña">
  <button id="entrar" type="button">Entrar al panel</button>
  <p id="errorLogin" role="alert"></p>
</section>
<main id="app" hidden>
  <div id="estadoSistema" role="status">Actualizando...</div>
  <div class="estadisticas">
    <div class="panel estadistica"><small>Pendientes</small><strong id="pendientes">0</strong></div>
    <div class="panel estadistica"><small>En atención</small><strong id="atencion">0</strong></div>
    <div class="panel estadistica"><small>Mis casos</small><strong id="mios">0</strong></div>
    <div class="panel estadistica"><small>Por responder</small><strong id="responder">0</strong></div>
    <div class="panel estadistica"><small>Atendidos por otros</small><strong id="otros">0</strong></div>
  </div>
  <div class="contenido">
    <section class="panel">
      <h2>Bandeja de casos</h2>
      <small>Puedes ver qué casos están ocupados, sin acceso a su conversación.</small>
      <div id="listaCasos"></div>
      <div class="acciones">
        <button id="crearDemo" class="secundario" type="button">Simular nuevo cliente</button>
        <button id="actualizar" class="secundario" type="button">Actualizar</button>
      </div>
    </section>
    <section class="panel">
      <h2 id="tituloCaso">Selecciona un caso</h2>
      <div id="datosCaso"></div>
      <div id="mensajes" class="mensajes" aria-live="off"></div>
      <div class="editor">
        <textarea id="textoRespuesta" placeholder="Escribe tu respuesta al cliente..." aria-label="Respuesta al cliente" disabled></textarea>
        <button id="enviarIcono" class="enviar-icono" type="button" title="Enviar mensaje" aria-label="Enviar mensaje" disabled>➤</button>
      </div>
      <span class="ayuda-teclado">Enter para enviar · Shift + Enter para nueva línea. La flecha sirve para pantallas táctiles.</span>
      <div class="acciones">
        <button id="tomar" type="button" disabled>Tomar caso</button>
        <button id="simular" class="secundario" type="button" disabled>Simular mensaje del cliente</button>
        <button id="cerrar" class="peligro" type="button" disabled>Cerrar caso</button>
      </div>
      <div class="aviso">Los mensajes se guardan solo en datos ficticios. Esta versión NO envía respuestas a WhatsApp.</div>
    </section>
  </div>
</main>
<div id="notificacion" class="notificacion" role="status" aria-live="polite" hidden></div>
<!-- Confirmacion verdaderamente centrada, no debajo del historial -->
<div id="superposicionCierre" class="superposicion" hidden>
  <section class="dialogo" role="dialog" aria-modal="true" aria-labelledby="tituloCierre" aria-describedby="detalleCierre">
    <h2 id="tituloCierre">¿Cerrar este caso?</h2>
    <p id="detalleCierre"></p>
    <p>El caso dejará de aparecer en la bandeja de abiertos, pero conservará su historial en los casos resueltos.</p>
    <div class="acciones">
      <button id="cancelarCierre" class="secundario" type="button">Cancelar</button>
      <button id="confirmarCierre" class="peligro" type="button">Sí, cerrar caso</button>
    </div>
  </section>
</div>
<script>
"use strict";
let csrf = "";
let casoSeleccionado = null;
let casos = [];
let ultimoHistorial = "";
let temporizadorAviso = null;
let actualizando = false;
let operando = false;
let cierrePendiente = null;
let vistaSecuencia = 0;
const borradores = new Map();
const elemento = id => document.getElementById(id);

function aviso(mensaje, tipo="correcto") {
    const nodo = elemento("notificacion");
    nodo.textContent = mensaje;
    nodo.className = "notificacion " + tipo;
    nodo.hidden = false;
    if (temporizadorAviso !== null) clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(() => { nodo.hidden = true; }, tipo === "error" ? 6500 : 3200);
}

async function peticion(ruta, metodo="GET", datos=null) {
    const opciones = {method:metodo, credentials:"same-origin", headers:{"Accept":"application/json"}};
    if (metodo === "POST") {
        opciones.headers["Content-Type"] = "application/json";
        opciones.headers["X-CSRF-Token"] = csrf;
        opciones.body = JSON.stringify(datos || {});
    }
    const respuesta = await fetch(ruta, opciones);
    let resultado;
    try { resultado = await respuesta.json(); }
    catch (error) { throw new Error("El servidor devolvió una respuesta inválida."); }
    if (!respuesta.ok) {
        const error = new Error(resultado.error || "Error de operación");
        error.estado = respuesta.status;
        throw error;
    }
    return resultado;
}

function agregarTexto(contenedor, etiqueta, texto, clase="") {
    const nodo = document.createElement(etiqueta);
    nodo.textContent = texto;
    if (clase) nodo.className = clase;
    contenedor.appendChild(nodo);
    return nodo;
}

function botones(desactivar, pendiente=false) {
    elemento("tomar").disabled = desactivar || !pendiente;
    elemento("simular").disabled = desactivar;
    elemento("cerrar").disabled = desactivar || pendiente;
    elemento("textoRespuesta").disabled = desactivar || pendiente;
    elemento("enviarIcono").disabled = desactivar || pendiente;
}

function cerrarDialogo() {
    cierrePendiente = null;
    elemento("superposicionCierre").hidden = true;
    elemento("confirmarCierre").disabled = false;
    elemento("cancelarCierre").disabled = false;
}

function limpiarVistaCaso() {
    vistaSecuencia++;
    casoSeleccionado = null;
    ultimoHistorial = "";
    elemento("tituloCaso").textContent = "Selecciona un caso";
    elemento("datosCaso").textContent = "";
    elemento("mensajes").replaceChildren();
    elemento("textoRespuesta").value = "";
    botones(true);
    cerrarDialogo();
    dibujarBandeja();
}

function dibujarBandeja() {
    const lista = elemento("listaCasos");
    const scroll = lista.scrollTop;
    lista.replaceChildren();
    for (const caso of casos) {
        const tarjeta = document.createElement("button");
        tarjeta.type = "button";
        tarjeta.className = "caso" + (casoSeleccionado === caso.id ? " activo" : "") + (caso.ajeno ? " bloqueado" : "");
        agregarTexto(tarjeta,"strong",caso.codigo);
        agregarTexto(tarjeta,"div",caso.resumen);
        agregarTexto(tarjeta,"div",caso.ajeno ? "🔒 En atención por " + caso.empleado_nombre : (caso.estado === "pendiente" ? "Pendiente de asignación" : "En atención: tú"),"estado");
        tarjeta.addEventListener("click", () => abrirCaso(caso.id));
        lista.appendChild(tarjeta);
    }
    if (!casos.length) agregarTexto(lista,"p","No hay casos disponibles.");
    lista.scrollTop = scroll;
}

async function abrirCaso(id) {
    if (cierrePendiente !== null) return;
    const cambio = casoSeleccionado !== id;
    if (cambio && casoSeleccionado !== null) {
        borradores.set(casoSeleccionado, elemento("textoRespuesta").value);
    }
    casoSeleccionado = id;
    const secuencia = ++vistaSecuencia;
    if (cambio) {
        ultimoHistorial = "";
        elemento("textoRespuesta").value = borradores.get(id) || "";
    }
    // Los casos ajenos solo muestran un estado publico de ocupacion.
    // La API tambien impide leerlos o escribirlos aunque alteren el navegador.
    const referencia = casos.find(caso => caso.id === id);
    if (referencia && referencia.ajeno) {
        if (casoSeleccionado !== id || secuencia !== vistaSecuencia) return;
        elemento("tituloCaso").textContent = referencia.codigo + " · Ocupado";
        elemento("datosCaso").textContent = "Este caso está siendo atendido por " + referencia.empleado_nombre + ".";
        elemento("mensajes").replaceChildren();
        agregarTexto(elemento("mensajes"), "p", "🔒 Conversación privada. No puedes consultar, tomar, responder ni cerrar un caso asignado a otro empleado.");
        elemento("textoRespuesta").value = "";
        botones(true);
        dibujarBandeja();
        return;
    }
    try {
        const caso = await peticion("/api/caso?id=" + encodeURIComponent(id));
        if (casoSeleccionado !== id || secuencia !== vistaSecuencia) return;
        elemento("tituloCaso").textContent = caso.codigo;
        elemento("datosCaso").textContent = "Estado: " + caso.estado + " | Cliente ficticio: " + caso.usuario_id;
        const huella = JSON.stringify(caso.mensajes);
        if (cambio || huella !== ultimoHistorial) {
            ultimoHistorial = huella;
            const chat = elemento("mensajes");
            const alFinal = chat.scrollTop + chat.clientHeight >= chat.scrollHeight - 50;
            chat.replaceChildren();
            for (const mensaje of caso.mensajes) {
                const burbuja = document.createElement("div");
                burbuja.className = "mensaje" + (mensaje.origen === "empleado" ? " empleado" : "");
                agregarTexto(burbuja,"small",mensaje.origen + " · " + mensaje.fecha);
                agregarTexto(burbuja,"div",mensaje.texto);
                chat.appendChild(burbuja);
            }
            if (!caso.mensajes.length) agregarTexto(chat,"p","Toma este caso para consultar su conversación.");
            if (cambio || alFinal) chat.scrollTop = chat.scrollHeight;
        }
        botones(false, caso.estado === "pendiente");
        dibujarBandeja();
    } catch (error) {
        if (casoSeleccionado !== id || secuencia !== vistaSecuencia) return;
        limpiarVistaCaso();
        aviso("No se pudo abrir el caso: " + error.message,"error");
    }
}

async function actualizar() {
    if (actualizando || operando) return;
    actualizando = true;
    try {
        const datos = await peticion("/api/estado");
        csrf = datos.csrf;
        casos = datos.casos;
        elemento("pendientes").textContent = datos.pendientes;
        elemento("atencion").textContent = datos.en_atencion;
        elemento("mios").textContent = datos.mis_casos;
        elemento("responder").textContent = datos.por_responder;
        elemento("otros").textContent = datos.otros;
        elemento("usuarioActual").textContent = datos.empleado_nombre;
        elemento("estadoSistema").textContent = "Panel local conectado · actualiza cada 5 segundos";
        if (casoSeleccionado !== null) {
            const existe = casos.some(caso => caso.id === casoSeleccionado);
            if (!existe) limpiarVistaCaso();
            else await abrirCaso(casoSeleccionado);
        }
        dibujarBandeja();
    } catch (error) {
        elemento("estadoSistema").textContent = "No se pudo actualizar el panel.";
        if (error.estado === 401) {
            csrf = "";
            limpiarVistaCaso();
            elemento("app").hidden = true;
            elemento("login").hidden = false;
            elemento("usuarioActual").textContent = "Sin sesión";
            elemento("salir").hidden = true;
            casos = []; borradores.clear();
            aviso("La sesión caducó. Inicia sesión de nuevo.","error");
        } else aviso("Error de conexión: " + error.message,"error");
    } finally { actualizando = false; }
}

async function entrar() {
    try {
        const datos = await peticion("/api/login","POST",{usuario:elemento("empleadoLogin").value,clave:elemento("clave").value});
        csrf = datos.csrf;
        elemento("login").hidden = true;
        elemento("app").hidden = false;
        elemento("usuarioActual").textContent = datos.empleado_nombre;
        elemento("salir").hidden = false;
        elemento("clave").value = "";
        await actualizar();
        aviso("Sesión iniciada.");
    } catch (error) { elemento("errorLogin").textContent = error.message; }
}

async function accion(ruta, datos, textoExito) {
    if (operando) return false;
    operando = true;
    let correcto = false;
    try {
        const resultado = await peticion(ruta,"POST",datos);
        correcto = true;
        aviso(textoExito || resultado.mensaje);
    } catch (error) { aviso(error.message,"error"); }
    finally {
        operando = false;
        await actualizar();
    }
    return correcto;
}

async function enviarRespuesta() {
    if (casoSeleccionado === null || operando || cierrePendiente !== null) return;
    const id = casoSeleccionado;
    const editor = elemento("textoRespuesta");
    const texto = editor.value.trim();
    if (!texto) return;
    editor.disabled = true;
    const correcto = await accion("/api/responder",{id,mensaje:texto},"Respuesta registrada en la demostración.");
    if (correcto) {
        borradores.delete(id);
        if (casoSeleccionado === id) editor.value = "";
    }
    if (casoSeleccionado === id) editor.disabled = false;
    editor.focus();
}

// ENTER envia, SHIFT+ENTER agrega una nueva linea.
elemento("textoRespuesta").addEventListener("keydown", evento => {
    if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
        evento.preventDefault();
        enviarRespuesta();
    }
});
elemento("textoRespuesta").addEventListener("input", () => {
    if (casoSeleccionado !== null) borradores.set(casoSeleccionado,elemento("textoRespuesta").value);
});
elemento("enviarIcono").addEventListener("click", enviarRespuesta);
elemento("entrar").addEventListener("click",entrar);
elemento("salir").addEventListener("click",async () => {
    try {
        await peticion("/api/logout", "POST", {});
        csrf = ""; casos = []; borradores.clear(); limpiarVistaCaso();
        elemento("app").hidden = true;
        elemento("login").hidden = false;
        elemento("salir").hidden = true;
        elemento("usuarioActual").textContent = "Sin sesión";
        aviso("Sesión cerrada. Puedes entrar con otro empleado.");
    } catch(error) { aviso(error.message, "error"); }
});
elemento("clave").addEventListener("keydown", e => {if(e.key === "Enter") entrar();});
elemento("actualizar").addEventListener("click",actualizar);
elemento("crearDemo").addEventListener("click",() => accion("/api/demo/nuevo",{},"Nuevo caso ficticio creado."));
elemento("tomar").addEventListener("click",() => {
    if (casoSeleccionado !== null) accion("/api/tomar",{id:casoSeleccionado},"Caso asignado correctamente.");
});
elemento("simular").addEventListener("click",() => {
    if (casoSeleccionado !== null) accion("/api/demo/mensaje",{id:casoSeleccionado},"Mensaje ficticio recibido.");
});

// Dialogo de cierre EN EL CENTRO, visible en cualquier posicion de la pagina.
elemento("cerrar").addEventListener("click",() => {
    if (casoSeleccionado === null || operando) return;
    cierrePendiente = casoSeleccionado;
    const caso = casos.find(item => item.id === cierrePendiente);
    elemento("detalleCierre").textContent = "Vas a cerrar " + (caso ? caso.codigo : "este caso") + ".";
    elemento("superposicionCierre").hidden = false;
    elemento("cancelarCierre").focus();
});
elemento("cancelarCierre").addEventListener("click",cerrarDialogo);
elemento("superposicionCierre").addEventListener("click",e => {
    if (e.target === elemento("superposicionCierre") && !operando) cerrarDialogo();
});
document.addEventListener("keydown",e => {
    if (e.key === "Escape" && cierrePendiente !== null && !operando) cerrarDialogo();
    // Mantener el teclado dentro del dialogo mientras esta abierto.
    if (e.key === "Tab" && cierrePendiente !== null) {
        const cancelar = elemento("cancelarCierre"), confirmar = elemento("confirmarCierre");
        if (e.shiftKey && document.activeElement === cancelar) {e.preventDefault();confirmar.focus();}
        else if (!e.shiftKey && document.activeElement === confirmar) {e.preventDefault();cancelar.focus();}
    }
});
elemento("confirmarCierre").addEventListener("click",async () => {
    if (cierrePendiente === null || operando) return;
    const id = cierrePendiente;
    operando = true;
    elemento("confirmarCierre").disabled = true;
    elemento("cancelarCierre").disabled = true;
    try {
        const respuesta = await peticion("/api/cerrar","POST",{id});
        borradores.delete(id);
        limpiarVistaCaso();
        aviso(respuesta.mensaje);
    } catch (error) { aviso("No se pudo cerrar: " + error.message,"error"); }
    finally {
        operando = false;
        elemento("confirmarCierre").disabled = false;
        elemento("cancelarCierre").disabled = false;
        await actualizar();
    }
});
setInterval(() => {if (!elemento("app").hidden && cierrePendiente === null) actualizar();},5000);
</script>
</body>
</html>
'''


def preparar_entorno(base):
    """Copiar solo modulos en un entorno aislado con datos inventados."""
    for nombre in MODULOS:
        origen = PROYECTO / nombre
        if not origen.is_file():
            raise FileNotFoundError(f"No se encontro {nombre}")
        shutil.copy2(origen, base / nombre)

    (base / "config.py").write_text(CONFIG_FICTICIA, encoding="utf-8")
    (base / "config_sistema.py").write_text(
        CONFIG_SISTEMA_FICTICIA, encoding="utf-8"
    )
    datos = base / "datos"
    datos.mkdir()
    for nombre in ("consultas_pendientes.json", "consultas_resueltas.json"):
        (datos / nombre).write_text("[]", encoding="utf-8")


def cargar_modulos_aislados(base):
    sys.path.insert(0, str(base))
    import derivacion
    import gestion_empleados
    import sesiones_empleados

    comprobaciones = {
        "derivacion.py": derivacion,
        "gestion_empleados.py": gestion_empleados,
        "sesiones_empleados.py": sesiones_empleados,
    }
    for nombre, modulo in comprobaciones.items():
        if Path(modulo.__file__).resolve() != (base / nombre).resolve():
            raise RuntimeError(f"Modulo no aislado: {nombre}")
    if Path(derivacion.RUTA_DATOS).resolve() != (base / "datos").resolve():
        raise RuntimeError("Ruta de datos fuera de la carpeta temporal.")
    return derivacion, gestion_empleados


def crear_casos_ficticios(derivacion, gestion):
    """Dos casos pendientes y dos ya atendidos por empleados distintos."""
    derivacion.registrar_consulta(
        "Necesito ayuda con una impresora.",
        "soporte_tecnico", usuario_id="cliente_demo_1",
    )
    segundo = derivacion.registrar_consulta(
        "Mi computadora presenta un problema.",
        "soporte_tecnico", usuario_id="cliente_demo_2",
    )
    gestion.procesar_comando_empleado(
        f"tomar {segundo['id']}", "empleado_1"
    )
    derivacion.agregar_mensaje_usuario(
        "cliente_demo_2", "¿Me pueden ayudar a revisarla?"
    )
    tercero = derivacion.registrar_consulta(
        "Solicito informacion sobre mantenimiento.",
        "consulta_servicio", usuario_id="cliente_demo_3",
    )
    gestion.procesar_comando_empleado(
        f"tomar {tercero['id']}", "empleado_2"
    )
    gestion.responder_caso(
        tercero["id"], "empleado_demo_2",
        "Claro, indiquenos que equipo necesita revisar.",
    )
    derivacion.registrar_consulta(
        "Solicito atencion para un equipo nuevo.",
        "consulta_general", usuario_id="cliente_demo_4",
    )


def iniciar_panel(derivacion, gestion):
    """Solo desarrollo local: sin HTTPS publico ni Meta WhatsApp."""
    claves = {numero: secrets.token_urlsafe(15) for numero in CUENTAS}
    sesiones = {}
    bloqueo_sesiones = threading.RLock()
    bloqueo_comandos = threading.RLock()

    class Manejador(BaseHTTPRequestHandler):

        def log_message(self, formato, *argumentos):
            return

        def cabeceras_seguras(self):
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")

        def responder_json(self, estado, datos, cookie=None):
            contenido = json.dumps(datos, ensure_ascii=False).encode("utf-8")
            self.send_response(estado)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(contenido)))
            self.cabeceras_seguras()
            if cookie is not None:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(contenido)

        def sesion_actual(self):
            cookies = SimpleCookie()
            try:
                cookies.load(self.headers.get("Cookie", ""))
            except CookieError:
                return None
            token = cookies.get("panel_sesion")
            if token is None:
                return None
            with bloqueo_sesiones:
                sesion = sesiones.get(token.value)
                if sesion and sesion["vence"] < time.time():
                    sesiones.pop(token.value, None)
                    return None
                return sesion

        def leer_datos(self):
            try:
                longitud = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise ValueError("Longitud de solicitud no valida.") from error
            if longitud < 0 or longitud > 8192:
                raise ValueError("Solicitud demasiado grande.")
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                raise ValueError("Se requiere contenido JSON.")
            datos = json.loads(self.rfile.read(longitud).decode("utf-8"))
            if not isinstance(datos, dict):
                raise TypeError("Formato JSON incorrecto.")
            return datos

        def obtener_caso(self, identificador):
            try:
                identificador = int(identificador)
            except (ValueError, TypeError) as error:
                raise ValueError("Identificador invalido.") from error
            caso = derivacion.obtener_consulta_pendiente(identificador)
            if caso is None:
                raise ValueError("El caso no existe o esta cerrado.")
            return caso

        def estado_panel(self, sesion):
            consultas = derivacion.listar_consultas_pendientes()
            pendientes = [c for c in consultas if c.get("estado") == "pendiente"]
            atendidas = [c for c in consultas if c.get("estado") == "en_atencion"]
            mias = [
                c for c in atendidas
                if c.get("empleado_id") == sesion["empleado_id"]
            ]
            otros = [
                c for c in atendidas
                if c.get("empleado_id") != sesion["empleado_id"]
            ]
            por_responder = [
                c for c in mias
                if c.get("mensajes")
                and c["mensajes"][-1].get("origen") == "usuario"
            ]
            nombres = {datos["id"]: datos["nombre"] for datos in CUENTAS.values()}
            casos = []
            for caso in consultas:
                ajeno = (
                    caso.get("estado") == "en_atencion"
                    and caso.get("empleado_id") != sesion["empleado_id"]
                )
                casos.append({
                    "id": caso["id"],
                    "codigo": derivacion.obtener_codigo_caso(caso),
                    "estado": caso["estado"],
                    "ajeno": ajeno,
                    "empleado_nombre": nombres.get(caso.get("empleado_id"), "otro empleado") if ajeno else "",
                    # Solo metadatos de ocupacion para los casos de otros.
                    "resumen": (
                        "Conversación privada de otro empleado"
                        if ajeno else caso.get("resumen", caso.get("pregunta_inicial", ""))
                    ),
                })
            casos.sort(key=lambda c: c["id"])
            return {
                "csrf": sesion["csrf"],
                "empleado_nombre": sesion["nombre"],
                "pendientes": len(pendientes),
                "en_atencion": len(atendidas),
                "mis_casos": len(mias),
                "por_responder": len(por_responder),
                "otros": len(otros),
                "casos": casos,
            }

        def do_GET(self):
            ruta = urlparse(self.path)
            if ruta.path == "/":
                contenido = HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(contenido)))
                self.cabeceras_seguras()
                self.end_headers()
                self.wfile.write(contenido)
                return
            sesion = self.sesion_actual()
            if sesion is None:
                self.responder_json(401, {"error": "Inicia sesion."})
                return
            if ruta.path == "/api/estado":
                self.responder_json(200, self.estado_panel(sesion))
                return
            if ruta.path == "/api/caso":
                try:
                    identificador = parse_qs(ruta.query).get("id", [None])[0]
                    caso = self.obtener_caso(identificador)
                    es_mio = (
                        caso.get("estado") == "en_atencion"
                        and caso.get("empleado_id") == sesion["empleado_id"]
                    )
                    if caso.get("estado") == "en_atencion" and not es_mio:
                        raise PermissionError("Caso asignado a otro empleado. Acceso denegado.")
                    # Caso pendiente: permitir ver su estado, NO datos ni historial del cliente.
                    self.responder_json(200, {
                        "id": caso["id"],
                        "codigo": derivacion.obtener_codigo_caso(caso),
                        "estado": caso["estado"],
                        "usuario_id": caso["usuario_id"] if es_mio else "No asignado",
                        "mensajes": caso.get("mensajes", []) if es_mio else [],
                    })
                except PermissionError as error:
                    self.responder_json(403, {"error": str(error)})
                except ValueError as error:
                    self.responder_json(400, {"error": str(error)})
                return
            self.responder_json(404, {"error": "Ruta desconocida."})

        def do_POST(self):
            try:
                datos = self.leer_datos()
            except (ValueError, TypeError, UnicodeError) as error:
                self.responder_json(400, {"error": str(error)})
                return
            if self.path == "/api/login":
                usuario = datos.get("usuario", "")
                if not isinstance(usuario, str) or usuario not in CUENTAS:
                    self.responder_json(401, {"error": "Credenciales incorrectas."})
                    return
                recibida = datos.get("clave", "")
                if not isinstance(recibida, str) or not secrets.compare_digest(recibida, claves[usuario]):
                    self.responder_json(401, {"error": "Credenciales incorrectas."})
                    return
                token = secrets.token_urlsafe(32)
                csrf = secrets.token_urlsafe(24)
                cuenta = CUENTAS[usuario]
                with bloqueo_sesiones:
                    sesiones[token] = {
                        "csrf": csrf,
                        "vence": time.time() + 7200,
                        "numero": usuario,
                        "empleado_id": cuenta["id"],
                        "nombre": cuenta["nombre"],
                    }
                self.responder_json(200, {
                    "csrf": csrf, "empleado_nombre": cuenta["nombre"]
                }, cookie=f"panel_sesion={token}; HttpOnly; SameSite=Strict; Path=/")
                return
            sesion = self.sesion_actual()
            if sesion is None:
                self.responder_json(401, {"error": "Sesion no autorizada."})
                return
            if not secrets.compare_digest(self.headers.get("X-CSRF-Token", ""), sesion["csrf"]):
                self.responder_json(403, {"error": "Token CSRF invalido."})
                return
            if self.path == "/api/logout":
                cookies = SimpleCookie()
                try:
                    cookies.load(self.headers.get("Cookie", ""))
                except CookieError:
                    cookies = SimpleCookie()
                token = cookies.get("panel_sesion")
                if token is not None:
                    with bloqueo_sesiones:
                        sesiones.pop(token.value, None)
                self.responder_json(200, {"mensaje": "Sesion cerrada."},
                    cookie="panel_sesion=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/")
                return
            try:
                resultado = self.procesar_accion(self.path, datos, sesion)
                self.responder_json(200, resultado)
            except PermissionError as error:
                self.responder_json(403, {"error": str(error)})
            except (ValueError, TypeError) as error:
                self.responder_json(400, {"error": str(error)})

        def procesar_accion(self, ruta, datos, sesion):
            with bloqueo_comandos:
                if ruta == "/api/demo/nuevo":
                    usuario = "cliente_demo_" + secrets.token_hex(5)
                    derivacion.registrar_consulta(
                        "Necesito ayuda con un equipo.",
                        "soporte_tecnico", usuario_id=usuario,
                    )
                    return {"mensaje": "Caso ficticio creado."}

                caso = self.obtener_caso(datos.get("id"))
                identificador = caso["id"]
                empleado_id = sesion["empleado_id"]
                if ruta == "/api/tomar":
                    if caso.get("estado") != "pendiente":
                        raise PermissionError("Este caso ya esta asignado. No puedes tomarlo.")
                    resultado = gestion.procesar_comando_empleado(
                        f"tomar {identificador}", sesion["numero"]
                    )
                    actualizado = derivacion.obtener_consulta_pendiente(identificador)
                    if (
                        actualizado is None
                        or actualizado.get("estado") != "en_atencion"
                        or actualizado.get("empleado_id") != empleado_id
                    ):
                        raise ValueError(resultado["mensaje_empleado"])
                    return {"mensaje": "Caso asignado correctamente a " + sesion["nombre"] + "."}

                if ruta == "/api/demo/mensaje":
                    if caso.get("estado") == "en_atencion" and caso.get("empleado_id") != empleado_id:
                        raise PermissionError("No puedes modificar un caso de otro empleado.")
                    if not str(caso["usuario_id"]).startswith("cliente_demo_"):
                        raise PermissionError("Solo se permiten clientes ficticios.")
                    derivacion.agregar_mensaje_usuario(
                        caso["usuario_id"], "Tengo otra consulta sobre mi problema."
                    )
                    return {"mensaje": "Mensaje ficticio recibido."}

                if caso.get("estado") != "en_atencion" or caso.get("empleado_id") != empleado_id:
                    raise PermissionError("Este caso no esta asignado a ti.")

                if ruta == "/api/responder":
                    mensaje = datos.get("mensaje", "")
                    if not isinstance(mensaje, str):
                        raise TypeError("El mensaje debe ser texto.")
                    mensaje = mensaje.strip()
                    if not mensaje or len(mensaje) > 1000:
                        raise ValueError("Escribe entre 1 y 1000 caracteres.")
                    resultado = gestion.responder_caso(identificador, empleado_id, mensaje)
                    if not resultado.get("enviar_usuario"):
                        raise ValueError(resultado["mensaje_empleado"])
                    return {"mensaje": "Respuesta registrada. No enviada a WhatsApp."}

                if ruta == "/api/cerrar":
                    preparacion = gestion.procesar_comando_empleado(
                        f"cerrar {identificador}", sesion["numero"]
                    )
                    if "confirmar" not in preparacion["mensaje_empleado"].lower():
                        raise ValueError(preparacion["mensaje_empleado"])
                    cierre = gestion.procesar_comando_empleado("si", sesion["numero"])
                    if not cierre.get("enviar_usuario"):
                        raise ValueError(cierre["mensaje_empleado"])
                    return {"mensaje": "Caso cerrado. Su historial se conservo como resuelto."}

                raise ValueError("Accion no disponible.")

    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    print("\n=== PANEL J&P - DEMO MULTIEMPLEADO ===")
    print("Direccion: http://127.0.0.1:8765")
    for numero, cuenta in CUENTAS.items():
        print(f"Cuenta: {numero} ({cuenta['nombre']}) | Clave temporal: {claves[numero]}")
    print("Datos: carpeta temporal aislada. WhatsApp: SIN ENVIO REAL")
    print("Cerrar: Ctrl + C\n")
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()


def principal():
    with tempfile.TemporaryDirectory(prefix="jyp_panel_aislado_") as temporal:
        base = Path(temporal)
        preparar_entorno(base)
        derivacion, gestion = cargar_modulos_aislados(base)
        crear_casos_ficticios(derivacion, gestion)
        iniciar_panel(derivacion, gestion)


if __name__ == "__main__":
    principal()
