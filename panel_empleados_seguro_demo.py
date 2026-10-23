
"""J&P: panel seguro de DEMOSTRACION LOCAL, con empleados y permisos.

Requiere, sin modificar:
    panel_empleados_demo.py
    seguridad_cuentas_demo.py

Los casos ficticios y las cuentas se guardan de forma persistente.
Los casos resueltos pueden consultarse desde el panel administrador.

Credenciales iniciales de demostracion:
    Usuario: administrador
    Contraseña: administrador

ADVERTENCIA: contraseña insegura. Uso exclusivo en 127.0.0.1.
NO publicar en internet ni conectar directamente con WhatsApp.
"""

import hashlib
import json
import secrets
import shutil
import sqlite3
import threading
import time
import unicodedata
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import panel_empleados_demo as original
from seguridad_cuentas_demo import (
    AccesoBloqueado,
    AccesoDenegado,
    PermisoDenegado,
    SeguridadCuentas,
    TokenInvalido,
)

PUERTO = 8766

PERMISOS_OPERATIVOS = (
    "atender_casos",
    "ver_mensajes_ajenos",
    "ver_auditoria",
)
PERMISOS = PERMISOS_OPERATIVOS + ("gestionar_permisos",)


def normalizar_nombre(nombre):
    """Normaliza el nombre conservando tildes y espacios internos."""
    if not isinstance(nombre, str):
        return ""
    return " ".join(
        unicodedata.normalize("NFKC", nombre).casefold().split()
    )


class SeguridadPanel(SeguridadCuentas):
    """Funciones adicionales del panel de cuentas y permisos."""

    def __init__(self, ruta):
        super().__init__(ruta)

        with self.bloqueo, self._conexion() as bd:
            bd.execute("""
                CREATE TABLE IF NOT EXISTS permisos_empleados (
                    usuario_id INTEGER PRIMARY KEY,
                    atender_casos INTEGER NOT NULL DEFAULT 1,
                    ver_mensajes_ajenos INTEGER NOT NULL DEFAULT 0,
                    ver_auditoria INTEGER NOT NULL DEFAULT 0,
                    gestionar_permisos INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
                )
            """)

            bd.execute("""
                CREATE TABLE IF NOT EXISTS mensajes_internos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    empleado_usuario TEXT NOT NULL,
                    remitente_usuario TEXT NOT NULL,
                    texto TEXT NOT NULL,
                    fecha REAL NOT NULL
                )
            """)

            bd.execute("""
                CREATE TABLE IF NOT EXISTS notificaciones_permisos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    remitente TEXT NOT NULL,
                    mensaje TEXT NOT NULL,
                    fecha REAL NOT NULL,
                    leida INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
                )
            """)

    def historial_interno(self, token, empleado=None):
        with self.bloqueo, self._conexion() as bd:
            actor = self._identificar_sesion(bd, token)

            if actor["rol"] == "administrador":
                if not isinstance(empleado, str):
                    raise ValueError("Selecciona un empleado.")

                cuenta = bd.execute(
                    "SELECT usuario, nombre, activo "
                    "FROM usuarios WHERE usuario=? AND rol='empleado'",
                    (empleado,),
                ).fetchone()

                if cuenta is None:
                    raise ValueError("Empleado no encontrado.")

                nombre = cuenta["nombre"]

            elif actor["rol"] == "empleado":
                empleado = actor["usuario"]
                nombre = actor["nombre"]

            else:
                raise PermisoDenegado("Sin acceso al chat interno.")

            filas = bd.execute("""
                SELECT remitente_usuario, texto, fecha
                FROM mensajes_internos
                WHERE empleado_usuario=?
                ORDER BY id DESC LIMIT 100
            """, (empleado,)).fetchall()

            return {
                "empleado": empleado,
                "nombre": nombre,
                "mensajes": [dict(f) for f in reversed(filas)],
            }

    def enviar_interno(self, token, empleado, mensaje):
        if not isinstance(mensaje, str) or not 1 <= len(mensaje.strip()) <= 1200:
            raise ValueError("Mensaje interno: entre 1 y 1200 caracteres.")

        with self.bloqueo, self._conexion() as bd:
            actor = self._identificar_sesion(bd, token)

            if actor["rol"] == "administrador":
                if not isinstance(empleado, str):
                    raise ValueError("Selecciona un empleado.")

                cuenta = bd.execute(
                    "SELECT id, activo FROM usuarios "
                    "WHERE usuario=? AND rol='empleado'",
                    (empleado,),
                ).fetchone()

                if cuenta is None or not cuenta["activo"]:
                    raise PermisoDenegado("El destinatario no está activo.")

            elif actor["rol"] == "empleado":
                empleado = actor["usuario"]

            else:
                raise PermisoDenegado("Sin acceso al chat interno.")

            bd.execute("""
                INSERT INTO mensajes_internos
                (empleado_usuario, remitente_usuario, texto, fecha)
                VALUES (?, ?, ?, ?)
            """, (
                empleado,
                actor["usuario"],
                mensaje.strip(),
                time.time(),
            ))

            self._registrar(
                bd, "mensaje_interno", actor["usuario"], empleado
            )

            return {
                "mensaje": "Mensaje interno registrado. No enviado al cliente."
            }

    def _permisos(self, bd, cuenta_id):
        registro = bd.execute(
            "SELECT * FROM permisos_empleados WHERE usuario_id=?",
            (cuenta_id,),
        ).fetchone()

        return {
            clave: bool(registro[clave]) if registro
            else clave == "atender_casos"
            for clave in PERMISOS
        }

    def iniciar_por_nombre(self, nombre, clave, origen="local"):
        """Permite iniciar sesion por nombre completo."""
        if not isinstance(nombre, str) or len(nombre) > 150:
            raise AccesoDenegado("Credenciales incorrectas.")

        nombre_normalizado = normalizar_nombre(nombre)

        if nombre_normalizado == "administrador":
            return self.iniciar_sesion(
                "administrador", clave, origen=origen
            )

        with self.bloqueo, self._conexion() as bd:
            filas = bd.execute(
                "SELECT usuario, nombre FROM usuarios "
                "WHERE rol='empleado' AND activo=1"
            ).fetchall()

            coincidencias = [
                fila["usuario"]
                for fila in filas
                if normalizar_nombre(fila["nombre"]) == nombre_normalizado
            ]

        usuario = coincidencias[0] if len(coincidencias) == 1 else (
            "nombre_no_registrado_"
            + hashlib.sha256(
                nombre_normalizado.encode("utf-8")
            ).hexdigest()[:24]
        )

        return self.iniciar_sesion(usuario, clave, origen=origen)

    def notificaciones_propias(self, token):
        with self.bloqueo, self._conexion() as bd:
            actor = self._identificar_sesion(bd, token)

            if actor["rol"] != "empleado":
                raise PermisoDenegado(
                    "Notificaciones exclusivas de empleados."
                )

            filas = bd.execute("""
                SELECT id, remitente, mensaje, fecha, leida
                FROM notificaciones_permisos
                WHERE usuario_id=?
                ORDER BY id DESC LIMIT 40
            """, (actor["id"],)).fetchall()

            sin_leer = bd.execute("""
                SELECT COUNT(*) AS total
                FROM notificaciones_permisos
                WHERE usuario_id=? AND leida=0
            """, (actor["id"],)).fetchone()["total"]

            return {
                "notificaciones": [dict(fila) for fila in filas],
                "sin_leer": sin_leer,
            }

    def marcar_notificaciones_leidas(self, token):
        with self.bloqueo, self._conexion() as bd:
            actor = self._identificar_sesion(bd, token)

            if actor["rol"] != "empleado":
                raise PermisoDenegado(
                    "Notificaciones exclusivas de empleados."
                )

            bd.execute(
                "UPDATE notificaciones_permisos "
                "SET leida=1 WHERE usuario_id=?",
                (actor["id"],),
            )

            return {
                "mensaje": "Notificaciones marcadas como leídas."
            }

    def permisos_propios(self, token):
        with self.bloqueo, self._conexion() as bd:
            cuenta = self._identificar_sesion(bd, token)

            if cuenta["rol"] != "empleado":
                raise PermisoDenegado("Solo para empleados.")

            return self._permisos(bd, cuenta["id"])

    def obtener_auditoria_empleado(self, token):
        with self.bloqueo, self._conexion() as bd:
            cuenta = self._identificar_sesion(bd, token)

            if (
                cuenta["rol"] != "empleado"
                or not self._permisos(bd, cuenta["id"])["ver_auditoria"]
            ):
                raise PermisoDenegado("No tienes permiso de auditoría.")

            filas = bd.execute("""
                SELECT fecha, accion, actor, objetivo
                FROM auditoria
                ORDER BY id DESC LIMIT 30
            """).fetchall()

            return [dict(fila) for fila in filas]

    def _actor_gestor(self, bd, token):
        actor = self._identificar_sesion(bd, token)

        if actor["rol"] == "administrador":
            return actor, True, {clave: True for clave in PERMISOS}

        if actor["rol"] != "empleado":
            raise PermisoDenegado("No puedes administrar accesos.")

        propios = self._permisos(bd, actor["id"])

        if not propios["gestionar_permisos"]:
            raise PermisoDenegado(
                "No tienes permiso para dar accesos."
            )

        return actor, False, propios

    def _objetivo_gestor(self, bd, actor, es_admin, usuario):
        if not isinstance(usuario, str):
            raise TypeError("Empleado inválido.")

        objetivo = bd.execute(
            "SELECT id, usuario, rol, activo "
            "FROM usuarios WHERE usuario=?",
            (usuario,),
        ).fetchone()

        if objetivo is None or objetivo["rol"] != "empleado":
            raise PermisoDenegado(
                "No puedes gestionar esta cuenta."
            )

        if not es_admin:
            if objetivo["id"] == actor["id"]:
                raise PermisoDenegado(
                    "Un mánager no modifica sus propios permisos."
                )

            if self._permisos(
                bd, objetivo["id"]
            )["gestionar_permisos"]:
                raise PermisoDenegado(
                    "Un mánager no modifica a otro mánager."
                )

        return objetivo

    def permisos_delegables(self, token):
        with self.bloqueo, self._conexion() as bd:
            actor, es_admin, propios = self._actor_gestor(bd, token)

            return {
                "administrador": es_admin,
                "usuario": actor["usuario"],
                "puede_conceder": propios,
            }

    def personal_para_manager(self, token):
        with self.bloqueo, self._conexion() as bd:
            actor, es_admin, _ = self._actor_gestor(bd, token)

            if es_admin:
                raise PermisoDenegado(
                    "Usa el panel del administrador."
                )

            filas = bd.execute("""
                SELECT u.id, u.usuario, u.nombre,
                       u.activo, u.clave_hash
                FROM usuarios u
                WHERE u.rol='empleado'
                ORDER BY u.id
            """).fetchall()

            return [
                {
                    "usuario": fila["usuario"],
                    "nombre": fila["nombre"],
                    "estado_cuenta": (
                        "activa" if fila["activo"]
                        else "pendiente"
                        if fila["clave_hash"] is None
                        else "desactivada"
                    ),
                }
                for fila in filas
                if (
                    fila["id"] != actor["id"]
                    and not self._permisos(
                        bd, fila["id"]
                    )["gestionar_permisos"]
                )
            ]

    def consultar_permisos(self, token, usuario):
        with self.bloqueo, self._conexion() as bd:
            actor, es_admin, _ = self._actor_gestor(bd, token)
            objetivo = self._objetivo_gestor(
                bd, actor, es_admin, usuario
            )
            return self._permisos(bd, objetivo["id"])

    def guardar_permisos(self, token, usuario, nuevos):
        if not isinstance(nuevos, dict) or set(nuevos) != set(PERMISOS):
            raise ValueError("Lista de permisos incorrecta.")

        if any(type(valor) is not bool for valor in nuevos.values()):
            raise TypeError("Los permisos deben ser booleanos.")

        with self.bloqueo, self._conexion() as bd:
            actor, es_admin, propios = self._actor_gestor(bd, token)
            objetivo = self._objetivo_gestor(
                bd, actor, es_admin, usuario
            )
            actuales = self._permisos(bd, objetivo["id"])

            if not es_admin:
                if (
                    nuevos["gestionar_permisos"]
                    != actuales["gestionar_permisos"]
                ):
                    raise PermisoDenegado(
                        "Solo el administrador puede nombrar mánagers."
                    )

                for clave in PERMISOS_OPERATIVOS:
                    if (
                        not propios[clave]
                        and nuevos[clave] != actuales[clave]
                    ):
                        raise PermisoDenegado(
                            "No puedes conceder ni revocar "
                            "un acceso que no posees."
                        )

            if nuevos["gestionar_permisos"] and not objetivo["activo"]:
                raise PermisoDenegado(
                    "Solo puedes nombrar mánager a una cuenta activa."
                )

            bd.execute("""
                INSERT INTO permisos_empleados
                (
                    usuario_id,
                    atender_casos,
                    ver_mensajes_ajenos,
                    ver_auditoria,
                    gestionar_permisos
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(usuario_id) DO UPDATE SET
                    atender_casos=excluded.atender_casos,
                    ver_mensajes_ajenos=excluded.ver_mensajes_ajenos,
                    ver_auditoria=excluded.ver_auditoria,
                    gestionar_permisos=excluded.gestionar_permisos
            """, (
                objetivo["id"],
                *(int(nuevos[k]) for k in PERMISOS),
            ))

            if nuevos != actuales:
                etiquetas = {
                    "atender_casos": "Atender y responder tus casos",
                    "ver_mensajes_ajenos": (
                        "Ver conversaciones ajenas (solo lectura)"
                    ),
                    "ver_auditoria": "Consultar auditoría",
                    "gestionar_permisos": (
                        "Gestionar accesos (Empleado mánager)"
                    ),
                }

                cambios = []

                for clave in PERMISOS:
                    if nuevos[clave] != actuales[clave]:
                        verbo = (
                            "Concedido" if nuevos[clave]
                            else "Retirado"
                        )
                        cambios.append(
                            f"{verbo}: {etiquetas[clave]}"
                        )

                texto = (
                    "Actualización de permisos. "
                    + ". ".join(cambios)
                    + "."
                )

                bd.execute("""
                    INSERT INTO notificaciones_permisos
                    (usuario_id, remitente, mensaje, fecha)
                    VALUES (?, ?, ?, ?)
                """, (
                    objetivo["id"],
                    actor["usuario"],
                    texto,
                    time.time(),
                ))

                bd.execute("""
                    DELETE FROM notificaciones_permisos
                    WHERE usuario_id=?
                    AND id NOT IN (
                        SELECT id FROM notificaciones_permisos
                        WHERE usuario_id=?
                        ORDER BY id DESC LIMIT 100
                    )
                """, (
                    objetivo["id"],
                    objetivo["id"],
                ))

                self._registrar(
                    bd,
                    "permisos_modificados",
                    actor["usuario"],
                    usuario,
                )

    def invitar(self, token_admin):
        with self.bloqueo, self._conexion() as bd:
            admin = self._exigir_administrador(bd, token_admin)

            existentes = {
                fila["usuario"]
                for fila in bd.execute(
                    "SELECT usuario FROM usuarios "
                    "WHERE rol='empleado'"
                ).fetchall()
            }

            activados = {
                fila["actor"]
                for fila in bd.execute(
                    "SELECT actor FROM auditoria "
                    "WHERE accion='cuenta_activada'"
                ).fetchall()
            }

            activados.update(
                fila["empleado_usuario"]
                for fila in bd.execute(
                    "SELECT DISTINCT empleado_usuario "
                    "FROM mensajes_internos"
                ).fetchall()
            )

            siguiente = 1
            while f"empleado_{siguiente}" in existentes | activados:
                siguiente += 1

            usuario = f"empleado_{siguiente}"

            cursor = bd.execute("""
                INSERT INTO usuarios
                (usuario, nombre, rol, fecha_creacion)
                VALUES (?, 'Pendiente de activación', 'empleado', ?)
            """, (usuario, time.time()))

            bd.execute(
                "INSERT INTO permisos_empleados(usuario_id) VALUES (?)",
                (cursor.lastrowid,),
            )

            codigo = self._crear_token(
                bd, cursor.lastrowid, "activacion"
            )

            self._registrar(
                bd, "empleado_invitado", admin["usuario"], usuario
            )

            return {
                "usuario": usuario,
                "codigo": codigo,
            }

    def verificar_codigo(self, codigo, tipo):
        if tipo not in ("activacion", "restablecimiento"):
            raise ValueError("Tipo de código incorrecto.")

        if not isinstance(codigo, str) or len(codigo) > 256:
            raise TokenInvalido("Código incorrecto o vencido.")

        with self.bloqueo, self._conexion() as bd:
            registro = bd.execute("""
                SELECT t.vencimiento, u.usuario,
                       u.nombre, u.activo, u.rol
                FROM tokens t
                JOIN usuarios u ON u.id=t.usuario_id
                WHERE t.token_hash=? AND t.tipo=?
            """, (
                self._resumen_token(codigo),
                tipo,
            )).fetchone()

            if (
                registro is None
                or registro["vencimiento"] <= time.time()
            ):
                raise TokenInvalido(
                    "Código incorrecto o vencido."
                )

            if tipo == "restablecimiento" and not registro["activo"]:
                raise TokenInvalido("Cuenta no activa.")

            if tipo == "activacion" and registro["activo"]:
                raise TokenInvalido("Cuenta ya activada.")

            return {
                "usuario": registro["usuario"],
                "tipo": tipo,
            }

    def activar_con_nombre(self, codigo, nombre, clave):
        if not isinstance(nombre, str):
            raise TypeError("Introduce tu nombre completo.")

        nombre = " ".join(nombre.split())

        if not 5 <= len(nombre) <= 100 or len(nombre.split()) < 2:
            raise ValueError(
                "Escribe nombre y apellido (máximo 100 caracteres)."
            )

        with self.bloqueo, self._conexion() as bd:
            registro = bd.execute("""
                SELECT t.usuario_id, t.vencimiento,
                       u.usuario, u.activo
                FROM tokens t
                JOIN usuarios u ON u.id=t.usuario_id
                WHERE t.token_hash=?
                  AND t.tipo='activacion'
            """, (
                self._resumen_token(codigo),
            )).fetchone()

            if (
                registro is None
                or registro["vencimiento"] <= time.time()
                or registro["activo"]
            ):
                raise TokenInvalido(
                    "Código de activación incorrecto o vencido."
                )

            existentes = bd.execute(
                "SELECT id, nombre FROM usuarios "
                "WHERE rol='empleado' AND activo=1"
            ).fetchall()

            if any(
                normalizar_nombre(fila["nombre"])
                == normalizar_nombre(nombre)
                and fila["id"] != registro["usuario_id"]
                for fila in existentes
            ):
                raise ValueError(
                    "Ya existe un empleado con ese nombre completo. "
                    "Contacta al administrador para distinguir las cuentas."
                )

            if normalizar_nombre(nombre) == "administrador":
                raise ValueError(
                    "Este nombre está reservado para el administrador."
                )

            self._validar_clave(clave, registro["usuario"])
            self._guardar_clave(bd, registro["usuario_id"], clave)

            bd.execute(
                "UPDATE usuarios SET nombre=?, activo=1 WHERE id=?",
                (nombre, registro["usuario_id"]),
            )
            bd.execute(
                "DELETE FROM tokens WHERE usuario_id=?",
                (registro["usuario_id"],),
            )
            bd.execute(
                "UPDATE sesiones SET revocada=1 WHERE usuario_id=?",
                (registro["usuario_id"],),
            )

            prefijo = registro["usuario"] + "|"

            bd.execute(
                "DELETE FROM intentos "
                "WHERE substr(llave, 1, ?)=?",
                (len(prefijo), prefijo),
            )

            self._registrar(
                bd, "cuenta_activada", registro["usuario"], nombre
            )

            return registro["usuario"]

    def nombre_empleado(self, usuario):
        with self.bloqueo, self._conexion() as bd:
            fila = bd.execute(
                "SELECT nombre FROM usuarios "
                "WHERE usuario=? AND rol='empleado' AND activo=1",
                (usuario,),
            ).fetchone()

            if fila is None:
                raise ValueError("Empleado no encontrado.")

            return fila["nombre"]

    def recuperar_con_codigo(self, codigo, clave):
        self.verificar_codigo(codigo, "restablecimiento")
        self.utilizar_token(codigo, clave)

    def listado_detallado(self, token_admin):
        personas = self.listar_personal(token_admin)

        with self.bloqueo, self._conexion() as bd:
            self._exigir_administrador(bd, token_admin)

            filas = bd.execute("""
                SELECT u.usuario, u.clave_hash,
                       t.vencimiento AS vence_codigo
                FROM usuarios u
                LEFT JOIN tokens t
                    ON t.usuario_id=u.id
                    AND t.tipo='activacion'
            """).fetchall()

            registros = {
                fila["usuario"]: fila for fila in filas
            }

            for persona in personas:
                datos = registros[persona["usuario"]]

                cuenta_id = bd.execute(
                    "SELECT id FROM usuarios WHERE usuario=?",
                    (persona["usuario"],),
                ).fetchone()["id"]

                persona["tipo_cuenta"] = (
                    "administrador"
                    if persona["rol"] == "administrador"
                    else (
                        "empleado_manager"
                        if self._permisos(
                            bd, cuenta_id
                        )["gestionar_permisos"]
                        else "empleado"
                    )
                )

                persona["estado_cuenta"] = (
                    "activa"
                    if persona["activo"]
                    else (
                        "pendiente"
                        if datos["clave_hash"] is None
                        else "desactivada"
                    )
                )

                persona["codigo_vigente"] = bool(
                    datos["vence_codigo"]
                    and datos["vence_codigo"] > time.time()
                )

        return personas

    def _buscar_empleado(self, bd, usuario):
        fila = bd.execute(
            "SELECT * FROM usuarios "
            "WHERE usuario=? AND rol='empleado'",
            (usuario,),
        ).fetchone()

        if fila is None:
            raise ValueError("No existe esa cuenta de empleado.")

        return fila

    def nuevo_codigo(self, token_admin, usuario, tipo):
        with self.bloqueo, self._conexion() as bd:
            admin = self._exigir_administrador(bd, token_admin)
            empleado = self._buscar_empleado(bd, usuario)

            if tipo == "activacion":
                if empleado["activo"] or empleado["clave_hash"] is not None:
                    raise PermisoDenegado(
                        "Solo para cuentas pendientes."
                    )

            elif tipo == "reactivacion":
                if empleado["activo"] or empleado["clave_hash"] is None:
                    raise PermisoDenegado(
                        "La cuenta no está desactivada."
                    )
                tipo = "activacion"

            elif tipo == "restablecimiento":
                if not empleado["activo"]:
                    raise PermisoDenegado(
                        "La cuenta no está activa."
                    )

            else:
                raise ValueError("Operación desconocida.")

            codigo = self._crear_token(
                bd, empleado["id"], tipo
            )

            self._registrar(
                bd, "codigo_" + tipo, admin["usuario"], usuario
            )

            return codigo

    def eliminar(self, token_admin, usuario):
        with self.bloqueo, self._conexion() as bd:
            admin = self._exigir_administrador(bd, token_admin)
            empleado = self._buscar_empleado(bd, usuario)

            if empleado["activo"]:
                raise PermisoDenegado(
                    "Primero desactiva la cuenta."
                )

            bd.execute(
                "DELETE FROM sesiones WHERE usuario_id=?",
                (empleado["id"],),
            )
            bd.execute(
                "DELETE FROM tokens WHERE usuario_id=?",
                (empleado["id"],),
            )
            bd.execute(
                "DELETE FROM permisos_empleados WHERE usuario_id=?",
                (empleado["id"],),
            )
            bd.execute(
                "DELETE FROM notificaciones_permisos WHERE usuario_id=?",
                (empleado["id"],),
            )

            prefijo = usuario + "|"

            bd.execute(
                "DELETE FROM intentos WHERE substr(llave,1,?)=?",
                (len(prefijo), prefijo),
            )
            bd.execute(
                "DELETE FROM usuarios WHERE id=?",
                (empleado["id"],),
            )

            self._registrar(
                bd, "empleado_eliminado", admin["usuario"], usuario
            )


