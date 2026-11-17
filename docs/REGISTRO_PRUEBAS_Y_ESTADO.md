# Registro de pruebas, estado y regresión

**Corte de consolidación:** 17/11/2026.  
**Importante:** los resultados siguientes son antecedentes documentados del proyecto. No todos incluyen logs, comandos, datasets o evidencia primaria adjunta. No equivalen a certificación independiente ni a aprobación de producción.

## 1. Resultados históricos documentados

| Componente / prueba | Resultado reportado | Alcance y límite |
|---|---:|---|
| Arranque local por consola | Probado | Inicio y recepción básica de mensajes; no prueba IA real |
| Persistencia JSON | Probada | Guardado/recuperación local del prototipo |
| Caché | Probada | Prueba local; revisar aislamiento actual |
| Solicitudes humanas | Probadas en MVP | Registro, estados y prevención de duplicados |
| RAG real / ChromaDB | Probado | En octubre se registraron 25 archivos y 82 chunks |
| Sincronización posterior RAG | Registrada | En otro corte se reportaron 25 documentos y 83 fragmentos |
| Reemplazo documental | Probado | Retiro de omega_b.txt, respaldo y activación de omega_a.txt |
| RAG base | ≈99 % | Métrica reportada; faltan dataset, criterio y logs en el expediente |
| RAG estrés | 97.14 % | Métrica reportada; no generalizar a cualquier consulta |
| Qwen3.5-0.8B | Parcialmente probado | Servidor local y respuesta sencilla tras ajustes |
| SmolLM3 3B Q4_K_M | 144/144 | Batería independiente de IA, no integración de canal |
| Metadatos RAG | 12/12 | Prueba de metadatos tras corrección |
| Suite aislada posterior | 79/79 | Suite aislada; no es prueba conversacional integral |
| Messenger / webhook | Probado en entorno de prueba | Recepción autenticada, envío y saludo; no equivale a WhatsApp |
| Cloudflare Tunnel | Utilizado | Exposición de servicio de prueba; no disponibilidad productiva continua |
| Seguridad de módulos | Aprobaciones anteriores reportadas | El registro no conserva todos los comandos, fechas, casos ni salidas |
| IA local + RAG + validador en chatbot real | Pendiente | Falta prueba reproducible extremo a extremo |
| WhatsApp productivo | Pendiente | Número/cuenta y configuración definitivos no constan como completados |
| Multiusuario/concurrencia | Sin evidencia suficiente | Aislamiento y carga requieren validación |
| Rendimiento/estabilidad IA | Sin evidencia suficiente | Latencia, RAM, CPU, estabilidad y concurrencia |
| Recuperación tras caída IA/red | Sin evidencia suficiente | Requiere prueba controlada |
| Paneles definitivos y permisos | Pendiente de verificación integral | Existen cambios y suites parciales/históricas |
| Stock/precios en tiempo real | Pendiente | No consta conexión a fuente dinámica |
| Despliegue productivo | Pendiente | Docker/nube son etapas posteriores |

## 2. Casos de RAG que no deben perderse

### Caso: ciberseguridad y metadatos
- Se registró que ChromaDB sí recuperaba información de `servicios/ciberseguridad.txt`.
- El chatbot/validador respondía que no había información.
- Causa identificada: el validador conservaba solo el último par `TEMA/TIPO`, perdiendo otros metadatos relevantes.
- Corrección reportada: separar y evaluar las parejas `TEMA/TIPO`.
- Resultados reportados después: 12/12 y 79/79 en suite aislada.
- Instrucción: preservar la corrección. Si se modifica metadatos, filtros, recuperación o validador, ejecutar regresión focalizada.

### Caso: soporte remoto
- Pregunta histórica: “¿Podrías explicarme de manera sencilla qué incluye el servicio de soporte remoto?”
- Respuesta observada: el sistema indicó que no tenía esa información disponible.
- El traspaso señaló que existía documentación relacionada.
- Estado: pendiente de diagnóstico por capas.
- No atribuir automáticamente el problema al modelo o al RAG. Inspeccionar recuperación, clasificación, contexto, validador y respuesta final.

### Caso: OMEGA / garantía
- Se documentó recuperación positiva y plazo de seis días.
- También se señaló posible falso positivo o ranking incorrecto relacionado con el contexto de garantía.
- No usar como prueba de que todas las consultas de garantía funcionan.

## 3. Casos comerciales y límites de información

- Se probaron consultas sobre teléfono, correo, web, soporte y ubicaciones.
- Una prueba previa registró respuesta con la web `https://jypsac.com/` y el teléfono 997 662 381.
- Se informó que no se inventó un precio cuando no había precio disponible.
- Stock, disponibilidad y precios cambian: los documentos estáticos no garantizan inventario en tiempo real.
- No inventar precios ni disponibilidad. Derivar o consultar una fuente dinámica autorizada cuando corresponda.

