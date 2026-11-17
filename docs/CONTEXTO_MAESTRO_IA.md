# Contexto maestro del chatbot — J&P Periféricos S.A.C.

**Propósito:** permitir que una IA o colaborador futuro comprenda el proyecto, sus decisiones, avances, limitaciones y prioridades leyendo el repositorio, sin pedir repetidamente los informes de transferencia.

**Última consolidación documental:** 17/11/2026.  
**Estado:** síntesis de antecedentes; verificar siempre el código y la configuración actuales antes de actuar.

---

## 1. Identidad y alcance

El proyecto busca construir una plataforma empresarial de atención al cliente para J&P Periféricos S.A.C. No es solamente un chatbot de preguntas frecuentes. Incluye:

- Conversación con clientes.
- Recuperación de conocimiento empresarial mediante RAG.
- Generación de respuestas con IA local.
- Validación para reducir respuestas no respaldadas.
- Derivación a atención humana y seguimiento de casos.
- Sesiones, caché y persistencia.
- Panel administrativo y paneles de empleados.
- Integración de canales y webhooks.
- Preparación futura para operación multiusuario y despliegue.

El canal comercial objetivo identificado en los informes es WhatsApp. Messenger se utilizó como integración experimental. No confundir ambos.

## 2. Repositorios y protección del trabajo

### Repositorio original

- `eduardogrados644-lang/chatbot_empresa`
- Repositorio privado.
- Rama principal identificada en la revisión documental: `main`.
- Es el repositorio original al que pertenece esta documentación.

### Repositorio de colaboración

- `eduardogrados644-lang/chatbot_empresa_equipo`
- Repositorio separado para colaboración e infraestructura.
- No es el repositorio original. No subir documentación aquí cuando el usuario solicite trabajar sobre el original.

### Antecedentes de ramas y cambios

El traspaso del 15/11/2026 registró en el repositorio original:
- `main`, con commit reportado `f3d76745` (23/10/2026).
- `desarrollo/paneles-finales`, con commit reportado `8cda74b` (25/10/2026), tres commits por delante de main en aquel corte.
- Seis archivos modificados localmente y dos archivos nuevos en aquel momento.

Los seis archivos modificados reportados fueron:
- `panel_admin_tablerv2.py`
- `panel_empleado_chatwoot.py`
- `panel_empleados_seguro_demo.py`
- `prueba_seguridad_panel.py`
- `seguridad_cuentas_demo.py`
- `servicios/rag.py`

Los dos archivos nuevos reportados fueron:
- `canales/messenger.py`
- `conocimiento/servicios/catalogo_general.txt`

Estas rutas y estados son históricos, no una afirmación sobre el estado actual de GitHub o de la laptop. Verificar con `git status`, `git diff`, ramas y remotos. No sobrescribir ni descartar trabajo local.

**Protección especial:** `datos/rag_activo.json` fue identificado como selector de colección RAG activa. No borrarlo ni cambiarlo sin inspeccionar y respaldar.

## 3. Arquitectura funcional conocida

La arquitectura se ha descrito como modular, con componentes para:

- Entrada y coordinación conversacional: `main.py`, `chatbot.py`.
- Normalización, configuración e intención: módulos de normalización/configuración y detección de intención.
- Sesiones y caché: persistencia y recuperación de información de conversaciones.
- IA: adaptadores temporal y real, con fachada prevista para desacoplar el modelo.
- RAG: preparación documental, embeddings, indexación, recuperación y versionado.
- Atención humana: solicitudes, estados, asignación y prevención de duplicados.
- Canales: webhook y adaptadores de mensajería.
- Interfaz: panel administrativo y paneles de empleados.

Nombres de módulos registrados en distintos cortes:
- `servicios/ia_temporal.py`
- `servicios/ia_real.py`
- `servicios/ia.py`
- `servicios/rag.py`
- `servicios/rag_real.py`
- `servicios/rag_temporal.py`
- `servicios/versionado_rag.py`
- `generar_embeddings.py`
- `canales/messenger.py`