ADMIN_HTML = '''
<style>
.aud-herramientas{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:10px 0 14px}
.aud-herramientas select{width:auto;min-width:180px;background:#fff;border-color:#cbd5e1}
.aud-resumen{color:#64748b;font-size:12px}
.aud-lista{display:grid;gap:10px}
.aud-evento{display:flex;align-items:flex-start;gap:12px;padding:12px 13px;border:1px solid #dce5f0;background:#fff;border-radius:11px;box-shadow:0 2px 7px #18325008}
.aud-icono{width:38px;height:38px;display:flex;align-items:center;justify-content:center;border-radius:11px;flex-shrink:0;font-size:18px;background:#ecf3ff}
.aud-icono.aud-acceso{background:#e8f7ef}.aud-icono.aud-seguridad{background:#fff0dd}
.aud-icono.aud-cuentas{background:#e9efff}.aud-icono.aud-casos{background:#eaf5ff}
.aud-icono.aud-comunicacion{background:#f0edff}
.aud-cuerpo{flex:1;min-width:0}.aud-titulo{display:block;font-size:13px;color:#192a40;margin-bottom:4px}
.aud-detalle{font-size:12px;color:#4b5f78;line-height:1.5;overflow-wrap:anywhere}
.aud-pie{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:7px}
.aud-fecha{font-size:11px;color:#718096}
.aud-etiqueta{background:#f1f5fa;border-radius:999px;padding:3px 8px;color:#36506d;font-size:11px;font-weight:600}
.aud-vacio{color:#66758a;padding:15px;border-radius:9px;background:#f6f8fc;text-align:center}
@media(max-width:760px){.aud-herramientas select{width:100%}}
</style>

<section id="adminPanel" class="panel" style="max-width:1240px;margin:20px auto" hidden>
  <h2>Administración de J&P · Demostración</h2>
  <p><small id="admActualizado" role="status">Conectando supervisión…</small></p>
  <p><small>El administrador es único. Solo él nombra o revoca mánagers; ellos pueden delegar accesos limitados.</small></p>

  <div class="estadisticas">
    <div class="panel estadistica"><small>Empleados</small><strong id="admTotal">0</strong></div>
    <div class="panel estadistica"><small>Activos</small><strong id="admActivos">0</strong></div>
    <div class="panel estadistica"><small>Conectados</small><strong id="admConectados">0</strong></div>
    <div class="panel estadistica"><small>Pendientes</small><strong id="admPendientes">0</strong></div>
    <div class="panel estadistica"><small>En atención</small><strong id="admAtencion">0</strong></div>
    <div class="panel estadistica"><small>Resueltos</small><strong id="admResueltos">0</strong></div>
  </div>

  <div class="contenido">
    <section class="panel">
      <h2>Invitar empleado</h2>
      <p><small>El administrador autoriza el acceso. El empleado elegirá su nombre completo y contraseña. La numeración queda interna.</small></p>
      <button id="admInvitar" type="button">Crear invitación</button>
      <p id="admIdentificador"></p>
      <textarea id="admCodigo" readonly placeholder="Código nuevo (solo se muestra al generarlo)"></textarea>
      <div class="acciones">
        <button id="admCopiar" class="secundario" type="button">Copiar código</button>
        <button id="admOcultar" class="secundario" type="button">Ocultar</button>
      </div>
      <h2 style="margin-top:20px">Empleados y accesos</h2>
      <div id="admEmpleados"></div>
    </section>

    <section class="panel">
      <h2>Casos y responsables</h2>
      <p><small>Puedes leer una conversación sin escribir al cliente.</small></p>
      <div id="admCasos"></div>

      <h2 style="margin-top:22px">Historial de casos resueltos</h2>
      <p><small>Los casos cerrados permanecen archivados y se consultan en modo solo lectura.</small></p>
      <div id="admCasosResueltos"></div>

      <section id="admVisor" class="supervision" hidden>
        <h2 id="admVisorTitulo">Conversación · solo lectura</h2>
        <p id="admVisorDatos" class="info-menor"></p>
        <div id="admVisorMensajes" class="mensajes" role="log"></div>
      </section>

      <section class="supervision">
        <h2>Mensajes internos con empleados</h2>
        <p id="admInternoDestino" class="info-menor">Selecciona un empleado en la lista.</p>
        <div id="admInternoMensajes" class="mensajes" role="log"></div>
        <div class="editor">
          <textarea id="admInternoTexto" placeholder="Instrucción privada al empleado..." aria-label="Mensaje interno al empleado"></textarea>
          <button id="admInternoEnviar" type="button" class="enviar-icono" aria-label="Enviar mensaje interno">➤</button>
        </div>
        <small>Enter envía · Shift+Enter agrega una línea. Nunca aparece en el chat del cliente.</small>
      </section>

      <h2 style="margin-top:20px">Historial de actividad</h2>
      <p><small>Qué ocurrió, quién lo hizo y cuándo. Solo se muestran los registros recientes.</small></p>
      <div class="aud-herramientas">
        <label for="admFiltroAuditoria">Filtrar actividades
          <select id="admFiltroAuditoria">
            <option value="todos">Todas las actividades</option>
            <option value="acceso">Inicios de sesión</option>
            <option value="seguridad">Seguridad y contraseñas</option>
            <option value="cuentas">Cuentas y permisos</option>
            <option value="casos">Supervisión de casos</option>
            <option value="comunicacion">Mensajes internos</option>
          </select>
        </label>
        <small id="admResumenAuditoria" class="aud-resumen"></small>
      </div>
      <div id="admAuditoria" class="aud-lista" role="list"></div>
    </section>
  </div>
</section>

<div id="modalPermisos" class="superposicion" hidden>
  <section class="dialogo" role="dialog" aria-modal="true" aria-labelledby="tituloPermisos">
    <h2 id="tituloPermisos">Dar accesos</h2>
    <p id="empleadoPermisos"></p>
    <label><input type="checkbox" id="permAtender" style="width:auto"> Atender, responder y cerrar sus propios casos</label>
    <p><label><input type="checkbox" id="permLeerOtros" style="width:auto"> Ver mensajes de otros empleados (solo lectura)</label></p>
    <p><label><input type="checkbox" id="permAuditoria" style="width:auto"> Consultar auditoría del sistema (solo lectura)</label></p>
    <p id="filaPermManager"><label><input type="checkbox" id="permManager" style="width:auto"> Gestionar accesos de otros empleados (Empleado mánager)</label></p>
    <small id="avisoPermisos">Solo el administrador puede conceder el permiso de mánager. Un mánager no podrá dar permisos que no tenga, ni alterar cuentas mánager o administrador.</small>
    <div class="acciones">
      <button id="cancelarPermisos" class="secundario">Cancelar</button>
      <button id="guardarPermisos">Guardar accesos</button>
    </div>
  </section>
</div>

<div id="modalEliminar" class="superposicion" hidden>
  <section class="dialogo" role="dialog" aria-modal="true" aria-labelledby="tituloEliminar">
    <h2 id="tituloEliminar">¿Eliminar cuenta?</h2>
    <p id="empleadoEliminar"></p>
    <p>Se eliminará la cuenta desactivada de esta demostración. Los eventos de auditoría permanecerán.</p>
    <div class="acciones">
      <button id="cancelarEliminar" class="secundario">Cancelar</button>
      <button id="confirmarEliminar" class="peligro">Sí, eliminar</button>
    </div>
  </section>
</div>
'''


