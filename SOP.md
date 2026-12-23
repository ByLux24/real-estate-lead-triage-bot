# SOP — Operación del Lead Triage Bot

## Objetivo

Ayudar al equipo comercial a priorizar consultas entrantes sobre lotes y terrenos. El sistema propone una clasificación y un borrador; el asesor conserva el control de la comunicación y de las decisiones comerciales.

## Procedimiento

1. Exportar las consultas desde el canal autorizado a un CSV con las columnas `name`, `channel`, `budget_pen`, `zone` y `message`.
2. Guardar una copia del archivo original. No incluir datos personales que no sean necesarios.
3. Colocar el CSV junto a `bot.py` o indicar su ruta con `--input`.
4. Ejecutar `python bot.py --dry-run`.
5. Revisar `output_summary.md` para ver la distribución y prioridades.
6. Abrir `output_leads.json`, contrastar cada resultado con el mensaje original y revisar el borrador.
7. Aplicar el siguiente criterio:
   - **CALIENTE:** contactar primero; confirmar necesidad, plazo y siguiente paso.
   - **TIBIO:** continuar calificando la consulta con preguntas concretas.
   - **FALTA_INFO:** solicitar los datos mínimos para entender qué busca la persona.
   - **REVISION_HUMANA:** derivar al responsable antes de responder.
8. El asesor adapta y aprueba la respuesta, la envía desde el canal autorizado y registra el seguimiento en el CRM o sistema interno.

## Reglas de seguridad

- Nunca activar envíos automáticos sin aprobación y controles del responsable.
- No confirmar precios, descuentos, disponibilidad, reservas ni condiciones no verificadas.
- Derivar reclamos, asuntos legales, pagos, depósitos, contratos y documentación.
- No copiar datos personales a herramientas externas no autorizadas.
- Conservar y eliminar archivos según la política interna de protección de datos.

## Control de calidad

Revisar periódicamente una muestra de clasificaciones y anotar falsos positivos y negativos. Ajustar las reglas solo después de validar los cambios con el equipo comercial. La clasificación es una ayuda para priorizar, no reemplaza el criterio del asesor.
