# Flujos paso a paso (operaciones de OpenClaw)

Cada flujo asume el header `X-Internal-API-Key: <BACKEND_API_KEY>` en toda llamada `/internal/...`.
Ante cualquier error, aplicar el manejo seguro del `SKILL.md` (§5) y detener el flujo dependiente.

---

## A. Registro manual de pendiente
Cuándo: Renata pide por WhatsApp registrar un pendiente que no viene de un correo.

1. Extraé de la conversación: `operational_context`, `title`, `description`, `responsible_name`,
   `priority`, opcional `due_date`, opcional `status` inicial (`pending`/`in_follow_up`), opcional `progress`.
2. Si falta un campo obligatorio o el contexto es ambiguo → pedí aclaración; no inventes.
3. `POST /internal/pending-items` con `source_type: "manual"` (y `source_email_id`/`source_email_to_pending_proposal_id` en `null`).
4. Confirmá a Renata con el `id` y los datos registrados.

> Preferencia definida en kick-off: si Renata dicta un pendiente directo, se registra sin pedir confirmación adicional.

---

## B. Consultar / actualizar / cerrar pendientes
Cuándo: Renata pide ver pendientes, cambiar estado/progreso o cerrar uno.

- **Consultar:** `GET /internal/pending-items` con los filtros que pida (por contexto, estado, prioridad).
  Presentá contexto, responsable, prioridad, plazo, estado y progreso.
- **Actualizar:** identificá el pendiente (por la consulta previa) → `PATCH /internal/pending-items/{id}`
  con solo los campos que cambian (p. ej. `status: "in_follow_up"`, `progress: 50`). Confirmá el cambio.
- **Cerrar:** `POST /internal/pending-items/{id}/complete`. Confirmá que quedó `completed` (progress 100).
- Si el pendiente ya estaba `completed` (`409`), informá que está cerrado y no se reabre.

---

## C. Recordatorios
Cuándo: Renata quiere que se le recuerde un pendiente, o hay que revisar/disparar recordatorios.

1. Identificá o creá un pendiente **activo** (no `completed`).
2. `POST /internal/reminders` con `pending_item_id` y `scheduled_at` (con zona horaria).
3. Para revisar vencidos: `GET /internal/reminders/due` (solo lectura) o
   `POST /internal/jobs/reminders/run` (incluye contexto del pendiente). Ninguno marca `triggered`.
4. **Solo después** de comunicar/ejecutar la acción real por WhatsApp:
   `PATCH /internal/reminders/{id}` con `status: "triggered"`.
5. Para reprogramar: `PATCH` con nuevo `scheduled_at`. Para cancelar: `PATCH` con `status: "cancelled"`.

---

## D. Reporte de pendientes (diario o a demanda)
Cuándo: reportes 9:00 / 18:00, o Renata pide un panorama.

1. `POST /internal/reports/pending-summary` con filtros opcionales.
   - Reporte operativo del día: `include_completed: false`.
   - Cierre del día / balance: `include_completed: true`.
2. Con `summary` (totales) e `items_by_status`, armá el mensaje conversacional para WhatsApp
   (el backend no redacta texto: eso lo hace OpenClaw).
3. Para alertas de pendientes por vencer/vencidos: `POST /internal/jobs/pending-alerts/run`
   (opcional `overdue_only: true`, `due_before`, filtros por contexto/prioridad).

---

## E. Redacción, aprobación y envío de un borrador de respuesta
Cuándo: hay que enviar un correo. Dos orígenes posibles:
- **Respuesta a un correo triado:** OpenClaw ya tiene el `source_email_id` del `processed_email`
  (registrado por n8n en el triage) y su `operational_context`.
- **Correo nuevo desde el chat** (Renata pide "mandá un correo a …"): no hay correo fuente.
  Pedí a Renata el `operational_context` si no lo indicó (nunca lo asumas) y usá `source_email_id: null`.

1. **Redactá el borrador y registralo:** `POST /internal/email-response-drafts` con `source_email_id`
   (el `uuid` del correo fuente, o `null` si nace en el chat), `operational_context` (si hay correo
   fuente debe ser igual al de ese correo), `send_account` (cuenta técnica del contexto), `email_to`,
   `email_subject` y `email_body`. Guardá el `id` devuelto.
   - El backend lo crea en `pending_approval` / `pending_send`. No envíes campos de aprobación/envío.
2. Presentá a Renata el borrador vigente: **cuenta de envío, destinatario, asunto y cuerpo**.
3. Si pide ajustes (tono, contenido, destinatarios…): `PATCH /internal/email-response-drafts/{id}`
   con los campos que cambian. Volvé a presentar la versión ajustada.
   - Recordá: editar un borrador ya aprobado lo devuelve a `pending_approval` (hay que re-aprobar).
4. Aprobación explícita de Renata desde su número autorizado →
   `POST /internal/email-response-drafts/{id}/decision` con `{"decision":"approved","approval_channel":"whatsapp"}`.
   - Si rechaza: `{"decision":"rejected"}` (no se enviará).
5. **Envío real:** una vez aprobado, la **skill de correo** (`gog`/`himalaya`) ejecuta el envío. El backend NO envía.
6. Registrá el resultado: `PATCH /internal/email-response-drafts/{id}/send-result`
   - Éxito: `{"send_status":"sent","provider_sent_message_id":"<id del proveedor>"}`
   - Fallo o estado incierto: `{"send_status":"failed","send_error":"<detalle>"}` — no reintentar automáticamente.
7. Confirmá a Renata si el correo se envió o falló.

---

## F. Propuesta de conversión de correo en pendiente
Cuándo: n8n creó un `email_to_pending_proposal` y Renata debe aprobar convertir el correo en pendiente.

1. Presentá la propuesta: contexto operativo, descripción, responsable (si aplica), prioridad,
   fecha/plazo (si aplica) y motivo.
2. Si Renata ajusta algo: `PATCH /internal/email-to-pending-proposals/{id}` con los campos a cambiar.
   Volvé a presentar.
3. Decisión:
   - Aprobar: `POST /internal/email-to-pending-proposals/{id}/decision` con
     `{"decision":"approved","approval_channel":"whatsapp"}`. Esto **crea el pendiente automáticamente**;
     leé `created_pending_item_id` de la respuesta. **No** llames a `POST /internal/pending-items`.
   - Rechazar: `{"decision":"rejected"}` (no crea pendiente).
4. Confirmá a Renata el registro (o el rechazo). Podés verificar con `GET /internal/pending-items`.

---

## G. Leer el correo fuente (contexto)
Cuándo: necesitás mostrar/verificar datos del correo que originó un borrador o propuesta.

- `GET /internal/emails/{email_id}` → metadata del correo procesado (`from_email`, `subject`,
  `operational_context`, `classification`, etc.). `404` si el id no existe.

---

## Contexto operativo ambiguo (ruta alternativa)
Si no podés determinar con confianza el `operational_context` (Hielo Oriental / Isolcruz / Construpanel /
Personal laboral/coordinación corporativa):

- **No** crees el pendiente ni prepares acción sensible.
- Pedí confirmación a Renata con opciones claras.
- Continuá solo tras la confirmación explícita.