EXTRA_HTML = '''
<section id="pantallaActivar" class="panel" style="max-width:420px;margin:25px auto" hidden>
 <h2>Activar cuenta de empleado</h2>
 <div id="pasoCodigoActivacion">
  <p>Introduce el código de invitación proporcionado por el administrador.</p>
  <input id="codigoActivacion" placeholder="Código de invitación" autocomplete="off">
  <div class="acciones">
   <button id="siguienteActivacion">Siguiente</button>
   <button id="volverActivacion" class="secundario">Volver</button>
  </div>
 </div>
 <div id="pasoDatosActivacion" hidden>
  <p id="usuarioAsignado" class="informacion-cuenta"></p>
  <p><small>Tu nombre completo será el dato para iniciar sesión; no necesitarás recordar un código como empleado_3.</small></p>
  <label for="nombreCompleto">Tu nombre completo</label>
  <input id="nombreCompleto" autocomplete="name" placeholder="Nombre y apellidos" maxlength="100">
  <label for="claveNueva">Crea tu contraseña</label>
  <input id="claveNueva" type="password" autocomplete="new-password" placeholder="Mínimo 12 caracteres">
  <label for="claveConfirmar">Confirmar contraseña</label>
  <input id="claveConfirmar" type="password" autocomplete="new-password">
  <div class="acciones">
   <button id="activarDefinitivo">Activar cuenta</button>
   <button id="volverPasoActivacion" class="secundario">Atrás</button>
  </div>
 </div>
 <p id="errorActivar" role="alert"></p>
</section>

<section id="pantallaRecuperar" class="panel" style="max-width:420px;margin:25px auto" hidden>
 <h2>Recuperar contraseña</h2>
 <p>Solicita al administrador un código de recuperación. Es distinto al código de invitación.</p>
 <div id="pasoCodigoRecuperacion">
  <input id="codigoRecuperacion" placeholder="Código de recuperación" autocomplete="off">
  <div class="acciones">
   <button id="siguienteRecuperacion">Siguiente</button>
   <button id="volverRecuperacion" class="secundario">Volver</button>
  </div>
 </div>
 <div id="pasoDatosRecuperacion" hidden>
  <label for="claveRecuperada">Contraseña nueva</label>
  <input id="claveRecuperada" type="password" autocomplete="new-password" placeholder="Mínimo 12 caracteres">
  <label for="confirmarRecuperada">Confirmar contraseña</label>
  <input id="confirmarRecuperada" type="password" autocomplete="new-password">
  <div class="acciones">
   <button id="recuperarDefinitivo">Cambiar contraseña</button>
   <button id="volverPasoRecuperacion" class="secundario">Atrás</button>
  </div>
 </div>
 <p id="errorRecuperar" role="alert"></p>
</section>
'''


MANAGER_HTML = '''
<section id="managerPanel" class="panel" style="margin-top:16px" hidden>
  <h2>Empleado mánager · Gestión de accesos</h2>
  <p><small>Permisos delegados por el administrador. No puedes nombrar mánagers,
  modificar tus propios permisos ni administrar otros mánagers.</small></p>
  <button id="recargarManager" type="button" class="secundario">Actualizar empleados</button>
  <div id="listaManager"></div>
</section>
'''


NOTIFICACIONES_EMPLEADO_HTML = '''
<section id="notificacionesEmpleado" class="panel" style="margin-bottom:16px" hidden>
  <div class="acciones" style="align-items:center;justify-content:space-between">
    <h2 id="tituloNotificaciones">Notificaciones de accesos</h2>
    <button id="marcarNotificaciones" class="secundario" type="button">Marcar como leídas</button>
  </div>
  <p><small>Los cambios de permisos quedan aquí registrados, incluso si estabas desconectado.
  Los mensajes de este apartado no llegan al cliente.</small></p>
  <div id="listaNotificaciones" role="log" aria-live="off"></div>
</section>
'''


INTERNO_EMPLEADO_HTML = '''
<section id="internoEmpleado" class="panel" style="margin-top:16px" hidden>
  <h2>Chat interno · Administrador</h2>
  <p><small>Uso interno del personal. Ningún mensaje se envía a clientes.</small></p>
  <div id="internoEmpleadoMensajes" class="mensajes" role="log"></div>
  <div class="editor">
    <textarea id="internoEmpleadoTexto" placeholder="Escribe al administrador..." aria-label="Mensaje interno al administrador"></textarea>
    <button id="internoEmpleadoEnviar" type="button" class="enviar-icono" aria-label="Enviar al administrador">➤</button>
  </div>
  <small>Enter envía · Shift+Enter agrega una línea.</small>
</section>
'''


AUDITORIA_EMPLEADO_HTML = '''
<section id="auditoriaEmpleado" class="panel" style="margin-top:16px" hidden>
  <h2>Historial de actividad · Acceso autorizado</h2>
  <p><small>Registros recientes de seguridad y funcionamiento del sistema.</small></p>
  <button id="recargarAuditoria" class="secundario" type="button">Actualizar actividad</button>
  <div id="listaAuditoriaEmpleado" class="aud-lista" role="list" style="margin-top:12px"></div>
</section>
'''