No asumir que todas las rutas siguen iguales: inspeccionar el árbol actual del repositorio.

## 4. IA local

Modelos registrados históricamente:

1. **Qwen3.5-0.8B-GGUF Q4_0**
   - Ejecutado con llama.cpp/llama-server.
   - Endpoint local reportado: `127.0.0.1:8080`.
   - Contexto registrado de 2048 tokens.
   - Se documentó una primera respuesta compleja insatisfactoria y uso de fallback temporal.
   - Después se ajustó la configuración, incluyendo `--reasoning off` y límite de respuesta.

2. **SmolLM3 3B Q4_K_M**
   - Registrado posteriormente como modelo local usado con llama.cpp/llama-server.
   - Se reportó una batería independiente de 144/144 pruebas satisfactorias.
   - No interpretar esa batería como prueba de WhatsApp, multiusuario ni funcionamiento integral.

El registro del 17/11/2026 identifica SmolLM3 como último modelo conocido, pero exige verificar la configuración, ruta, versión, endpoint, parámetros y logs actuales antes de asumir que sigue activo.

## 5. RAG y conocimiento empresarial

Tecnología y parámetros documentados:
- ChromaDB.
- Colección predeterminada reportada: `empresa_kb`.
- Selector de colección: `leer_coleccion_activa()`, con valor registrado en `datos/rag_activo.json`.
- Embeddings: `paraphrase-multilingual-MiniLM-L12-v2`.
- Recuperación híbrida registrada: 40 % semántica y 60 % léxica.
- Hasta 30 candidatos y máximo 3 resultados finales, según registro del 17/11/2026.

En una sincronización del 02/10/2026 se documentaron 25 archivos y 82 fragmentos. En el traspaso del 15/11/2026 se mencionaron 25 documentos y 83 fragmentos. Son conteos de cortes/ejecuciones diferentes; verificar el índice actual y no forzar una cifra única.

Se documentó reemplazo de documentos:
- `omega_b.txt` retirado del conjunto activo.
- Respaldo de la versión anterior.
- `omega_a.txt` quedó activo.
- Reconstrucción/actualización del índice.
- Una consulta OMEGA devolvió un resultado positivo y un plazo de seis días, pero se advirtió posible falso positivo o ranking incorrecto en el contexto de garantía.

### Corrección crítica de metadatos

El registro del 17/11/2026 describe un fallo confirmado:
- ChromaDB recuperaba contenido de `servicios/ciberseguridad.txt`.
- El validador conservaba solamente el último par `TEMA/TIPO` (ejemplo: `seguridad_electronica`).
- El contenido de ciberseguridad podía estar recuperado, pero el chatbot/validador respondía que no había información.
- La corrección separó y evaluó las parejas `TEMA/TIPO`.
- Se reportaron 12/12 casos correctos y una suite aislada posterior de 79/79.

**No revertir esta corrección.** No volver a reducir todos los metadatos a un solo tema. Si cambia recuperación, filtros, metadatos o validador, ejecutar regresión específica.

### Diagnóstico por capas

Cuando el bot diga que no tiene información, no concluir automáticamente que el RAG falló. Revisar por separado:
1. Clasificación de intención/categoría.
2. Recuperación de fragmentos.
3. Metadatos y filtros.
4. Construcción del contexto.
5. Validación de evidencia.
6. Generación de IA.
7. Respuesta final o derivación.

El caso de soporte remoto documentado en el traspaso de noviembre —pregunta sobre qué incluye el servicio de soporte remoto y respuesta de falta de información pese a existir documentación relacionada— sigue siendo un caso que merece diagnóstico por capas. No asumir que es el mismo fallo de metadatos de ciberseguridad.

## 6. Catálogo empresarial documentado

