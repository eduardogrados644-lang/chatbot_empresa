# Base de conocimiento del proyecto J&P Periféricos

Esta carpeta conserva el contexto técnico, los resultados históricos y las decisiones necesarias para continuar el chatbot sin depender de que el usuario vuelva a adjuntar informes.

## Lectura obligatoria para una IA nueva

1. **[CONTEXTO_MAESTRO_IA.md](CONTEXTO_MAESTRO_IA.md)** — visión general, arquitectura, componentes, repositorios, riesgos, decisiones y hoja de ruta.
2. **[REGISTRO_PRUEBAS_Y_ESTADO.md](REGISTRO_PRUEBAS_Y_ESTADO.md)** — pruebas reportadas, alcance real de cada resultado, pendientes y matriz de regresión.

En la raíz también está **[AGENTS.md](../AGENTS.md)**, con las reglas de trabajo que deben respetarse antes de tocar código.

## Cómo mantener esta documentación

- Actualizar estos documentos cuando cambie una arquitectura, estado, decisión o resultado de prueba.
- Añadir fecha, archivos afectados, comando/pasos, resultado y evidencia.
- No convertir un resultado histórico en estado actual sin volver a verificarlo.
- No almacenar credenciales, tokens, datos reales de clientes ni sesiones.
- Mantener explícita la diferencia entre el repositorio original `chatbot_empresa` y el repositorio de colaboración `chatbot_empresa_equipo`.

## Fuentes de esta síntesis

- Informe técnico ampliado de desarrollo y pruebas RAG/IA, corte documental 10/10/2026.
- Registro de pruebas y continuidad técnica, elaborado 17/11/2026.
- Informe de traspaso integral del chatbot, corte 15/11/2026.
- Antecedentes de desarrollo y pruebas compartidos en las conversaciones del proyecto.

Los informes originales contienen resultados reportados; no todos incluyen los logs, comandos o evidencias primarias. Consultar el registro de pruebas para conocer las limitaciones.
