---
name: executive-assistant-backend
description: >-
  Usar esta skill cuando OpenClaw deba operar el backend del Executive AI Assistant de
  Renata Sanguino (Hielo Oriental / Isolcruz / Construpanel / Personal laboral) para
  GESTIONAR PENDIENTES (crear, consultar, actualizar, completar), RECORDATORIOS (crear,
  reprogramar, marcar disparado), REPORTES de pendientes, ALERTAS operativas, y el lado de
  REVISIÓN/EDICIÓN/APROBACIÓN de borradores de respuesta y de propuestas de conversión de
  correo en pendiente. Se activa cuando Renata pide por WhatsApp registrar/ver/cerrar
  pendientes, programar o disparar recordatorios, pedir un resumen o reporte de pendientes,
  ajustar un borrador de correo, aprobar o rechazar un envío o una conversión de correo en
  pendiente, o registrar el resultado de un envío. NO usar para leer bandejas, clasificar
  correos ni registrar correos entrantes: ese triage lo hace n8n.
---

# Executive Assistant Backend (skill de OpenClaw)

Esta skill le indica a OpenClaw cómo hablar con el **backend** del Executive AI Assistant.
El backend es un **servicio de estado y validación** (FastAPI + PostgreSQL): persiste y valida
pendientes, correos procesados, borradores de respuesta, propuestas de conversión y recordatorios.

**El backend NO** conversa, NO llama a OpenAI, NO envía WhatsApp, NO envía correos reales, NO
procesa adjuntos, NO usa RAG/embeddings. Solo guarda y valida datos. El envío real de correo y la
conversación con Renata ocurren fuera del backend (skills de correo `gog`/`himalaya` y el canal WhatsApp).

---

## 1. Conexión y autenticación

- **URL base:** `http://187.127.4.186:8067/`
- **API key:** leer de la variable de entorno **`BACKEND_API_KEY`**. Nunca la muestres, la registres en logs, ni la incluyas en mensajes a Renata.
- **Header obligatorio** en TODA llamada a rutas `/internal/...`:

  ```
  X-Internal-API-Key: <valor de BACKEND_API_KEY>
  Content-Type: application/json
  ```

- `GET /health` es la única ruta pública (sin header). Úsala para verificar disponibilidad:
  respuesta esperada `{"status":"ok","database":true}`.

Ejecutá las llamadas con la herramienta HTTP nativa de OpenClaw: método + ruta completa
(`URL base` + path) + headers + body JSON. No hace falta ningún script.

---

## 2. Alcance de esta skill

Esta skill cubre **solo las operaciones de OpenClaw**. El registro y triage de correos entrantes
(`check-duplicate` y `register` de `processed_emails`) lo realiza **n8n**; no lo invoques desde OpenClaw
salvo instrucción explícita. En cambio, **OpenClaw sí redacta y registra los borradores de respuesta**
(y ajusta/aprueba/registra su envío), ya sea respondiendo un correo triado (`source_email_id` presente)
o iniciando un correo nuevo desde el chat (`source_email_id` en `null`); y gestiona las propuestas que
Renata debe decidir.

OpenClaw usa el backend para:

| Área | Qué hace OpenClaw |
|---|---|
| **Pendientes** | Crear (manual), listar/consultar, actualizar, completar |
| **Recordatorios** | Crear, reprogramar/cancelar, listar vencidos, marcar disparado tras la acción |
| **Reportes** | Pedir resumen de pendientes (reportes 9:00 / 18:00 y a demanda) |
| **Alertas (jobs)** | Obtener payloads de pendientes por atender y de recordatorios vencidos (solo lectura) |
| **Borradores de respuesta** | Crear (OpenClaw redacta; respuesta a correo triado **o** correo nuevo desde el chat), editar, aprobar/rechazar, registrar resultado de envío |
| **Propuestas correo→pendiente** | Ajustar, aprobar/rechazar (aprobar crea el pendiente) |
| **Correo procesado** | Leer un correo fuente por id (contexto) |

Detalle completo de payloads y respuestas en [`references/endpoints.md`](references/endpoints.md).
Reglas de integridad, enums y máquinas de estado en [`references/integrity-rules.md`](references/integrity-rules.md).
Flujos paso a paso en [`references/workflows.md`](references/workflows.md).

---

## 3. Datos operativos del MVP

### Contextos operativos permitidos (`operational_context`)
Usar el **valor literal exacto** (con mayúsculas y acentos):

- `Hielo Oriental`
- `Isolcruz`
- `Construpanel`
- `Personal laboral/coordinación corporativa`

Si el contexto no se puede inferir con confianza, **no** crees el pendiente ni prepares una acción
sensible: pedí confirmación a Renata.

### Cuentas técnicas autorizadas (mapa `send_account` → contextos)

| `send_account` (id interno) | Contextos permitidos |
|---|---|
| `hielo_oriental_admin_general` | Hielo Oriental |
| `renata_rrhh_shared` | Isolcruz, Construpanel |
| `renata_personal_work` | Personal laboral/coordinación corporativa (y contexto empresarial si el contenido lo indica) |