El traspaso registró diez categorías/servicios en el catálogo:
- Soporte TI.
- Soporte remoto.
- Soporte presencial.
- Help Desk.
- Ingeniería de hardware.
- Recuperación de datos.
- Redes y comunicaciones.
- Reparación de impresoras.
- Ciberseguridad.
- Seguridad electrónica.

El catálogo y los documentos activos deben inspeccionarse antes de afirmar que estos contenidos siguen vigentes o completos.

## 7. IA + RAG + validador: flujo objetivo

Flujo previsto:
1. El cliente envía una consulta.
2. El sistema clasifica la intención.
3. El RAG recupera fragmentos y metadatos.
4. Se comprueba que el contexto respalde la respuesta.
5. La IA local redacta usando el contexto.
6. Se valida la salida.
7. Se responde o se deriva a un empleado.

El validador se describe como **fail-closed**: si no hay evidencia suficiente, no autorizar una respuesta afirmativa basada únicamente en la generación del modelo. Debe reconocer falta de información y derivar cuando corresponda.

La validación integral de este flujo real seguía pendiente en el registro del 17/11/2026. Es la prioridad técnica principal.

## 8. Atención humana

Estados de solicitudes documentados:
`pendiente → en_atencion → resuelta` (en otros cortes se registró `cerrado` como estado de panel; verificar contrato actual).

Comportamientos previstos/probados en el MVP:
- Crear solicitud cuando falta información o se requiere intervención.
- Evitar duplicados si el usuario ya tiene un caso abierto.
- Devolver el código del caso existente.
- Permitir que un empleado tome y cierre/resuelva el caso.
- Evitar que el bot siga contestando cuando el caso está siendo atendido por una persona.

La integración completa entre todos los canales, estados y paneles requiere verificación.

## 9. Canales e infraestructura

### Messenger
Se documentó un webhook experimental:
- Dirección local reportada: `127.0.0.1:8788/webhook/messenger`.
- Verificación GET de Meta.
- Validación POST HMAC SHA256.
- Deduplicación temporal.
- Cola en memoria (capacidad histórica reportada: 30).
- Integración con IA/RAG y Graph API.
- Pruebas de recepción y envío en entorno de prueba.

Limitación: la cola en memoria no es durable; trabajos pueden perderse si cae el proceso. El flujo experimental no equivale a integración completa de atención humana ni a WhatsApp productivo.

### Cloudflare Tunnel
Se utilizó un túnel para exponer el servicio de prueba. Una URL temporal registrada en el traspaso fue `https://zinc-discussion-fields-slides.trycloudflare.com`, pero no asumir que continúa activa.

Se consideró un túnel nombrado y subdominio `bot.jypsac.com`. No cambiar DNS, nameservers ni registros de `jypsac.com` sin aprobación expresa: puede afectar la web comercial y el correo. Una URL fija tampoco mantiene encendida la laptop.

### WhatsApp
WhatsApp Cloud API y la integración productiva con el número/cuenta definitivos quedaron pendientes. Messenger no demuestra que WhatsApp esté listo.

## 10. Paneles, roles y seguridad

Archivos de paneles/seguridad registrados en el traspaso:
- `panel_admin_tablerv2.py`
- `panel_empleado_chatwoot.py`
- `panel_empleados_seguro_demo.py`
- `prueba_seguridad_panel.py`
- `seguridad_cuentas_demo.py`

Requisitos y problemas históricos:
- Roles y permisos diferenciados.
- Aislamiento de sesiones entre empleados.
- Sesiones y cierre de sesión.
- Visor y orden de conversaciones.
- Estados y asignación de casos.
- Notificaciones reales y estado en línea.
- Separar panel demo del panel definitivo.
- Retirar acciones de demostración como “simular mensaje” de la versión final.
- Acceso privado de propietario para alternar vistas, no compartido con otros usuarios.
- Alias de empleado para iniciar sesión y nombre completo en interfaz.

El registro de pruebas informa suites de seguridad aprobadas en ejecuciones anteriores, pero no aporta todos los comandos, logs, fechas ni conteos. No afirmar que todos los paneles finales están certificados.