JS_EXTRA = r'''
<script>
"use strict";

const ad = id => document.getElementById(id);
let usuarioPermisos = null;
let modalPorManager = false;
let usuarioEliminar = null;
let codigoActivacionVerificado = null;
let codigoRecuperacionVerificado = null;
let adminCasoAbierto = null;
let adminChatSeleccionado = null;
let identidadEsperada = null;
let revisandoIdentidad = false;
let notificacionMayorId = null;
let cargandoNotificaciones = false;
let eventosAuditoriaAdmin = [];
let nombresAuditoriaAdmin = {};
let huellaAuditoriaAdmin = "";

function mostrarRolEncabezado(rol, esManager=false) {
  const insignia=ad("etiquetaRol");
  if(!insignia)return;

  if(rol==="administrador"){
    insignia.textContent="Administrador";
    insignia.dataset.rol="administrador";
  }else if(rol==="empleado"){
    insignia.textContent=esManager?"Empleado mánager":"Empleado";
    insignia.dataset.rol=esManager?"manager":"empleado";
  }else{
    insignia.textContent="";
    insignia.hidden=true;
    return;
  }

  insignia.hidden=false;
}

function desconectarVista(mensaje) {
  identidadEsperada=null;
  csrf="";
  casos=[];
  borradores.clear();
  limpiarVistaCaso();

  ad("adminPanel").hidden=true;
  ad("managerPanel").hidden=true;
  ad("app").hidden=true;
  ad("auditoriaEmpleado").hidden=true;
  ad("internoEmpleado").hidden=true;
  ad("notificacionesEmpleado").hidden=true;
  notificacionMayorId=null;

  ad("salir").hidden=true;
  ad("usuarioActual").textContent="Sin sesión";
  mostrarRolEncabezado(null);

  ad("login").hidden=false;
  ad("errorLogin").textContent=mensaje||"Vuelve a iniciar sesión.";
}

function crearMensajeInterno(destino, mensaje) {
  const bloque=document.createElement("div");
  bloque.className="mensaje"+(
    mensaje.remitente_usuario==="administrador"?" empleado":""
  );

  const fecha=new Date(mensaje.fecha*1000).toLocaleString("es-PE");

  const cab=document.createElement("small");
  cab.textContent=(
    mensaje.remitente_usuario==="administrador"?"Administrador":"Empleado"
  )+" · "+fecha;

  const cuerpo=document.createElement("div");
  cuerpo.textContent=mensaje.texto;

  bloque.append(cab,cuerpo);
  destino.appendChild(bloque);
}

function dibujarChatInterno(id, mensajes) {
  const destino=ad(id);
  const alFinal=destino.scrollTop+destino.clientHeight>=destino.scrollHeight-50;
  const huella=JSON.stringify(mensajes);

  if(destino.dataset.huella===huella)return;

  destino.dataset.huella=huella;
  destino.replaceChildren();

  for(const m of mensajes)crearMensajeInterno(destino,m);
  if(alFinal)destino.scrollTop=destino.scrollHeight;
}

async function actualizarChatAdmin() {
  if(!adminChatSeleccionado || ad("adminPanel").hidden)return;

  const empleado=adminChatSeleccionado;
  const r=await peticion(
    "/api/interno/historial?empleado="+encodeURIComponent(empleado)
  );

  if(empleado!==adminChatSeleccionado)return;

  ad("admInternoDestino").textContent="Conversación privada con: "+r.nombre;
  dibujarChatInterno("admInternoMensajes",r.mensajes);
}

async function actualizarChatEmpleado() {
  if(ad("app").hidden)return;

  const r=await peticion("/api/interno/historial");
  dibujarChatInterno("internoEmpleadoMensajes",r.mensajes);
}

async function enviarInterno(esAdmin) {
  const area=ad(esAdmin?"admInternoTexto":"internoEmpleadoTexto");
  const mensaje=area.value.trim();

  if(!mensaje)return;
  if(esAdmin&&!adminChatSeleccionado){
    return aviso("Selecciona un empleado.","error");
  }

  try {
    await peticion("/api/interno/enviar","POST",{
      empleado:esAdmin?adminChatSeleccionado:null,
      mensaje
    });

    area.value="";

    if(esAdmin)await actualizarChatAdmin();
    else await actualizarChatEmpleado();

  }catch(e){
    aviso(e.message,"error");
  }
}

for(const [id,adm] of [
  ["admInternoTexto",true],
  ["internoEmpleadoTexto",false]
]){
  ad(id).addEventListener("keydown",e=>{
    if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){
      e.preventDefault();
      enviarInterno(adm);
    }
  });
}

ad("admInternoEnviar").addEventListener("click",()=>enviarInterno(true));
ad("internoEmpleadoEnviar").addEventListener("click",()=>enviarInterno(false));

async function cargarNotificaciones() {
  if(ad("app").hidden||cargandoNotificaciones)return;

  cargandoNotificaciones=true;

  try {
    const datos=await peticion("/api/notificaciones");
    if(ad("app").hidden)return;

    const mayor=datos.notificaciones.length
      ?datos.notificaciones[0].id:0;

    if(notificacionMayorId!==null&&mayor>notificacionMayorId){
      aviso("Tienes un cambio nuevo en tus accesos. Revisa Notificaciones.");
    }else if(notificacionMayorId===null&&datos.sin_leer>0){
      aviso("Tienes "+datos.sin_leer+" notificación(es) de permisos sin leer.");
    }

    notificacionMayorId=Math.max(notificacionMayorId||0,mayor);

    ad("tituloNotificaciones").textContent=
      "Notificaciones de accesos"+
      (datos.sin_leer?" ("+datos.sin_leer+" sin leer)":"");

    const lista=ad("listaNotificaciones");
    const huella=JSON.stringify(datos.notificaciones);

    if(lista.dataset.huella!==huella){
      lista.dataset.huella=huella;
      lista.replaceChildren();

      for(const n of datos.notificaciones){
        const fecha=new Date(n.fecha*1000).toLocaleString("es-PE");
        tarjeta(
          lista,
          (n.leida?"✓ Leída":"● Nueva")+" · "+fecha,
          n.mensaje+" · Por: "+(
            n.remitente==="administrador"?"Administrador":n.remitente
          )
        );
      }

      if(!datos.notificaciones.length){
        tarjeta(
          lista,
          "Sin cambios",
          "Aquí aparecerán los permisos que te concedan o retiren."
        );
      }
    }

  }catch(e){
    if(e.estado===401){
      desconectarVista("La sesión se cerró o venció.");
    }
  }finally{
    cargandoNotificaciones=false;
  }
}

ad("marcarNotificaciones").addEventListener("click",async()=>{
  try {
    const r=await peticion("/api/notificaciones/leer","POST",{});
    aviso(r.mensaje);
    await cargarNotificaciones();
  }catch(e){
    aviso(e.message,"error");
  }
});

function limpiarVisorAdmin() {
  adminCasoAbierto=null;
  ad("admVisor").hidden=true;
  ad("admVisorTitulo").textContent="Conversación · solo lectura";
  ad("admVisorDatos").textContent="";

  const lista=ad("admVisorMensajes");
  lista.replaceChildren();
  delete lista.dataset.huella;
}

async function abrirCasoAdmin(id) {
  adminCasoAbierto=id;
  ad("admVisor").hidden=false;
  await actualizarVisorAdmin(true);
}

async function actualizarVisorAdmin(registrarApertura=false) {
  if(adminCasoAbierto===null||ad("adminPanel").hidden)return;

  const id=adminCasoAbierto;

  try {
    const caso=await peticion(
      "/api/admin/caso?id="+encodeURIComponent(id)+
      (registrarApertura?"&registrar=1":"")
    );

    if(adminCasoAbierto!==id)return;

    ad("admVisorTitulo").textContent=caso.codigo+" · Solo lectura";
    ad("admVisorDatos").textContent="Atiende: "+caso.responsable;

    const cont=ad("admVisorMensajes");
    const huella=JSON.stringify(caso.mensajes);

    if(cont.dataset.huella!==huella){
      const alFinal=
        cont.scrollTop+cont.clientHeight>=cont.scrollHeight-50;

      cont.dataset.huella=huella;
      cont.replaceChildren();

      for(const m of caso.mensajes){
        const burbuja=document.createElement("div");
        burbuja.className="mensaje"+(
          m.origen==="empleado"?" empleado":""
        );

        const titulo=document.createElement("small");
        titulo.textContent=m.origen+" · "+(m.fecha||"");

        const texto=document.createElement("div");
        texto.textContent=m.texto;

        burbuja.append(titulo,texto);
        cont.appendChild(burbuja);
      }

      if(alFinal)cont.scrollTop=cont.scrollHeight;
    }

  }catch(e){
    if(adminCasoAbierto===id){
      limpiarVisorAdmin();

      if(e.estado!==400){
        aviso("No se pudo actualizar el caso: "+e.message,"error");
      }
    }
  }
}

async function revisarIdentidad() {
  if(!identidadEsperada||revisandoIdentidad)return;

  revisandoIdentidad=true;

  try {
    const actual=await peticion("/api/sesion");

    if(actual.usuario!==identidadEsperada){
      desconectarVista(
        "Cambiaste de cuenta en otra pestaña. Inicia sesión nuevamente aquí."
      );
    }

  }catch(e){
    if(e.estado===401){
      desconectarVista("La sesión se cerró o venció.");
    }
  }finally{
    revisandoIdentidad=false;
  }
}

const METADATOS_AUDITORIA={
  "inicio_correcto":["Acceso autorizado","Un usuario inició sesión correctamente","acceso","🔓"],
  "inicio_rechazado":["Inicio de sesión rechazado","Se introdujeron credenciales incorrectas","seguridad","⚠️"],
  "acceso_bloqueado":["Intentos de acceso bloqueados","El sistema aplicó el límite de seguridad","seguridad","🛡️"],
  "sesion_cerrada":["Sesión cerrada","El usuario salió del sistema","acceso","🔒"],
  "administrador_inicial":["Administrador configurado","Se registró la cuenta administradora única","cuentas","👑"],
  "empleado_invitado":["Invitación creada","Se autorizó el registro de un empleado","cuentas","✉️"],
  "cuenta_activada":["Empleado activado","El empleado estableció su nombre y contraseña","cuentas","✅"],
  "empleado_desactivado":["Empleado desactivado","Se revocó el acceso a su cuenta","cuentas","⛔"],
  "empleado_eliminado":["Cuenta eliminada","Se eliminó una cuenta de la demostración","cuentas","🗑️"],
  "permisos_modificados":["Accesos actualizados","Se concedieron o retiraron permisos de un empleado","cuentas","🔑"],
  "codigo_restablecimiento":["Recuperación autorizada","Se emitió un código temporal para cambiar la contraseña","seguridad","🔐"],
  "codigo_activacion":["Nuevo código de activación","Se invalidó el código anterior y se generó otro","seguridad","🔐"],
  "restablecimiento":["Contraseña restablecida","La cuenta estableció una contraseña nueva","seguridad","🔐"],
  "clave_cambiada":["Contraseña modificada","Un usuario cambió su contraseña","seguridad","🔐"],
  "supervision_caso":["Conversación supervisada","El administrador consultó un caso en solo lectura","casos","👁️"],
  "mensaje_interno":["Mensaje interno enviado","Se envió un mensaje privado de trabajo, no al cliente","comunicacion","💬"]
};

const NOMBRES_CATEGORIA={
  acceso:"Acceso",
  seguridad:"Seguridad",
  cuentas:"Cuentas y permisos",
  casos:"Supervisión",
  comunicacion:"Comunicación"
};

function auditoriaInfo(e) {
  const info=METADATOS_AUDITORIA[e.accion];

  if(info){
    return {
      titulo:info[0],
      detalle:info[1],
      categoria:info[2],
      icono:info[3]
    };
  }

  const titulo=String(e.accion||"Actividad").replaceAll("_"," ");

  return {
    titulo:titulo.charAt(0).toUpperCase()+titulo.slice(1),
    detalle:"Acción registrada por el sistema",
    categoria:"seguridad",
    icono:"📋"
  };
}

function representarActor(a,nombres={}){
  if(a==="administrador")return "Administrador";
  return nombres[a]||a||"Sistema";
}

function descripcionObjetivo(e,nombres={}){
  if(!e.objetivo)return "";

  if(e.accion==="supervision_caso"){
    const codigo=String(e.objetivo);
    return " · Caso "+(
      /^\d+$/.test(codigo)
      ?"CASO-"+codigo.padStart(4,"0")
      :codigo
    );
  }

  return " · "+(nombres[e.objetivo]||e.objetivo);
}

function crearEventoAuditoria(contenedor,e,nombres={}){
  const info=auditoriaInfo(e);

  const tarjeta=document.createElement("div");
  tarjeta.className="aud-evento";
  tarjeta.setAttribute("role","listitem");

  const icono=document.createElement("span");
  icono.className="aud-icono aud-"+info.categoria;
  icono.textContent=info.icono;
  icono.setAttribute("aria-hidden","true");

  const cuerpo=document.createElement("div");
  cuerpo.className="aud-cuerpo";

  const titulo=document.createElement("strong");
  titulo.className="aud-titulo";
  titulo.textContent=info.titulo;

  const detalle=document.createElement("div");
  detalle.className="aud-detalle";
  detalle.textContent=
    info.detalle+". Responsable: "+
    representarActor(e.actor,nombres)+
    descripcionObjetivo(e,nombres)+".";

  const pie=document.createElement("div");
  pie.className="aud-pie";

  const etiqueta=document.createElement("span");
  etiqueta.className="aud-etiqueta";
  etiqueta.textContent=
    NOMBRES_CATEGORIA[info.categoria]||"Sistema";

  const fecha=document.createElement("time");
  fecha.className="aud-fecha";

  const fechaValida=Number(e.fecha)>0
    ?new Date(Number(e.fecha)*1000):null;

  fecha.textContent=
    fechaValida&&!Number.isNaN(fechaValida.getTime())
      ?fechaValida.toLocaleString("es-PE",{
        dateStyle:"short",timeStyle:"short"
      })
      :"Fecha no disponible";

  if(fechaValida&&!Number.isNaN(fechaValida.getTime())){
    fecha.dateTime=fechaValida.toISOString();
  }

  pie.append(etiqueta,fecha);
  cuerpo.append(titulo,detalle,pie);
  tarjeta.append(icono,cuerpo);
  contenedor.appendChild(tarjeta);
}

function mostrarEventosAuditoria(destino,eventos,nombres={}){
  destino.replaceChildren();

  for(const e of eventos){
    crearEventoAuditoria(destino,e,nombres);
  }

  if(!eventos.length){
    const p=document.createElement("p");
    p.className="aud-vacio";
    p.textContent="No hay actividades de esta categoría.";
    destino.appendChild(p);
  }
}

function actualizarAuditoriaAdmin(eventos,nombres){
  eventosAuditoriaAdmin=eventos;
  nombresAuditoriaAdmin=nombres;

  const filtro=ad("admFiltroAuditoria").value;

  const filtrados=eventos.filter(
    e=>filtro==="todos"||auditoriaInfo(e).categoria===filtro
  );

  const huella=JSON.stringify({filtro,filtrados,nombres});
  if(huella===huellaAuditoriaAdmin)return;

  huellaAuditoriaAdmin=huella;
  mostrarEventosAuditoria(ad("admAuditoria"),filtrados,nombres);

  ad("admResumenAuditoria").textContent=
    "Mostrando "+filtrados.length+
    " de "+eventos.length+" registros recientes";
}

ad("admFiltroAuditoria").addEventListener("change",()=>{
  huellaAuditoriaAdmin="";
  actualizarAuditoriaAdmin(
    eventosAuditoriaAdmin,
    nombresAuditoriaAdmin
  );
});

function tarjeta(contenedor,titulo,detalle){
  const caja=document.createElement("div");
  caja.className="caso";

  const t=document.createElement("strong");
  t.textContent=titulo;
  caja.appendChild(t);

  const d=document.createElement("div");
  d.textContent=detalle;
  caja.appendChild(d);

  contenedor.appendChild(caja);
  return caja;
}

function boton(contenedor,titulo,ejecutar,peligro=false){
  const b=document.createElement("button");
  b.type="button";
  b.className=peligro?"peligro":"secundario";
  b.textContent=titulo;
  b.addEventListener("click",ejecutar);
  contenedor.appendChild(b);
}

function ocultarPantallas(){
  ad("login").hidden=true;
  ad("app").hidden=true;
  ad("adminPanel").hidden=true;
  ad("managerPanel").hidden=true;
  ad("pantallaActivar").hidden=true;
  ad("pantallaRecuperar").hidden=true;
}

function mostrarLogin(){
  ocultarPantallas();
  ad("login").hidden=false;
}

function mostrarCodigo(datos){
  ad("admIdentificador").textContent=
    "Usuario de acceso: "+datos.usuario;

  ad("admCodigo").value=datos.codigo;
  ad("admCodigo").focus();
  ad("admCodigo").select();
}

async function accionAdmin(ruta,usuario,mensaje){
  try {
    const datos=await peticion(ruta,"POST",{usuario});

    if(datos.codigo){
      mostrarCodigo({
        usuario,
        codigo:datos.codigo
      });
    }else{
      ad("admCodigo").value="";
    }

    aviso(mensaje||datos.mensaje);
    await window.cargarAdministracion();

  }catch(e){
    aviso(e.message,"error");
  }
}

let consultaAdminEnCurso=false;

window.cargarAdministracion=async function(){
  if(
    ad("adminPanel").hidden||
    !ad("modalPermisos").hidden||
    !ad("modalEliminar").hidden||
    consultaAdminEnCurso
  )return;

  consultaAdminEnCurso=true;

  try {
    const [p,c,a]=await Promise.all([
      peticion("/api/admin/personal"),
      peticion("/api/admin/casos"),
      peticion("/api/admin/auditoria")
    ]);

    const emp=p.personal.filter(x=>x.rol==="empleado");

    ad("admTotal").textContent=emp.length;
    ad("admActivos").textContent=
      emp.filter(x=>x.estado_cuenta==="activa").length;

    ad("admConectados").textContent=
      emp.filter(x=>x.conectado).length;

    ad("admPendientes").textContent=c.pendientes;
    ad("admAtencion").textContent=c.en_atencion;
    ad("admResueltos").textContent=c.resueltos;

    ad("admEmpleados").replaceChildren();

    for(const e of emp){
      let estado=e.estado_cuenta;

      if(estado==="pendiente"){
        estado=e.codigo_vigente
          ?"Pendiente · código vigente"
          :"Pendiente · código vencido";
      }

      if(estado==="activa"){
        estado=e.conectado
          ?"Conectado"
          :"Activo · desconectado";
      }

      const fila=tarjeta(
        ad("admEmpleados"),
        e.nombre+(
          e.tipo_cuenta==="empleado_manager"
            ?" · Empleado mánager":" · Empleado"
        ),
        estado
      );

      const id=document.createElement("small");
      id.textContent="ID interno de gestión: "+e.usuario;
      fila.appendChild(id);

      const acciones=document.createElement("div");
      acciones.className="acciones";
      fila.appendChild(acciones);

      boton(
        acciones,"Dar accesos",
        ()=>abrirPermisos(e.usuario,e.nombre)
      );

      if(e.estado_cuenta==="activa"){
        boton(acciones,"Mensaje interno",()=>{
          adminChatSeleccionado=e.usuario;
          actualizarChatAdmin();
        });
      }

      if(e.estado_cuenta==="pendiente"){
        boton(
          acciones,
          "Generar nuevo código",
          ()=>accionAdmin(
            "/api/admin/nuevo-codigo",
            e.usuario,
            "Código anterior invalidado."
          )
        );

      }else if(e.estado_cuenta==="activa"){
        boton(
          acciones,
          "Código de recuperación",
          ()=>accionAdmin("/api/admin/recuperacion",e.usuario)
        );

        boton(
          acciones,
          "Desactivar",
          ()=>accionAdmin("/api/admin/desactivar",e.usuario)
        );

      }else{
        boton(
          acciones,
          "Reactivar",
          ()=>accionAdmin(
            "/api/admin/reactivar",
            e.usuario,
            "Nuevo código de reactivación creado."
          )
        );
      }

      if(e.estado_cuenta!=="activa"){
        boton(acciones,"Eliminar cuenta",()=>{
          usuarioEliminar=e.usuario;
          ad("empleadoEliminar").textContent="Empleado: "+e.nombre;
          ad("modalEliminar").hidden=false;
          ad("cancelarEliminar").focus();
        },true);
      }
    }

    const todos=[
      ...c.casos,
      ...c.casos_resueltos
    ];

    if(
      adminCasoAbierto!==null&&
      !todos.some(caso=>caso.id===adminCasoAbierto)
    ){
      limpiarVisorAdmin();
    }

    ad("admCasos").replaceChildren();

    if(!c.casos.length){
      tarjeta(
        ad("admCasos"),
        "Sin casos abiertos",
        "No hay consultas pendientes ni en atención."
      );
    }

    for(const caso of c.casos){
      const fila=tarjeta(
        ad("admCasos"),
        caso.codigo+" · "+caso.estado,
        "Atiende: "+(
          caso.empleado_nombre||"Sin asignar"
        )+" · "+caso.resumen
      );

      if(caso.estado==="en_atencion"){
        const acciones=document.createElement("div");
        acciones.className="acciones";
        fila.appendChild(acciones);

        boton(
          acciones,
          "Ver conversación",
          ()=>abrirCasoAdmin(caso.id)
        );
      }
    }

    ad("admCasosResueltos").replaceChildren();

    if(!c.casos_resueltos.length){
      tarjeta(
        ad("admCasosResueltos"),
        "Sin casos resueltos",
        "Los casos cerrados aparecerán aquí."
      );
    }

    for(const caso of c.casos_resueltos){
      const fila=tarjeta(
        ad("admCasosResueltos"),
        caso.codigo+" · Resuelto",
        "Atendió: "+(
          caso.empleado_nombre||"Sin asignar"
        )+" · "+caso.resumen
      );

      const acciones=document.createElement("div");
      acciones.className="acciones";
      fila.appendChild(acciones);

      boton(
        acciones,
        "Ver historial",
        ()=>abrirCasoAdmin(caso.id)
      );
    }

    await Promise.all([
      actualizarVisorAdmin(),
      actualizarChatAdmin()
    ]);

    const nombres={};

    for(const empleado of p.personal){
      nombres[empleado.usuario]=empleado.nombre;
    }

    actualizarAuditoriaAdmin(a.eventos,nombres);

    ad("admActualizado").textContent=
      "Casos y empleados actualizados: "+
      new Date().toLocaleTimeString("es-PE")+
      " · cada 3 segundos";

  }catch(e){
    ad("admActualizado").textContent=
      "Error al actualizar: "+e.message;

  }finally{
    consultaAdminEnCurso=false;
  }
};

window.cargarManager=async function(){
  if(
    ad("managerPanel").hidden||
    !ad("modalPermisos").hidden
  )return;

  try {
    const p=await peticion("/api/manager/personal");
    ad("listaManager").replaceChildren();

    for(const e of p.personal){
      const fila=tarjeta(
        ad("listaManager"),
        e.nombre+" · Empleado",
        e.estado_cuenta
      );

      const info=document.createElement("small");
      info.textContent="Usuario: "+e.usuario;
      fila.appendChild(info);

      const acciones=document.createElement("div");
      acciones.className="acciones";
      fila.appendChild(acciones);

      boton(
        acciones,"Dar accesos",
        ()=>abrirPermisos(e.usuario,e.nombre,true)
      );
    }

  }catch(e){
    aviso("Accesos no disponibles: "+e.message,"error");
  }
};

ad("recargarManager").addEventListener(
  "click",window.cargarManager
);

async function abrirPermisos(usuario,nombre,desdeManager=false){
  try {
    const prefijo=desdeManager
      ?"/api/manager/permisos"
      :"/api/admin/permisos";

    const datos=await peticion(
      prefijo+"?usuario="+encodeURIComponent(usuario)
    );

    modalPorManager=desdeManager;

    const capacidad=datos.puede_conceder;

    ad("permAtender").disabled=
      desdeManager&&!capacidad.atender_casos;

    ad("permLeerOtros").disabled=
      desdeManager&&!capacidad.ver_mensajes_ajenos;

    ad("permAuditoria").disabled=
      desdeManager&&!capacidad.ver_auditoria;

    ad("filaPermManager").hidden=desdeManager;

    usuarioPermisos=usuario;
    ad("empleadoPermisos").textContent=nombre;
    ad("permAtender").checked=datos.permisos.atender_casos;
    ad("permLeerOtros").checked=datos.permisos.ver_mensajes_ajenos;
    ad("permAuditoria").checked=datos.permisos.ver_auditoria;
    ad("permManager").checked=datos.permisos.gestionar_permisos;

    ad("modalPermisos").hidden=false;
    ad("cancelarPermisos").focus();

  }catch(e){
    aviso(e.message,"error");
  }
}

ad("cancelarPermisos").addEventListener("click",()=>{
  ad("modalPermisos").hidden=true;
  usuarioPermisos=null;
  modalPorManager=false;
});

ad("guardarPermisos").addEventListener("click",async()=>{
  if(!usuarioPermisos)return;

  try {
    const manager=modalPorManager;

    await peticion(
      manager?"/api/manager/permisos":"/api/admin/permisos",
      "POST",
      {
        usuario:usuarioPermisos,
        permisos:{
          atender_casos:ad("permAtender").checked,
          ver_mensajes_ajenos:ad("permLeerOtros").checked,
          ver_auditoria:ad("permAuditoria").checked,
          gestionar_permisos:ad("permManager").checked
        }
      }
    );

    ad("modalPermisos").hidden=true;
    usuarioPermisos=null;
    modalPorManager=false;

    aviso("Accesos guardados.");

    if(manager)await window.cargarManager();
    else await window.cargarAdministracion();

  }catch(e){
    aviso(e.message,"error");
  }
});

ad("cancelarEliminar").addEventListener("click",()=>{
  ad("modalEliminar").hidden=true;
  usuarioEliminar=null;
});

ad("confirmarEliminar").addEventListener("click",async()=>{
  if(!usuarioEliminar)return;

  try {
    await peticion(
      "/api/admin/eliminar","POST",
      {usuario:usuarioEliminar}
    );

    ad("modalEliminar").hidden=true;
    usuarioEliminar=null;
    ad("admCodigo").value="";

    aviso("Cuenta eliminada.");
    await window.cargarAdministracion();

  }catch(e){
    aviso(e.message,"error");
  }
});

ad("admInvitar").addEventListener("click",async()=>{
  try {
    const datos=await peticion(
      "/api/admin/invitar","POST",{}
    );

    mostrarCodigo(datos);

    aviso(
      "Invitación generada. Entrega usuario y código al empleado."
    );

    await window.cargarAdministracion();

  }catch(e){
    aviso(e.message,"error");
  }
});

ad("admCopiar").addEventListener("click",async()=>{
  const codigo=ad("admCodigo").value;

  if(!codigo){
    return aviso("Genera un código primero.","error");
  }

  try {
    await navigator.clipboard.writeText(codigo);
    aviso("Código copiado.");
  }catch(e){
    ad("admCodigo").select();
    aviso("Pulsa Ctrl+C para copiarlo.","error");
  }
});

ad("admOcultar").addEventListener("click",()=>{
  ad("admCodigo").value="";
});

ad("mostrarActivacion").addEventListener("click",()=>{
  ocultarPantallas();
  ad("pantallaActivar").hidden=false;
  ad("pasoCodigoActivacion").hidden=false;
  ad("pasoDatosActivacion").hidden=true;
  codigoActivacionVerificado=null;
  ad("errorActivar").textContent="";
});

ad("mostrarRecuperacion").addEventListener("click",()=>{
  ocultarPantallas();
  ad("pantallaRecuperar").hidden=false;
  ad("pasoCodigoRecuperacion").hidden=false;
  ad("pasoDatosRecuperacion").hidden=true;
  codigoRecuperacionVerificado=null;
  ad("errorRecuperar").textContent="";
});

ad("volverActivacion").addEventListener("click",mostrarLogin);
ad("volverRecuperacion").addEventListener("click",mostrarLogin);

ad("volverPasoActivacion").addEventListener("click",()=>{
  codigoActivacionVerificado=null;
  ad("pasoCodigoActivacion").hidden=false;
  ad("pasoDatosActivacion").hidden=true;
});

ad("volverPasoRecuperacion").addEventListener("click",()=>{
  codigoRecuperacionVerificado=null;
  ad("pasoCodigoRecuperacion").hidden=false;
  ad("pasoDatosRecuperacion").hidden=true;
});

ad("siguienteActivacion").addEventListener("click",async()=>{
  const codigo=ad("codigoActivacion").value.trim();

  try {
    await peticion(
      "/api/verificar-codigo","POST",
      {codigo,tipo:"activacion"}
    );

    codigoActivacionVerificado=codigo;

    ad("usuarioAsignado").textContent=
      "Invitación verificada. Introduce tu nombre completo y tu contraseña.";

    ad("pasoCodigoActivacion").hidden=true;
    ad("pasoDatosActivacion").hidden=false;
    ad("errorActivar").textContent="";
    ad("nombreCompleto").focus();

  }catch(e){
    ad("errorActivar").textContent=e.message;
  }
});

ad("activarDefinitivo").addEventListener("click",async()=>{
  const clave=ad("claveNueva").value;

  if(clave!==ad("claveConfirmar").value){
    ad("errorActivar").textContent="Las contraseñas no coinciden.";
    return;
  }

  try {
    const r=await peticion(
      "/api/activar","POST",
      {
        codigo:codigoActivacionVerificado,
        nombre:ad("nombreCompleto").value,
        clave
      }
    );

    ad("empleadoLogin").value=r.nombre;
    ad("codigoActivacion").value="";
    ad("claveNueva").value="";
    ad("claveConfirmar").value="";
    codigoActivacionVerificado=null;

    mostrarLogin();
    ad("errorLogin").textContent=
      "Cuenta activada. Ya puedes iniciar sesión.";

  }catch(e){
    ad("errorActivar").textContent=e.message;
  }
});

ad("siguienteRecuperacion").addEventListener("click",async()=>{
  const codigo=ad("codigoRecuperacion").value.trim();

  try {
    await peticion(
      "/api/verificar-codigo","POST",
      {codigo,tipo:"restablecimiento"}
    );

    codigoRecuperacionVerificado=codigo;
    ad("pasoCodigoRecuperacion").hidden=true;
    ad("pasoDatosRecuperacion").hidden=false;
    ad("errorRecuperar").textContent="";

  }catch(e){
    ad("errorRecuperar").textContent=e.message;
  }
});

ad("recuperarDefinitivo").addEventListener("click",async()=>{
  const clave=ad("claveRecuperada").value;

  if(clave!==ad("confirmarRecuperada").value){
    ad("errorRecuperar").textContent="Las contraseñas no coinciden.";
    return;
  }

  try {
    await peticion(
      "/api/recuperar","POST",
      {
        codigo:codigoRecuperacionVerificado,
        clave
      }
    );

    ad("claveRecuperada").value="";
    ad("confirmarRecuperada").value="";
    ad("codigoRecuperacion").value="";
    codigoRecuperacionVerificado=null;

    mostrarLogin();
    ad("errorLogin").textContent=
      "Contraseña cambiada. Inicia sesión.";

  }catch(e){
    ad("errorRecuperar").textContent=e.message;
  }
});

window.cargarAuditoriaEmpleado=async()=>{
  try {
    const r=await peticion("/api/auditoria");
    mostrarEventosAuditoria(
      ad("listaAuditoriaEmpleado"),r.eventos
    );
  }catch(e){
    aviso(e.message,"error");
  }
};

ad("recargarAuditoria").addEventListener(
  "click",window.cargarAuditoriaEmpleado
);

ad("salir").addEventListener("click",()=>{
  identidadEsperada=null;
  mostrarRolEncabezado(null);
  ad("internoEmpleado").hidden=true;
  ad("notificacionesEmpleado").hidden=true;
  ad("adminPanel").hidden=true;
  ad("modalPermisos").hidden=true;
  ad("modalEliminar").hidden=true;
  ad("admCodigo").value="";
  ad("auditoriaEmpleado").hidden=true;
});

window.mostrarCuenta=async function(datos){
  csrf=datos.csrf;
  identidadEsperada=datos.usuario;

  ad("login").hidden=true;
  ad("pantallaActivar").hidden=true;
  ad("pantallaRecuperar").hidden=true;
  ad("usuarioActual").textContent=datos.empleado_nombre;

  mostrarRolEncabezado(datos.rol);
  ad("salir").hidden=false;
  ad("clave").value="";

  if(datos.rol==="administrador"){
    ad("app").hidden=true;
    ad("managerPanel").hidden=true;
    ad("adminPanel").hidden=false;
    ad("internoEmpleado").hidden=true;
    ad("notificacionesEmpleado").hidden=true;

    await window.cargarAdministracion();

  }else{
    ad("adminPanel").hidden=true;
    ad("app").hidden=false;
    ad("internoEmpleado").hidden=false;
    ad("notificacionesEmpleado").hidden=false;
    notificacionMayorId=null;

    await actualizar();
    await cargarNotificaciones();
    await actualizarChatEmpleado();
  }
};

async function restaurarSesion(){
  try {
    const datos=await peticion("/api/sesion");
    await window.mostrarCuenta(datos);

  }catch(error){
    if(error.estado!==401){
      ad("errorLogin").textContent=
        "No se pudo restaurar la sesión: "+error.message;
    }
  }
}

restaurarSesion();

setInterval(()=>{
  if(!ad("adminPanel").hidden){
    window.cargarAdministracion();
  }

  if(!ad("managerPanel").hidden){
    window.cargarManager();
  }

  if(!ad("app").hidden){
    actualizarChatEmpleado().catch(()=>{});
    cargarNotificaciones().catch(()=>{});
  }

  revisarIdentidad();
},3000);

window.addEventListener("focus",()=>{
  if(!ad("adminPanel").hidden){
    window.cargarAdministracion();
  }
});

document.addEventListener("visibilitychange",()=>{
  if(!document.hidden&&!ad("adminPanel").hidden){
    window.cargarAdministracion();
  }
});
</script>
'''