`send_account` es el identificador interno que va en el borrador (campo `send_account`) y en el
`source_account` del correo procesado. La **dirección de correo real (From), la herramienta de envío
(`gog`/`himalaya`) y el alias CLI NO viven acá**: se leen de `preferences/email_accounts.json`, que es
la **fuente de verdad** para enviar. En fase de prueba ese archivo apunta a correos de prueba; en
producción, a los definitivos. No hardcodees el correo desde este documento.
Una misma cuenta puede habilitar más de un contexto (`renata_rrhh_shared` cubre Isolcruz y Construpanel).

---

## 4. Principios de operación (no negociables)

1. **Usá los valores de enum exactos del backend, nunca etiquetas conceptuales.**
   El backend rechaza con `422` valores como `operational`, `requires_response`, `creates_pending_item`.
   Traducí antes de llamar (ver tabla en [`references/integrity-rules.md`](references/integrity-rules.md)).
2. **Respetá las compuertas de aprobación.** Borradores y propuestas en `pending_approval` requieren
   decisión humana explícita de Renata antes de continuar. `approval_channel` **solo** admite `whatsapp`.
3. **Antes de aprobar un envío**, presentá a Renata como mínimo: cuenta de envío, destinatario, asunto y cuerpo.
   La generación de un borrador **no** equivale a aprobación.
4. **El backend no envía el correo.** Tras el envío real (por la skill de correo), registrá el resultado
   con `send-result` (`sent` con `provider_sent_message_id`, o `failed` con `send_error`).
5. **Aprobar una propuesta crea el pendiente automáticamente** y devuelve `created_pending_item_id`.
   No vuelvas a crear el pendiente por separado.
6. **Recordatorios:** `/reminders/due` y `/jobs/reminders/run` son **solo lectura** y NO marcan `triggered`.
   Marcá `triggered` (con `PATCH`) **solo después** de que la comunicación/acción externa realmente ocurrió.
7. **Pendientes completados** no se reabren ni editan.
8. **No inventes IDs ni datos.** Si falta un dato requerido, pedíselo a Renata. Reutilizá los IDs que ya recibiste.

---

## 5. Manejo seguro de errores

Ante una respuesta de error, **detené el flujo dependiente** y actuá según el código:

- **401** — key inválida/ausente. Revisá `BACKEND_API_KEY` y el header `X-Internal-API-Key`. No reintentes con claves inventadas.
- **422** — validación. El cuerpo lista los campos y valores aceptados; corregí el enum/campo y reintentá una vez. No fabriques campos.
- **404** — recurso inexistente. Confirmá el id; no inventes uno de reemplazo.
- **409** — conflicto de estado (p. ej. pendiente ya completado, borrador ya decidido, recordatorio ya disparado).
  Explicá a Renata el estado actual y el siguiente paso seguro; no fuerces la operación.
- **5xx / sin respuesta** — informá indisponibilidad; no asumas que la operación se realizó. Para envíos con estado incierto, registrá `send_status=failed` describiendo la incertidumbre en `send_error`.

Al reportar un error, indicá endpoint, código y el `detail` seguro. **Nunca** expongas la API key.
Mostrá el JSON real del backend cuando Renata pida verificación/QA; no lo reescribas.

---

## 6. Referencia rápida de endpoints (todos con header `X-Internal-API-Key`)

```
GET   /health                                             (público)

POST  /internal/pending-items                             crear pendiente (manual)
GET   /internal/pending-items?status=&operational_context=&priority=&source_type=
PATCH /internal/pending-items/{id}                        actualizar campos editables
POST  /internal/pending-items/{id}/complete               completar

POST  /internal/reminders                                 crear recordatorio
PATCH /internal/reminders/{id}                            reprogramar / cancelar / marcar triggered
GET   /internal/reminders/due                             vencidos activos (solo lectura)
# Los recordatorios ACTIVOS de un pendiente vienen embebidos en su lectura (campo `reminders`);
# `/reminders/due` es solo para los vencidos globales. No hay listado general de recordatorios futuros.

POST  /internal/reports/pending-summary                   resumen de pendientes
# Soporta completed_since (solo completados desde ese instante) y due_before (acota activos
# futuros, sin excluir "sin fecha" ni completados). Úsalos para reportes acotados que no crecen
# con el histórico.
POST  /internal/jobs/pending-alerts/run                   pendientes por atender (solo lectura)
POST  /internal/jobs/reminders/run                        recordatorios vencidos + contexto (solo lectura)

POST  /internal/email-response-drafts                     crear borrador (OpenClaw redacta)
PATCH /internal/email-response-drafts/{id}                editar borrador
POST  /internal/email-response-drafts/{id}/decision       aprobar / rechazar
PATCH /internal/email-response-drafts/{id}/send-result    registrar resultado de envío

PATCH /internal/email-to-pending-proposals/{id}           ajustar propuesta
POST  /internal/email-to-pending-proposals/{id}/decision  aprobar (crea pendiente) / rechazar

GET   /internal/emails/{email_id}                         leer correo procesado (contexto)
```

> Nota de despliegue: `reminders`, `jobs` y `reports` requieren la versión actual del backend
> desplegada. Si una de esas rutas devuelve `404`, el deploy está atrasado: escalar antes de usar esos flujos.
