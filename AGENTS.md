# Instrucciones para futuras IA y colaboradores

Antes de analizar, modificar o probar este repositorio, leer obligatoriamente:

1. [docs/README.md](docs/README.md)
2. [docs/CONTEXTO_MAESTRO_IA.md](docs/CONTEXTO_MAESTRO_IA.md)
3. [docs/REGISTRO_PRUEBAS_Y_ESTADO.md](docs/REGISTRO_PRUEBAS_Y_ESTADO.md)

## Reglas de trabajo

- Este repositorio es el repositorio original: `eduardogrados644-lang/chatbot_empresa`. No confundirlo con `chatbot_empresa_equipo`, que es el repositorio de colaboración.
- Inspeccionar primero el estado real del código, las ramas, los commits y los archivos. La documentación describe antecedentes, no sustituye la verificación del estado actual.
- No asumir que una prueba histórica sigue aprobada después de cambios en el componente.
- No presentar pruebas aisladas como certificación del chatbot completo ni afirmar que una integración funciona de extremo a extremo sin evidencia.
- Preservar las correcciones del validador de metadatos RAG que evalúa todas las parejas `TEMA/TIPO`; no volver a reducirlas a un único tema.
- Diagnosticar por separado recuperación RAG, clasificación, contexto, validador, generación y respuesta final.
- No borrar, regenerar ni cambiar la colección RAG, sus documentos, metadatos o el selector de colección sin inspeccionar primero su estado y respaldos.
- Revisar `datos/rag_activo.json` antes de cualquier operación relacionada con la colección activa.
- No ejecutar pruebas, comandos destructivos, cambios de código, despliegues ni operaciones de Git que alteren el trabajo sin autorización explícita del usuario.
- Antes de cualquier sincronización Git: revisar `git status`, `git diff`, ramas y remotos. No usar `git add .`, reset, checkout destructivo, merge o push masivo sin autorización.
- No sobrescribir cambios locales ni descartar archivos nuevos. No asumir que GitHub contiene todo el trabajo que existe en la laptop.
- Trabajar un archivo a la vez cuando se modifique código. Explicar el motivo y entregar el archivo completo listo para copiar cuando el usuario lo solicite.
- No subir secretos, tokens, claves, contraseñas, archivos `.env`, sesiones, bases de datos reales, datos personales o credenciales de Meta.
- Distinguir claramente entre implementado, probado, probado parcialmente, reportado históricamente, propuesto y pendiente.
- Registrar cada prueba nueva con fecha/hora, responsable, archivos y motivo, comando/pasos, datos de prueba no sensibles, resultado esperado/obtenido, estado y evidencia.
- No añadir dependencias innecesarias ni cambiar arquitectura sin justificar compatibilidad con el proyecto existente.
- Prioridad actual: cerrar y reproducir el flujo real consulta → RAG → clasificación/metadatos → validador → IA local → respuesta o derivación humana.

## Regla de honestidad técnica

Si no hay logs, comandos, capturas o código actual que respalden una afirmación, indicar expresamente «no consta» o «pendiente de verificar». Esta documentación es una guía de continuidad, no una certificación de producción.