def construir_html():
    html = original.HTML

    cambios = (
        (
            '<select id="empleadoLogin"><option value="empleado_1">Empleado 1</option><option value="empleado_2">Empleado 2</option></select>',
            '<input id="empleadoLogin" placeholder="Nombre completo o administrador" autocomplete="username">'
        ),
        (
            '<h2>Acceso de demostración</h2>',
            '<h2>Iniciar sesión</h2>'
        ),
        (
            '<label for="empleadoLogin">Cuenta de demostración</label>',
            '<label for="empleadoLogin">Nombre completo (administrador: administrador)</label>'
        ),
        (
            '<p>Elige un empleado ficticio. Cada cuenta tiene contraseña propia.</p>',
            '<p>Administrador: usuario administrador. Empleados: nombre y apellidos.</p>'
        ),
        (
            '<p>Introduce la contraseña mostrada en la consola.</p>',
            '<p>Introduce tu contraseña personal. Administrador de demostración: usuario administrador y contraseña inicial administrador.</p>'
        ),
        (
            '<p id="errorLogin" role="alert"></p>',
            """<p id="errorLogin" role="alert"></p><div class="acciones">
<button id="mostrarActivacion" type="button" class="secundario">Activar cuenta</button>
<button id="mostrarRecuperacion" type="button" class="secundario">Recuperar contraseña</button></div>"""
        ),
        (
            '</main>',
            NOTIFICACIONES_EMPLEADO_HTML
            + MANAGER_HTML
            + INTERNO_EMPLEADO_HTML
            + '</main>'
            + ADMIN_HTML
            + EXTRA_HTML
        ),
        (
            '<div id="listaCasos"></div>',
            '<div id="listaCasos"></div>'
            + AUDITORIA_EMPLEADO_HTML
        ),
        (
            '<span id="usuarioActual">Sin sesión</span>',
            '<span id="usuarioActual">Sin sesión</span><span id="etiquetaRol" class="etiqueta-rol" role="status" aria-live="polite" hidden></span>'
        ),
        (
            'await actualizar();\n        aviso("Sesión iniciada.");',
            'await window.mostrarCuenta(datos);\n        aviso("Sesión iniciada.");'
        ),
        (
            'botones(false, caso.estado === "pendiente");',
            'botones(Boolean(caso.solo_lectura) || !caso.puede_atender, caso.estado === "pendiente");'
        ),
        (
            'caso.ajeno ? "🔒 En atención por " + caso.empleado_nombre : (caso.estado === "pendiente" ? "Pendiente de asignación" : "En atención: tú")',
            """caso.ajeno ? "🔒 En atención por " + caso.empleado_nombre :
         (caso.solo_lectura ? "🔎 Caso de otro empleado · solo lectura" :
         (caso.estado === "pendiente" ? "Pendiente de asignación" : "En atención: tú"))"""
        ),
        (
            'const datos = await peticion("/api/estado");',
            """const datos = await peticion("/api/estado");
        if (identidadEsperada && datos.usuario !== identidadEsperada) {
          desconectarVista("Se cambió la cuenta en otra pestaña. Vuelve a iniciar sesión."); return;
        }"""
        ),
        (
            'elemento("otros").textContent = datos.otros;',
            """elemento("otros").textContent = datos.otros;
        elemento("auditoriaEmpleado").hidden = !datos.permisos.ver_auditoria;
        elemento("managerPanel").hidden = !datos.permisos.gestionar_permisos;
        elemento("usuarioActual").textContent = datos.empleado_nombre;
        mostrarRolEncabezado("empleado", Boolean(datos.permisos.gestionar_permisos));"""
        ),
        (
            '</body>',
            JS_EXTRA + '</body>'
        ),
    )

    for antes, despues in cambios:
        if html.count(antes) != 1:
            raise RuntimeError(
                "La interfaz anterior cambió y requiere "
                "revisar compatibilidad: " + antes[:65]
            )
        html = html.replace(antes, despues, 1)

    estilo = """<style>
    #login {max-width:450px; padding:25px;}
    #login label {display:block; margin:16px 0 7px; font-weight:600;}
    #login input {margin:0 0 12px;}
    #pantallaActivar, #pantallaRecuperar {max-width:500px!important; padding:28px!important;}
    #pantallaActivar label, #pantallaRecuperar label {
      display:block; margin:17px 0 6px; font-weight:600;
    }
    #pantallaActivar input, #pantallaRecuperar input {margin:0 0 8px;}
    .informacion-cuenta {padding:13px; background:#edf5ff; border-radius:9px; line-height:1.6;}
    #admActualizado {color:#47725a;}
    .supervision {border-top:1px solid #dbe5ef; margin-top:20px; padding-top:15px;}
    .supervision .mensajes {height:225px;}
    .info-menor {font-size:12px;color:#526780;}
    .etiqueta-rol {
      display:inline-flex;align-items:center;justify-content:center;
      padding:5px 11px;border-radius:999px;
      font-size:12px;font-weight:700;letter-spacing:.1px;
      border:1px solid rgba(255,255,255,.26);
      color:#edf5ff;background:rgba(255,255,255,.12);
      white-space:nowrap;
    }
    .etiqueta-rol[data-rol="manager"] {
      color:#fff1c7;border-color:#a78bfa;background:#553997;
    }
    .etiqueta-rol[data-rol="administrador"] {
      color:#12253e;border-color:#f9d889;background:#f9d889;
    }
    .etiqueta-rol[data-rol="empleado"] {background:#355371;}
    @media(max-width:600px) {
      header .acciones {flex-wrap:wrap;justify-content:flex-end;}
      .etiqueta-rol {font-size:11px;}
    }
    </style>"""

    html = html.replace("</head>", estilo + "</head>", 1)
    return html.encode("utf-8")