## 11. Persistencia, rendimiento y equipo

- El prototipo usó archivos JSON para datos, caché y solicitudes.
- Para operación multiusuario debe evaluarse persistencia de producción y consistencia transaccional.
- La concurrencia, aislamiento de sesiones, recuperación ante caída y estabilidad bajo carga no tienen evidencia integral suficiente.
- El hardware descrito en el traspaso fue Lenovo IdeaPad 320, Intel i5-7200U, 4 GB RAM y Windows 10.
- Ejecutar a la vez modelo local, embeddings, ChromaDB, webhook y paneles puede ser limitado en ese equipo.
- Medir RAM, CPU, latencia y concurrencia antes de seleccionar hosting o arquitectura definitiva.

## 12. Procesamiento documental

Se registró `servicios/procesador_modular.py` para TXT, MD, PDF, DOCX, XLSX, CSV y JSON. Se señalaron mejoras pendientes de robustez: límites de tamaño/tiempo, PDF sin texto, tablas, rutas seguras y validación de entradas. Verificar código actual antes de implementar cambios.

## 13. Repositorio de equipo e infraestructura

El traspaso registró un PR #5 en `chatbot_empresa_equipo`, relacionado con Docker/infraestructura:
- Dockerfile Python 3.13 slim.
- Usuario no privilegiado.
- Docker Compose.
- Volúmenes separados.
- Datos ficticios.
- CI y guía.

Se reportó un error NameError en integración documental el 06/11/2026 y checks de núcleo, documentación y Docker correctos en una rama de infraestructura el 13/11/2026. El PR se registró abierto al corte. Verificar estado actual antes de tomar decisiones. No mezclar estos antecedentes con el repositorio original.

## 14. Hoja de ruta consolidada

### P0 — antes de ampliar funciones
1. Proteger cambios locales y verificar ramas/estado Git.
2. Reproducir el flujo real consulta → RAG → metadatos → validador → IA → respuesta.
3. Resolver los casos históricos de ciberseguridad y soporte remoto.
4. Probar una consulta cuya respuesta no exista y confirmar que no inventa.
5. Verificar derivación y bloqueo de respuestas del bot durante atención humana.
6. Preservar seguridad de sesiones, roles y caché.

### P1 — completar producto
1. Integrar WhatsApp de forma productiva y probar extremo a extremo.
2. Consolidar paneles definitivos y permisos.
3. Implementar persistencia adecuada para operación multiusuario.
4. Conectar fuente confiable de stock y precios dinámicos.
5. Hacer durable la cola de mensajes y definir reintentos/idempotencia.
6. Robustecer el procesador documental.
7. Completar respaldos, trazabilidad y logs.

### P2 — operación
1. Medir carga, latencia, memoria y concurrencia.
2. Preparar despliegue reproducible y monitorización.
3. Probar recuperación ante fallos de IA, red y almacenamiento.
4. Evaluar adaptación móvil cuando el usuario lo solicite.
5. Revisar privacidad, seguridad y cumplimiento antes de producción.

## 15. Criterio para declarar producción

No declarar el proyecto listo para producción hasta que exista evidencia reproducible de:
- Flujo real RAG + IA + validador con casos positivos, paráfrasis y consultas sin respuesta.
- Respuestas fieles a documentos y sin inventar datos.
- Derivación humana correcta y ausencia de respuestas paralelas del bot.
- WhatsApp real probado de extremo a extremo.
- Sesiones, roles y aislamiento de datos.
- Concurrencia, persistencia, colas y recuperación ante fallos.
- Rendimiento, logs, respaldos y despliegue reproducible.
- Pruebas de aceptación con usuarios/empleados.

---

**Regla final:** esta documentación representa lo conocido hasta el 17/11/2026. El código, los logs y la configuración presentes en el repositorio y entorno de ejecución tienen prioridad para describir el estado actual. Cuando no exista evidencia, escribir “no consta” o “pendiente de verificar”.