## 4. Pruebas de seguridad e integración registradas

El registro del 17/11/2026 informó aprobaciones anteriores para:
- `prueba_seguridad_derivacion`
- `prueba_seguridad_sesiones_empleados`
- `prueba_seguridad_gestion_empleados`
- `prueba_seguridad_chatbot`
- `prueba_seguridad_sesiones`
- `prueba_integracion_atencion`
- `prueba_seguridad_cache`

**Limitación:** no se conservaron en ese registro todos los comandos exactos, fecha individual, número de casos ni salida completa. Recuperar evidencia del repositorio, historial o terminal si se necesita auditoría. Repetir solo si hay cambios que justifiquen regresión.

## 5. Matriz recomendada de regresión

Estos casos son recomendaciones pendientes; no presentarlos como ya ejecutados.

| ID | Escenario | Criterio de aprobación |
|---|---|---|
| RAG-01 | Pregunta cuya respuesta está en un documento | Recupera el documento correcto y la respuesta refleja su contenido |
| RAG-02 | Pregunta sobre ciberseguridad | Conserva/evalúa todos los pares TEMA/TIPO y responde con evidencia |
| RAG-03 | Pregunta sin información en la base | Reconoce falta de evidencia; no inventa; deriva si corresponde |
| RAG-04 | Paráfrasis o términos equivalentes | Recupera contenido pertinente |
| RAG-05 | Consulta con varias categorías/metadatos | No pierde temas por quedarse solo con el último par |
| RAG-06 | Pregunta sobre soporte remoto | Recupera el catálogo/documento pertinente y responde fielmente |
| RAG-07 | Consulta de garantía/OMEGA | No selecciona contexto irrelevante ni produce falso positivo |
| IA-01 | Pregunta comercial sin precio publicado | No inventa precios |
| IA-02 | Pregunta que requiere contexto RAG | Respuesta respaldada por el contexto y sin contradicciones |
| IA-03 | Servidor IA apagado o inaccesible | Manejo controlado del error y fallback/derivación prevista |
| INT-01 | Evento webhook válido e inválido | Acepta el válido y rechaza el inválido según autenticación |
| SEG-01 | Empleado intenta acceder a sesión/caso ajeno | Acceso denegado y evento registrado según diseño |
| SEG-02 | Caché con usuarios distintos | No mezcla respuestas ni datos entre usuarios |
| ATN-01 | Se alcanza el límite de fallos antes de derivar | Deriva al humano conforme a configuración |
| ATN-02 | Caso en atención humana | El bot no responde en paralelo |
| GIT-01 | Revisión antes de sincronizar | Cambios locales identificados y respaldados; sin secretos |

## 6. Protocolo obligatorio para registrar pruebas nuevas

Cada prueba debe registrar:
1. Fecha y hora.
2. Responsable o IA que realizó el cambio/prueba.
3. Archivos modificados y motivo.
4. Comando exacto o pasos ejecutados.
5. Datos de prueba (ficticios o no sensibles).
6. Resultado esperado y resultado obtenido.
7. Estado: APROBADA / FALLIDA / PARCIAL / NO EJECUTADA.
8. Evidencia: salida, log o captura sin secretos.
9. Corrección aplicada y regresiones realizadas.
10. Decisión: qué preservar y qué queda pendiente.

## 7. Criterios para no exagerar resultados

- 144/144 corresponde a batería independiente de IA, no a WhatsApp ni al chatbot completo.
- ≈99 % y 97.14 % son métricas RAG reportadas; sin dataset, criterio y logs no son certificación.
- 12/12 y 79/79 son pruebas de metadatos/suite aislada, no 79 conversaciones reales aprobadas.
- Messenger + webhook + túnel + saludo no demuestra WhatsApp productivo ni calidad integral de IA/RAG.
- Pruebas de seguridad aprobadas en ejecuciones pasadas no certifican automáticamente el código actual.
- No sumar porcentajes ni conteos de suites diferentes en una tasa global.
- No marcar como aprobado un caso que no se ejecutó en la versión actual.

## 8. Próxima validación prioritaria

Realizar, con autorización del usuario, una prueba reproducible de extremo a extremo que incluya:
1. Caso con respuesta disponible en documentos.
2. Caso histórico de ciberseguridad con varios pares TEMA/TIPO.
3. Caso histórico de soporte remoto.
4. Caso sin respuesta en la base.
5. Comprobar por separado recuperación, clasificación, contexto, validador, generación y salida/derivación.

No modificar código antes de identificar la capa que falla. Registrar evidencia antes y después de cualquier corrección.