def iniciar_panel(derivacion, gestion, seguridad, clave_inicial_admin):
    html = construir_html()
    csrf_sesiones = {}
    bloqueo = threading.RLock()
    accesos_supervision = {}

    def no_dejar_huerfanos(usuario):
        if any(
            c.get("estado") == "en_atencion"
            and c.get("empleado_id") == usuario
            for c in derivacion.listar_consultas_pendientes()
        ):
            raise PermisoDenegado(
                "Tiene casos abiertos asignados. "
                "Ciérralos o reasígnalos antes."
            )

    class Manejador(BaseHTTPRequestHandler):

        def log_message(self, formato, *args):
            return

        def enviar(self, estado, datos, cookie=None, html_pagina=False):
            contenido = (
                html if html_pagina
                else json.dumps(
                    datos, ensure_ascii=False
                ).encode("utf-8")
            )

            self.send_response(estado)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
                if html_pagina
                else "application/json; charset=utf-8",
            )
            self.send_header("Content-Length", str(len(contenido)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")

            if cookie is not None:
                self.send_header("Set-Cookie", cookie)

            self.end_headers()
            self.wfile.write(contenido)

        def cookie_token(self):
            cookies = SimpleCookie()

            try:
                cookies.load(self.headers.get("Cookie", ""))
            except CookieError:
                return ""

            dato = cookies.get("panel_sesion")
            return dato.value if dato else ""

        def sesion(self):
            token = self.cookie_token()
            cuenta = seguridad.verificar_sesion(token)
            llave = hashlib.sha256(token.encode()).hexdigest()

            with bloqueo:
                csrf = csrf_sesiones.get(llave)

            if not csrf:
                raise AccesoDenegado("Sesión no autorizada.")

            return token, cuenta, csrf

        def leer_json(self):
            try:
                longitud = int(
                    self.headers.get("Content-Length", "0")
                )
            except ValueError as error:
                raise ValueError(
                    "Longitud inválida."
                ) from error

            if not 1 <= longitud <= 8192:
                raise ValueError(
                    "Tamaño de solicitud incorrecto."
                )

            if (
                self.headers.get("Content-Type", "")
                .split(";")[0].strip().lower()
                != "application/json"
            ):
                raise ValueError("Se requiere JSON.")

            datos = json.loads(
                self.rfile.read(longitud).decode("utf-8")
            )

            if not isinstance(datos, dict):
                raise TypeError(
                    "Se esperaba un objeto JSON."
                )

            return datos

        def caso(self, caso_id):
            try:
                caso_id = int(caso_id)
            except (ValueError, TypeError) as error:
                raise ValueError("ID inválido.") from error

            caso = derivacion.obtener_consulta_pendiente(caso_id)

            if caso is None:
                raise ValueError(
                    "Caso no existente o cerrado."
                )

            return caso

        def solo_empleado(self, cuenta):
            if cuenta["rol"] != "empleado":
                raise PermisoDenegado(
                    "Función exclusiva de empleados."
                )

        def solo_admin(self, cuenta):
            if cuenta["rol"] != "administrador":
                raise PermisoDenegado(
                    "Función exclusiva del administrador."
                )

        def datos_panel(self, cuenta, csrf, token):
            permisos = seguridad.permisos_propios(token)
            consultas = derivacion.listar_consultas_pendientes()

            mios = [
                c for c in consultas
                if c.get("estado") == "en_atencion"
                and c.get("empleado_id") == cuenta["usuario"]
            ]

            ajenos = [
                c for c in consultas
                if c.get("estado") == "en_atencion"
                and c.get("empleado_id") != cuenta["usuario"]
            ]

            casos = []

            for c in consultas:
                es_ajeno = (
                    c.get("estado") == "en_atencion"
                    and c.get("empleado_id") != cuenta["usuario"]
                )

                lectura = (
                    es_ajeno
                    and permisos["ver_mensajes_ajenos"]
                )

                casos.append({
                    "id": c["id"],
                    "codigo": derivacion.obtener_codigo_caso(c),
                    "estado": c.get("estado"),
                    "ajeno": es_ajeno and not lectura,
                    "solo_lectura": lectura,
                    "empleado_nombre": (
                        c.get("empleado_id") if es_ajeno else ""
                    ),
                    "resumen": (
                        "Conversación privada de otro empleado"
                        if es_ajeno and not lectura
                        else c.get("resumen", "")
                    ),
                })

            return {
                "csrf": csrf,
                "empleado_nombre": cuenta["nombre"],
                "permisos": permisos,
                "pendientes": sum(
                    c.get("estado") == "pendiente"
                    for c in consultas
                ),
                "en_atencion": sum(
                    c.get("estado") == "en_atencion"
                    for c in consultas
                ),
                "mis_casos": len(mios),
                "otros": len(ajenos),
                "por_responder": sum(
                    bool(c.get("mensajes"))
                    and c["mensajes"][-1].get("origen") == "usuario"
                    for c in mios
                ),
                "casos": casos,
            }

        def datos_admin(self, ruta, token, consulta):
            if ruta == "/api/admin/personal":
                return {
                    "personal": seguridad.listado_detallado(token)
                }

            if ruta == "/api/admin/permisos":
                usuario = parse_qs(consulta).get(
                    "usuario", [""]
                )[0]

                return {
                    "permisos": seguridad.consultar_permisos(
                        token, usuario
                    ),
                    "puede_conceder": (
                        seguridad.permisos_delegables(
                            token
                        )["puede_conceder"]
                    ),
                }

            if ruta == "/api/admin/auditoria":
                return {
                    "eventos": seguridad.obtener_auditoria(
                        token, 30
                    )
                }

            if ruta == "/api/admin/caso":
                identificador = parse_qs(consulta).get(
                    "id", [None]
                )[0]

                try:
                    caso_id = int(identificador)
                except (TypeError, ValueError) as error:
                    raise ValueError(
                        "ID inválido."
                    ) from error

                caso = derivacion.obtener_consulta_pendiente(
                    caso_id
                )

                if caso is None:
                    terminados = derivacion.cargar_lista(
                        derivacion.RUTA_RESUELTAS
                    )

                    caso = next(
                        (
                            c for c in terminados
                            if c.get("id") == caso_id
                        ),
                        None,
                    )

                if caso is None:
                    raise ValueError(
                        "Caso no encontrado."
                    )

                nombres = {
                    p["usuario"]: p["nombre"]
                    for p in seguridad.listado_detallado(token)
                }

                llave_vista = (
                    hashlib.sha256(
                        token.encode()
                    ).hexdigest(),
                    caso["id"],
                )

                registrar_vista = False
                apertura_usuario = (
                    parse_qs(consulta).get(
                        "registrar", ["0"]
                    )[0] == "1"
                )

                with bloqueo:
                    if (
                        apertura_usuario
                        and time.time()
                        - accesos_supervision.get(
                            llave_vista, 0
                        ) >= 60
                    ):
                        accesos_supervision[llave_vista] = time.time()
                        registrar_vista = True

                if registrar_vista:
                    with seguridad.bloqueo, seguridad._conexion() as bd:
                        seguridad._registrar(
                            bd,
                            "supervision_caso",
                            "administrador",
                            str(caso["id"]),
                        )

                return {
                    "id": caso["id"],
                    "codigo": derivacion.obtener_codigo_caso(caso),
                    "estado": caso.get("estado"),
                    "responsable": nombres.get(
                        caso.get("empleado_id"),
                        caso.get("empleado_id") or "Sin asignar",
                    ),
                    "mensajes": caso.get("mensajes", []),
                }

            if ruta == "/api/admin/casos":
                abiertos = derivacion.listar_consultas_pendientes()

                terminados = derivacion.cargar_lista(
                    derivacion.RUTA_RESUELTAS
                )

                nombres = {
                    p["usuario"]: p["nombre"]
                    for p in seguridad.listado_detallado(token)
                }

                casos_abiertos = [
                    {
                        "id": c["id"],
                        "codigo": derivacion.obtener_codigo_caso(c),
                        "estado": c.get("estado"),
                        "empleado_nombre": nombres.get(
                            c.get("empleado_id"),
                            c.get("empleado_id"),
                        ),
                        "resumen": c.get("resumen", ""),
                    }
                    for c in abiertos
                ]

                casos_resueltos = [
                    {
                        "id": c["id"],
                        "codigo": derivacion.obtener_codigo_caso(c),
                        "estado": "resuelta",
                        "empleado_nombre": nombres.get(
                            c.get("empleado_id"),
                            c.get("empleado_id"),
                        ),
                        "resumen": c.get("resumen", ""),
                    }
                    for c in reversed(terminados)
                ]

                return {
                    "pendientes": sum(
                        c.get("estado") == "pendiente"
                        for c in abiertos
                    ),
                    "en_atencion": sum(
                        c.get("estado") == "en_atencion"
                        for c in abiertos
                    ),
                    "resueltos": len(terminados),
                    "casos": casos_abiertos,
                    "casos_resueltos": casos_resueltos,
                }

            raise ValueError(
                "Ruta administrativa incorrecta."
            )

        def do_GET(self):
            ruta = urlparse(self.path)

            if ruta.path == "/":
                self.enviar(
                    200, None, html_pagina=True
                )
                return

            try:
                token, cuenta, csrf = self.sesion()

                if ruta.path == "/api/sesion":
                    datos = {
                        "csrf": csrf,
                        "usuario": cuenta["usuario"],
                        "rol": cuenta["rol"],
                        "empleado_nombre": cuenta["nombre"],
                    }

                elif ruta.path == "/api/estado":
                    self.solo_empleado(cuenta)
                    datos = self.datos_panel(
                        cuenta, csrf, token
                    )
                    datos["usuario"] = cuenta["usuario"]

                elif ruta.path == "/api/notificaciones":
                    self.solo_empleado(cuenta)
                    datos = seguridad.notificaciones_propias(
                        token
                    )

                elif ruta.path == "/api/interno/historial":
                    empleado = parse_qs(
                        ruta.query
                    ).get("empleado", [None])[0]

                    datos = seguridad.historial_interno(
                        token, empleado
                    )

                elif ruta.path == "/api/caso":
                    self.solo_empleado(cuenta)
                    permisos = seguridad.permisos_propios(token)

                    identificador = parse_qs(
                        ruta.query
                    ).get("id", [None])[0]

                    c = self.caso(identificador)

                    mio = (
                        c.get("estado") == "en_atencion"
                        and c.get("empleado_id") == cuenta["usuario"]
                    )

                    ajeno = (
                        c.get("estado") == "en_atencion"
                        and not mio
                    )

                    if (
                        ajeno
                        and not permisos["ver_mensajes_ajenos"]
                    ):
                        raise PermisoDenegado(
                            "Historial de otro empleado. Sin permiso."
                        )

                    datos = {
                        "id": c["id"],
                        "codigo": derivacion.obtener_codigo_caso(c),
                        "estado": c.get("estado"),
                        "usuario_id": (
                            c["usuario_id"]
                            if mio
                            else "Información restringida"
                        ),
                        "mensajes": (
                            c.get("mensajes", [])
                            if mio or ajeno else []
                        ),
                        "solo_lectura": ajeno,
                        "puede_atender": permisos["atender_casos"],
                    }

                elif ruta.path.startswith("/api/admin/"):
                    self.solo_admin(cuenta)
                    datos = self.datos_admin(
                        ruta.path, token, ruta.query
                    )

                elif ruta.path == "/api/manager/personal":
                    datos = {
                        "personal": seguridad.personal_para_manager(
                            token
                        )
                    }

                elif ruta.path == "/api/manager/permisos":
                    usuario = parse_qs(
                        ruta.query
                    ).get("usuario", [""])[0]

                    datos = {
                        "permisos": seguridad.consultar_permisos(
                            token, usuario
                        ),
                        "puede_conceder": (
                            seguridad.permisos_delegables(
                                token
                            )["puede_conceder"]
                        ),
                    }

                elif ruta.path == "/api/auditoria":
                    self.solo_empleado(cuenta)

                    if not seguridad.permisos_propios(
                        token
                    )["ver_auditoria"]:
                        raise PermisoDenegado(
                            "Acceso a auditoría no autorizado."
                        )

                    datos = {
                        "eventos": (
                            seguridad.obtener_auditoria_empleado(
                                token
                            )
                        )
                    }

                else:
                    self.enviar(
                        404, {"error": "Ruta desconocida."}
                    )
                    return

                self.enviar(200, datos)

            except (AccesoDenegado, TokenInvalido):
                self.enviar(
                    401, {"error": "Inicia sesión."}
                )

            except PermisoDenegado as error:
                self.enviar(
                    403, {"error": str(error)}
                )

            except (ValueError, TypeError) as error:
                self.enviar(
                    400, {"error": str(error)}
                )

        def do_POST(self):
            try:
                datos = self.leer_json()

                if self.path == "/api/verificar-codigo":
                    self.enviar(
                        200,
                        seguridad.verificar_codigo(
                            datos.get("codigo"),
                            datos.get("tipo"),
                        ),
                    )
                    return

                if self.path == "/api/activar":
                    usuario = seguridad.activar_con_nombre(
                        datos.get("codigo"),
                        datos.get("nombre"),
                        datos.get("clave"),
                    )

                    nombre = seguridad.nombre_empleado(
                        usuario
                    )

                    self.enviar(
                        200,
                        {
                            "mensaje": "Cuenta activada.",
                            "nombre": nombre,
                        },
                    )
                    return

                if self.path == "/api/recuperar":
                    seguridad.recuperar_con_codigo(
                        datos.get("codigo"),
                        datos.get("clave"),
                    )

                    self.enviar(
                        200,
                        {
                            "mensaje": "Contraseña restablecida."
                        },
                    )
                    return

                if self.path == "/api/login":
                    token = seguridad.iniciar_por_nombre(
                        datos.get("usuario"),
                        datos.get("clave"),
                        origen=self.client_address[0],
                    )

                    cuenta = seguridad.verificar_sesion(token)
                    csrf = secrets.token_urlsafe(24)

                    with bloqueo:
                        csrf_sesiones[
                            hashlib.sha256(
                                token.encode()
                            ).hexdigest()
                        ] = csrf

                    self.enviar(
                        200,
                        {
                            "csrf": csrf,
                            "usuario": cuenta["usuario"],
                            "empleado_nombre": cuenta["nombre"],
                            "rol": cuenta["rol"],
                        },
                        cookie=(
                            f"panel_sesion={token}; "
                            "HttpOnly; SameSite=Strict; Path=/"
                        ),
                    )
                    return

                token, cuenta, csrf = self.sesion()

                if not secrets.compare_digest(
                    self.headers.get(
                        "X-CSRF-Token", ""
                    ),
                    csrf,
                ):
                    raise PermisoDenegado(
                        "Token CSRF incorrecto."
                    )

                with bloqueo:
                    resultado = self.accion(
                        self.path, datos, cuenta, token
                    )

                cookie = (
                    "panel_sesion=; Max-Age=0; "
                    "HttpOnly; SameSite=Strict; Path=/"
                    if self.path == "/api/logout"
                    else None
                )

                self.enviar(
                    200, resultado, cookie=cookie
                )

            except AccesoBloqueado:
                self.enviar(
                    429,
                    {
                        "error": (
                            "Demasiados intentos. Espera unos minutos."
                        )
                    },
                )

            except (AccesoDenegado, TokenInvalido):
                self.enviar(
                    401,
                    {
                        "error": (
                            "Credenciales o código incorrectos."
                        )
                    },
                )

            except PermisoDenegado as error:
                self.enviar(
                    403, {"error": str(error)}
                )

            except (
                ValueError,
                TypeError,
                UnicodeError,
                sqlite3.IntegrityError,
            ) as error:
                self.enviar(
                    400, {"error": str(error)}
                )

        def accion(self, ruta, datos, cuenta, token):
            if ruta == "/api/logout":
                seguridad.cerrar_sesion(token)

                csrf_sesiones.pop(
                    hashlib.sha256(
                        token.encode()
                    ).hexdigest(),
                    None,
                )

                return {
                    "mensaje": "Sesión cerrada."
                }

            if ruta == "/api/interno/enviar":
                return seguridad.enviar_interno(
                    token,
                    datos.get("empleado"),
                    datos.get("mensaje"),
                )

            if ruta == "/api/notificaciones/leer":
                self.solo_empleado(cuenta)
                return seguridad.marcar_notificaciones_leidas(
                    token
                )

            if ruta == "/api/manager/permisos":
                nuevos = datos.get("permisos")
                usuario = datos.get("usuario")

                if (
                    isinstance(nuevos, dict)
                    and nuevos.get("atender_casos") is False
                ):
                    no_dejar_huerfanos(usuario)

                seguridad.guardar_permisos(
                    token, usuario, nuevos
                )

                return {
                    "mensaje": "Accesos delegados guardados."
                }

            if ruta.startswith("/api/admin/"):
                self.solo_admin(cuenta)

                if ruta == "/api/admin/invitar":
                    return seguridad.invitar(token)

                if ruta == "/api/admin/permisos":
                    usuario = datos.get("usuario")
                    nuevos = datos.get("permisos")

                    if (
                        isinstance(nuevos, dict)
                        and not nuevos.get(
                            "atender_casos", True
                        )
                    ):
                        no_dejar_huerfanos(usuario)

                    seguridad.guardar_permisos(
                        token, usuario, nuevos
                    )

                    return {
                        "mensaje": "Accesos guardados."
                    }

                usuario = datos.get("usuario")

                if ruta == "/api/admin/nuevo-codigo":
                    return {
                        "codigo": seguridad.nuevo_codigo(
                            token, usuario, "activacion"
                        )
                    }

                if ruta == "/api/admin/recuperacion":
                    return {
                        "codigo": seguridad.nuevo_codigo(
                            token, usuario, "restablecimiento"
                        )
                    }

                if ruta == "/api/admin/reactivar":
                    return {
                        "codigo": seguridad.nuevo_codigo(
                            token, usuario, "reactivacion"
                        )
                    }

                if ruta == "/api/admin/desactivar":
                    no_dejar_huerfanos(usuario)
                    seguridad.desactivar_empleado(
                        token, usuario
                    )

                    return {
                        "mensaje": "Empleado desactivado."
                    }

                if ruta == "/api/admin/eliminar":
                    no_dejar_huerfanos(usuario)
                    seguridad.eliminar(
                        token, usuario
                    )

                    return {
                        "mensaje": "Empleado eliminado."
                    }

                raise ValueError(
                    "Acción administrativa desconocida."
                )

            self.solo_empleado(cuenta)
            permisos = seguridad.permisos_propios(token)

            if not permisos["atender_casos"]:
                raise PermisoDenegado(
                    "No tienes permiso para atender casos."
                )

            if ruta == "/api/demo/nuevo":
                derivacion.registrar_consulta(
                    "Necesito ayuda con un equipo.",
                    "soporte_tecnico",
                    usuario_id=(
                        "cliente_demo_"
                        + secrets.token_hex(5)
                    ),
                )

                return {
                    "mensaje": "Caso ficticio creado."
                }

            caso = self.caso(datos.get("id"))
            empleado = cuenta["usuario"]

            if ruta == "/api/tomar":
                if caso.get("estado") != "pendiente":
                    raise PermisoDenegado(
                        "Caso ya ocupado."
                    )

                resultado = gestion.procesar_comando_empleado(
                    f"tomar {caso['id']}",
                    empleado,
                )

                actual = derivacion.obtener_consulta_pendiente(
                    caso["id"]
                )

                if (
                    not actual
                    or actual.get("estado") != "en_atencion"
                    or actual.get("empleado_id") != empleado
                ):
                    raise ValueError(
                        resultado.get(
                            "mensaje_empleado",
                            "No se pudo tomar el caso.",
                        )
                    )

                return {
                    "mensaje": "Caso asignado."
                }

            if (
                caso.get("estado") == "en_atencion"
                and caso.get("empleado_id") != empleado
            ):
                raise PermisoDenegado(
                    "Caso de otro empleado: solo lectura, "
                    "incluso con permiso de visualización."
                )

            if ruta == "/api/demo/mensaje":
                if not str(
                    caso["usuario_id"]
                ).startswith("cliente_demo_"):
                    raise PermisoDenegado(
                        "Solo clientes ficticios."
                    )

                derivacion.agregar_mensaje_usuario(
                    caso["usuario_id"],
                    "Tengo otra consulta.",
                )

                return {
                    "mensaje": "Mensaje ficticio recibido."
                }

            if (
                caso.get("estado") != "en_atencion"
                or caso.get("empleado_id") != empleado
            ):
                raise PermisoDenegado(
                    "Este caso no está asignado a ti."
                )

            if ruta == "/api/responder":
                mensaje = datos.get("mensaje")

                if (
                    not isinstance(mensaje, str)
                    or not 1 <= len(mensaje.strip()) <= 1000
                ):
                    raise ValueError(
                        "Escribe un mensaje de 1 a 1000 caracteres."
                    )

                r = gestion.responder_caso(
                    caso["id"], empleado, mensaje.strip()
                )

                if not r.get("enviar_usuario"):
                    raise ValueError(
                        r.get(
                            "mensaje_empleado",
                            "No se pudo responder.",
                        )
                    )

                return {
                    "mensaje": (
                        "Respuesta registrada (sin WhatsApp)."
                    )
                }

            if ruta == "/api/cerrar":
                r = gestion.procesar_comando_empleado(
                    f"cerrar {caso['id']}",
                    empleado,
                )

                if "confirmar" not in r.get(
                    "mensaje_empleado", ""
                ).lower():
                    raise ValueError(
                        r.get(
                            "mensaje_empleado",
                            "No se pudo cerrar.",
                        )
                    )

                final = gestion.procesar_comando_empleado(
                    "si", empleado
                )

                if not final.get("enviar_usuario"):
                    raise ValueError(
                        final.get(
                            "mensaje_empleado",
                            "No se confirmó el cierre.",
                        )
                    )

                return {
                    "mensaje": "Caso cerrado y archivado."
                }

            raise ValueError("Acción desconocida.")

    servidor = ThreadingHTTPServer(
        ("127.0.0.1", PUERTO),
        Manejador,
    )

    print("\n=== J&P · PANEL CUENTAS Y PERMISOS · DEMO ===")
    print(f"Dirección: http://127.0.0.1:{PUERTO}")
    print("Usuario administrador: administrador")

    if clave_inicial_admin is not None:
        print(
            "Contraseña inicial del administrador:",
            clave_inicial_admin,
        )
    else:
        print(
            "Cuenta del administrador existente. "
            "Usa su contraseña actual."
        )

    print(
        "Casos y cuentas persistentes en carpetas "
        "de demostración."
    )
    print("Ctrl+C para cerrar.\n")

    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()


def principal():
    # ==========================================
    # CASOS FICTICIOS PERMANENTES
    # ==========================================

    base = original.PROYECTO / "datos" / "panel_seguro_demo"

    carpeta_datos = base / "datos"
    archivo_pendientes = carpeta_datos / "consultas_pendientes.json"
    archivo_resueltos = carpeta_datos / "consultas_resueltas.json"

    # Crear los casos de ejemplo solo en el primer inicio.
    primer_inicio = not archivo_pendientes.exists()

    base.mkdir(parents=True, exist_ok=True)

    if primer_inicio:
        # Preparar el entorno de demostración.
        original.preparar_entorno(base)
    else:
        # Actualizar módulos, sin borrar las conversaciones.
        for nombre in original.MODULOS:
            shutil.copy2(
                original.PROYECTO / nombre,
                base / nombre,
            )

        config_sistema = base / "config_sistema.py"

        if not config_sistema.exists():
            config_sistema.write_text(
                original.CONFIG_SISTEMA_FICTICIA,
                encoding="utf-8",
            )

        carpeta_datos.mkdir(parents=True, exist_ok=True)

        for archivo in (
            archivo_pendientes,
            archivo_resueltos,
        ):
            if not archivo.exists():
                archivo.write_text(
                    "[]", encoding="utf-8"
                )

    # Configuración ficticia de empleados.
    (base / "config.py").write_text('''
UTC_OFFSET_HORAS = -5
MENSAJE_ATENCION_FINALIZADA = "Atencion finalizada"
MENSAJE_ATENCION_INICIADA = "Atencion iniciada"

def buscar_empleado(numero):
    if isinstance(numero, str) and numero.startswith("empleado_"):
        return {"id": numero, "activo": True}
    return None
''', encoding="utf-8")

    derivacion, gestion = original.cargar_modulos_aislados(base)

    if primer_inicio:
        for indice, pregunta in enumerate((
            "No funciona mi impresora",
            "Necesito soporte técnico",
            "Consulta de mantenimiento",
        ), 1):
            derivacion.registrar_consulta(
                pregunta,
                "soporte_tecnico",
                usuario_id=f"cliente_demo_{indice}",
            )

    # ==========================================
    # BASE DE CUENTAS PERMANENTE
    # ==========================================

    ruta_cuentas = (
        original.PROYECTO
        / "datos"
        / "cuentas_panel_seguro_demo.db"
    )

    seguridad = SeguridadPanel(ruta_cuentas)

    # ==========================================
    # ADMINISTRADOR DE DEMOSTRACIÓN
    # ==========================================

    clave_admin = None

    with seguridad.bloqueo, seguridad._conexion() as bd:
        bd.execute("""
            CREATE TABLE IF NOT EXISTS configuracion_panel_demo (
                clave TEXT PRIMARY KEY,
                valor TEXT NOT NULL
            )
        """)

        administrador = bd.execute("""
            SELECT id, usuario, activo
            FROM usuarios
            WHERE rol='administrador'
        """).fetchone()

        marca = bd.execute("""
            SELECT valor
            FROM configuracion_panel_demo
            WHERE clave='clave_admin_demo_v1'
        """).fetchone()

        if administrador is None:
            cursor = bd.execute("""
                INSERT INTO usuarios
                (usuario, nombre, rol, activo, fecha_creacion)
                VALUES (?, ?, ?, ?, ?)
            """, (
                "administrador",
                "Administrador J&P (demo)",
                "administrador",
                1,
                time.time(),
            ))

            admin_id = cursor.lastrowid

            # Exclusivamente para demostración local.
            # Se guarda mediante hash y sal aleatoria.
            # Esta contraseña deliberadamente no cumple
            # las reglas de seguridad de producción.
            seguridad._guardar_clave(
                bd,
                admin_id,
                "administrador",
            )

            seguridad._registrar(
                bd,
                "administrador_inicial",
                "sistema",
                "administrador",
            )

            bd.execute("""
                INSERT INTO configuracion_panel_demo
                (clave, valor)
                VALUES ('clave_admin_demo_v1', '1')
            """)

            clave_admin = "administrador"
            print("\nAdministrador inicial creado.")

        elif marca is None:
            if administrador["usuario"] != "administrador":
                raise RuntimeError(
                    "Existe un administrador inesperado."
                )

            if not administrador["activo"]:
                raise RuntimeError(
                    "La cuenta administradora está desactivada."
                )

            admin_id = administrador["id"]

            # Migrar una sola vez la contraseña previa.
            seguridad._guardar_clave(
                bd,
                admin_id,
                "administrador",
            )

            bd.execute("""
                UPDATE sesiones
                SET revocada=1
                WHERE usuario_id=?
            """, (admin_id,))

            seguridad._registrar(
                bd,
                "clave_admin_demo_configurada",
                "sistema_local",
                "administrador",
            )

            bd.execute("""
                INSERT INTO configuracion_panel_demo
                (clave, valor)
                VALUES ('clave_admin_demo_v1', '1')
            """)

            clave_admin = "administrador"
            print("\nAdministrador de demostración actualizado.")

        else:
            if administrador["usuario"] != "administrador":
                raise RuntimeError(
                    "Existe un administrador inesperado."
                )

            if not administrador["activo"]:
                raise RuntimeError(
                    "La cuenta administradora está desactivada."
                )

            print("\nAdministrador existente recuperado.")

    # ==========================================
    # INICIAR SERVIDOR LOCAL
    # ==========================================

    iniciar_panel(
        derivacion,
        gestion,
        seguridad,
        clave_admin,
    )


if __name__ == "__main__":
    principal()
