# Modelo de actividades — Que Facemos?

Este documento fija el contrato de datos inicial para la agenda bilingüe de la provincia de Lugo. No presupone un framework ni modifica la web existente.

## Campos mínimos para publicar

- `id`: identificador estable interno.
- `title.gl` y `title.es`: título en gallego y castellano; si solo existe una versión verificada, conservar el original hasta traducir.
- `start_at`: fecha/hora ISO 8601 con zona horaria cuando esté disponible.
- `end_at`: final opcional; obligatorio para cursos de varias sesiones cuando se conozca.
- `municipality`: municipio de la provincia de Lugo.
- `venue`: lugar identificable o indicación explícita de actividad en línea.
- `source_url`: enlace oficial verificable.
- `organizer`: entidad organizadora.
- `status`: `published`, `pending_review`, `cancelled` o `expired`.

## Campos opcionales

`description.gl`, `description.es`, `category`, `audience`, `price`, `registration_url`, `registration_deadline`, `image_url` (máximo una), `last_verified_at`, `source_id`, `sessions`.

## Reglas

1. Publicar solo actividades de Lugo con fecha, lugar y fuente suficientemente verificables; en caso contrario, revisión pendiente.
2. Detectar duplicados comparando título normalizado, fecha, municipio, lugar y enlaces oficiales; actualizar el registro existente en vez de crear uno nuevo.
3. Retirar del listado público actividades terminadas; conservar el histórico para evitar duplicados y detectar recurrencias.
4. Para cursos con varias sesiones, indicar los días y franjas horarias del programa oficial en `sessions` (objetos `date`, `time`, `end_time`), marcarlos individualmente en el calendario y usar la fecha final oficial como referencia de caducidad. Si solo consta el periodo, no inventar sesiones.
5. No publicar automáticamente cancelaciones: marcarlas como `cancelled` y excluirlas del listado público.
6. Los organizadores podrán enviar actividades gratuitamente sin cuenta; los envíos se validarán y moderarán si generan dudas.
7. Una única imagen visual por actividad. Priorizar su foto/cartel autorizado (WebP local, o URL HTTPS con permiso y crédito); conservarla al reimportar. Si no está autorizado insertar la original, enlazarla en la fuente y mostrar miniatura ilustrativa. El formulario futuro admitirá un máximo de 5 MB.
8. La agenda se consulta sin registro. Las cuentas gratuitas opcionales y las funciones sociales quedan para una fase posterior.
9. Usar únicamente servicios gratuitos, sin contratar servicios ni generar costes.

## Fuentes iniciales candidatas

- Xuventude de Lugo.
- Lugo Open Factory: https://www.lugopenfactory.com/es/home/.
- Cursos de extensión de UNED Lugo.

Cada conector deberá comprobar permisos y formato de la fuente, validar fechas y conservar el enlace original antes de publicar.

