# Entrega 01 — Propuesta de integración selectiva

**Fecha:** 2026-11-19  
**Origen:** `chatbot_empresa_equipo`, commit `1c1646a6b34d3b41056311a9e83ba4fd22a7bfbb` de `desarrollo-equipo`.  
**Destino:** rama de propuesta basada en `chatbot_empresa/desarrollo/paneles-finales`, commit `8cda74b636de4f6868e9da3caec3bad8d95a4e3c`.  
**Estado:** PREPARADO PARA REVISIÓN, **NO fusionado** en `desarrollo/paneles-finales` ni en `main`.

## Archivos incluidos

**Nuevos:**
- `servicios/procesador_modular.py`
- `pruebas/test_integracion_documentos_rag.py`
- `pruebas/verificar_documentos.py`
- `pruebas/prueba_regresion_intenciones.py`
- `pruebas/prueba_integracion_whatsapp_aislada.py`

**Actualizados desde el equipo:**
- `generar_embeddings.py`
- `detector_conflictos.py`
- `sincronizador.py`
- `servicios/detector_intencion.py`
- `pruebas/prueba_integracion_rag_real.py`
- `pruebas/prueba_seguridad_sincronizacion.py`

**Dependencias:** se agregaron `pypdf`, `python-docx` y `openpyxl` al `requirements.txt` EMPRESARIAL conservando todas las dependencias previas.

## Archivos y funcionalidades excluidos

**No se reemplazan ni copian de equipo:** `main.py`, `servicios/rag.py` (personalizado en la copia local con catálogo general), `chatbot.py`, `canales/whatsapp.py`, `canales/messenger.py` (local, aún no publicado), paneles `panel_*.py`, `seguridad_cuentas_demo.py`, cuentas, sesiones y derivaciones.

**Tampoco se trasladan:** `.gitignore`, `pruebas/verificar_integracion.py`, `pruebas/verificar_sistema.py`, configuración real, conocimiento empresarial, datos y sesiones, base ChromaDB, modelos, secretos, IA y RAG reales, Docker, scripts de demostración ni workflows de la copia del equipo.

El criterio de entrega es una **lista positiva de archivos**, nunca copia completa ni mezcla de historias de Git entre los dos repositorios.

## Evidencias y limitaciones

- [PR de preparación en equipo](https://github.com/eduardogrados644-lang/chatbot_empresa_equipo/pull/7) con manifiesto y registro de pruebas locales, a la espera de su revisión/CI.
- [CI anterior de equipo](https://github.com/eduardogrados644-lang/chatbot_empresa_equipo/actions/runs/44402231978) y [Docker de demostración](https://github.com/eduardogrados644-lang/chatbot_empresa_equipo/actions/runs/44402232046), ambos correctos para sus respectivos alcances.
- En la copia local se reportaron 27/27 pruebas documentales/sincronización, 10/10 intenciones/WhatsApp, 17/17 consultas de servicios, 1/1 prueba de RAG real con ChromaDB y verificación del sistema correcta.
- **Advertencia:** esos resultados se obtuvieron sobre una copia local con modificaciones sin publicar; no certifican automáticamente esta rama de GitHub. La IA seguía en modo temporal.
- Messenger solo pasó comprobaciones simuladas locales y queda fuera de la entrega; no se validó conexión real con Meta.

## Condiciones para aprobar un merge

1. Revisar el diff del PR y asegurarse de que solo contiene los archivos anteriores.
2. Obtener las verificaciones de la versión exacta en verde.
3. Ejecutar la batería de regresiones sobre una copia aislada del código empresarial actualizado, conservando las modificaciones locales existentes y sin tocar datos empresariales reales.
4. Comprobar compatibilidad con catálogo general RAG, paneles, sesiones y derivación humana.
5. Revisar límites de tamaño y errores de documentos antes de uso productivo.
6. **No ejecutar `main.py` ni el sincronizador real en la base de producción durante el ensayo.**
7. La fusión de este PR y cualquier modificación de `empresa/main` requieren aprobación explícita del responsable.
