# Contratos de endpoints (operaciones de OpenClaw)

Todas las rutas `/internal/...` requieren el header `X-Internal-API-Key: <BACKEND_API_KEY>` y
`Content-Type: application/json`. Prefijar con la URL base `http://187.127.4.186:8067`.

Los cuerpos usan `extra="forbid"`: **enviar un campo no listado provoca `422`**. Fechas de calendario
en formato `YYYY-MM-DD`. Timestamps con zona horaria (ISO 8601, p. ej. `2026-07-03T10:00:00-04:00`).

---

## Salud

### `GET /health` (público, sin header)
Respuesta: `{"status":"ok","database":true}`

---

## Pendientes (`pending_items`)

### `POST /internal/pending-items` — crear pendiente
Para pendientes que OpenClaw crea manualmente, usar `source_type: "manual"`.

Cuerpo:
```json
{
  "operational_context": "Hielo Oriental",
  "title": "Validar stock de hielo",
  "description": "Confirmar disponibilidad para el pedido del viernes.",
  "responsible_name": "Renata",
  "priority": "high",
  "status": "pending",
  "progress": 0,
  "due_date": "2026-07-10",
  "source_type": "manual",
  "source_email_id": null,
  "source_email_to_pending_proposal_id": null
}
```

Reglas:
- `status` por defecto `pending`; **no** puede crearse `completed` (usar `/complete`). Válidos al crear: `pending`, `in_follow_up`.
- `progress`: entero 0–100 (defecto 0).
- `title`, `description`, `responsible_name`: obligatorios y no vacíos.
- `source_type="manual"` ⇒ `source_email_id` y `source_email_to_pending_proposal_id` deben ser `null`.
- `source_type="email"` ⇒ `source_email_id` obligatorio (esto normalmente lo maneja la aprobación de una propuesta, no OpenClaw).
- `due_date` opcional (`null` si no aplica).

Respuesta `201`: objeto pendiente completo (agrega `id`, `created_at`, `updated_at`, `completed_at`, y `reminders`).

**Campo `reminders` (en toda lectura de pendiente).** Cada pendiente devuelto por `POST`, `GET`, `PATCH`
y `/complete` incluye sus **recordatorios activos** embebidos (solo `status = active`; los disparados y
cancelados no aparecen). Forma:
```json
"reminders": [
  { "id": "uuid", "scheduled_at": "2026-07-14T09:00:00-04:00", "status": "active" }
]
```
Usalo para mostrar los recordatorios de un pendiente y para saber, al cambiar la fecha, qué recordatorio
ofrecer reprogramar. Si el pendiente no tiene recordatorios activos, viene `[]`.

### `GET /internal/pending-items` — listar
Query params opcionales (todos filtran; combinables):
- `status` = `pending` | `in_follow_up` | `completed`
- `operational_context` = uno de los 4 contextos
- `priority` = `high` | `medium` | `low`
- `source_type` = `manual` | `email`

Respuesta `200`: lista de pendientes (cada uno con su `reminders` activo embebido).

> **Límites de esta consulta (el agente los suple del lado cliente):**
> - **No excluye completados:** si no filtrás por `status`, vienen también los `completed`. Descartalos salvo que Renata los pida (criterio S2-02).
> - **No hay filtro por fecha/rango ni por responsable:** "hoy", "esta semana", "vencidos", "mañana" no existen como parámetro. Traé la lista y agrupá/filtrá por `due_date` o `responsible_name` vos.
> - **`status` acepta un solo valor:** para "activos" (pending + in_follow_up) hacé 2 llamadas o traé todo y descartá `completed`.
> - **Orden fijo por `created_at` (desc):** no viene ordenado por vencimiento ni urgencia; reordená vos.
> - **`reminders` incluye solo los activos:** no asumas que ahí ves disparados o cancelados.
>
> Para resúmenes/reportes conviene `POST /internal/reports/pending-summary` (ese sí excluye completados por defecto y agrupa por estado).

### `PATCH /internal/pending-items/{id}` — actualizar
Cuerpo (todos los campos opcionales; solo enviar los que cambian):
```json
{
  "operational_context": "Isolcruz",
  "title": "…",
  "description": "…",
  "responsible_name": "…",
  "priority": "medium",
  "status": "in_follow_up",
  "progress": 50,
  "due_date": "2026-07-15"
}
```
Reglas:
- No se pueden modificar campos de origen (`source_type`, `source_email_id`, `source_email_to_pending_proposal_id`).
- Si el pendiente ya está `completed`: cualquier PATCH devuelve **`409`** (no se reabre ni edita).
- Enviar `status: "completed"` en el PATCH completa el pendiente: fija `progress=100` y `completed_at`.
  (Equivale a `/complete`; preferí `/complete` para cerrar.)
- `progress` fuera de 0–100 ⇒ `422`.

Respuesta `200`: pendiente actualizado.

### `POST /internal/pending-items/{id}/complete` — completar
Sin cuerpo. Fija `status="completed"`, `progress=100`, `completed_at`.
- Si ya estaba completado ⇒ **`409`**.

Respuesta `200`: pendiente completado.

---

## Recordatorios (`reminders`)

### `POST /internal/reminders` — crear
```json
{
  "pending_item_id": "8f3c…uuid",
  "scheduled_at": "2026-07-08T08:00:00-04:00"
}
```
Reglas:
- `scheduled_at` debe incluir zona horaria.
- El pendiente debe existir (**`404`** si no) y **no** estar `completed` (**`409`** si lo está).
- El recordatorio nace `status="active"`, `triggered_at=null`.

Respuesta `201`: recordatorio.

### `PATCH /internal/reminders/{id}` — reprogramar / cambiar estado
```json
{
  "scheduled_at": "2026-07-09T08:00:00-04:00",
  "status": "triggered"
}
```
Reglas:
- Ambos campos opcionales.
- `status`: `active` | `triggered` | `cancelled`.
- `status="triggered"` fija `triggered_at` automáticamente (marcar **solo** tras la comunicación/acción real).
- `status="cancelled"` desactiva el recordatorio.
- Si el recordatorio ya está `triggered` ⇒ **`409`** (no se actualiza).
- Si ya está `cancelled` ⇒ **`409`** (no se reactiva ni dispara).

Respuesta `200`: recordatorio.

### `GET /internal/reminders/due` — vencidos activos (solo lectura)
Sin cuerpo. Devuelve la **lista** de recordatorios `active` cuya `scheduled_at <= ahora`.
- Puede devolver una lista vacía `[]`.
- **No** marca ninguno como `triggered`.

---

## Reportes (`reports`)

### `POST /internal/reports/pending-summary` — resumen de pendientes
```json
{
  "operational_context": "Hielo Oriental",
  "responsible_name": "Renata",
  "priority": "high",
  "include_completed": false,
  "completed_since": "2026-07-06T00:00:00-04:00",
  "due_before": "2026-07-20"
}
```
Todos los filtros son opcionales.
- `include_completed` por defecto `false` (excluye completados).
- `completed_since` (timestamp con zona horaria): solo tiene efecto si `include_completed=true`. Acota el grupo `completed` a los que se completaron desde ese instante en adelante (ej. medianoche de hoy, para "completados hoy"). **No afecta** a los pendientes activos.
- `due_before` (fecha): acota los pendientes **activos** cuya `due_date` sea futura a esa fecha límite. **Nunca excluye** los que no tienen fecha (`due_date=null`) ni los completados (esos se rigen por `completed_since`). Los vencidos y los que vencen hoy siempre se incluyen.

Respuesta `200`:
```json
{
  "summary": {
    "total": 5, "pending": 3, "in_follow_up": 1, "completed": 1,
    "overdue": 2, "high_priority": 2
  },
  "items_by_status": {
    "pending": [ { "pending_item_id": "…", "title": "…", "operational_context": "…", "priority": "…", "status": "…", "progress": 0, "due_date": "…", "source_type": "…", "description": "…", "responsible_name": "…", "completed_at": null } ],
    "in_follow_up": [ … ],
    "completed": [ … ]
  }
}
```
Cada ítem incluye ahora `completed_at` (nulo si no está completado).

Uso típico:
- **Reporte 9:00**: `{"due_before": "<hoy + N días>"}` (con `include_completed` en `false`, el default) → activos acotados, sin completados.
- **Reporte 18:00**: `{"include_completed": true, "completed_since": "<medianoche de hoy en America/La_Paz>"}` → activos sin acotar + solo lo completado hoy, en una sola llamada.
- Consultas a demanda de Renata: sin filtros de fecha.

Con esto, la respuesta nunca crece con el histórico: no importa cuántos meses de operación pasen, cada llamada de reporte solo trae lo relevante a esa ventana.

---

## Jobs (payloads operativos, solo lectura)

Los jobs **no mutan** estado; entregan payloads listos para que OpenClaw arme la comunicación.

### `POST /internal/jobs/pending-alerts/run` — pendientes por atender
Cuerpo opcional (puede enviarse `{}` o body vacío):
```json
{
  "operational_context": "Hielo Oriental",
  "priority": "high",
  "due_before": "2026-07-10",
  "overdue_only": false
}
```
Devuelve pendientes en estado `pending`/`in_follow_up` (ordenados por vencimiento y prioridad):
```json
{ "items": [ { "pending_item_id": "…", "operational_context": "…", "title": "…", "description": "…", "responsible_name": "…", "priority": "…", "status": "…", "progress": 0, "due_date": "…", "source_type": "…" } ], "count": 1 }
```

### `POST /internal/jobs/reminders/run` — recordatorios vencidos con contexto
Sin cuerpo. Devuelve recordatorios vencidos activos con datos del pendiente asociado:
```json
{ "items": [ { "reminder_id": "…", "pending_item_id": "…", "scheduled_at": "…", "pending_item": { "title": "…", "description": "…", "responsible_name": "…", "priority": "…", "status": "…", "operational_context": "…" } } ], "count": 1 }
```
No marca `triggered`. Tras comunicar, usar `PATCH /internal/reminders/{id}` con `status=triggered`.

---

## Borradores de respuesta (`email_response_drafts`) — creación, edición y aprobación

> En el flujo real, **OpenClaw redacta el borrador y lo registra acá inmediatamente** (`POST`). Luego lo
> ajusta si Renata pide cambios, registra la decisión y, tras el envío real por la skill de correo,
> registra el resultado. **No existe endpoint GET de borrador**: conservá el `id` y los campos que te
> devuelva cada respuesta.
>
> **Un borrador puede tener dos orígenes:**
> 1. **Respuesta a un correo triado** — `source_email_id` es el id de un `processed_email` existente
>    (lo registra n8n en el triage) y `operational_context` **debe coincidir** con el de ese correo.
> 2. **Correo iniciado desde el chat** (Renata pide "mandá un correo a …", sin correo previo) —
>    `source_email_id` va en `null` (o se omite). En ese caso **no hay ancla**: el `operational_context`
>    lo aporta Renata/OpenClaw y no se valida contra ningún correo fuente.
>
> En ambos casos rige la misma compuerta: OpenClaw redacta → presenta a Renata → **solo con aprobación
> explícita** se ejecuta el envío real. La creación del borrador nunca equivale a envío.

### `POST /internal/email-response-drafts` — crear borrador (OpenClaw redacta)

**Respuesta a un correo triado** (con ancla):
```json
{
  "source_email_id": "uuid-del-processed-email",
  "operational_context": "Hielo Oriental",
  "send_account": "hielo_oriental_admin_general",
  "email_to": ["cliente@example.com"],
  "email_cc": [],
  "email_bcc": [],
  "email_subject": "Re: solicitud",
  "email_body": "Texto redactado por OpenClaw."
}
```

**Correo iniciado desde el chat** (sin ancla) — `source_email_id` en `null` o directamente omitido:
```json
{
  "source_email_id": null,
  "operational_context": "Hielo Oriental",
  "send_account": "hielo_oriental_admin_general",
  "email_to": ["mateolopez@criteria-lab.com"],
  "email_subject": "Coordinación de reunión",
  "email_body": "Texto redactado por OpenClaw."
}
```
Reglas:
- `source_email_id` **opcional**: `uuid` de un `processed_email` existente, o `null`/omitido.
  - Si viene un `uuid` y **no existe** ⇒ **`404`**.
  - Si viene un `uuid` y el `operational_context` **no coincide** con el del correo fuente ⇒ **`409`**.
  - Si es `null`/omitido ⇒ no se valida ancla; el `operational_context` lo define Renata/OpenClaw
    (igual debe ser uno de los 4 contextos válidos).
- Se crea siempre `approval_status="pending_approval"` y `send_status="pending_send"`; **no** enviar otros valores ni campos de aprobación/envío.
- `email_to`: al menos un destinatario no vacío.
- `send_account`: la cuenta técnica correspondiente al `operational_context` (ver mapa en `SKILL.md`).

Respuesta `201`: borrador con `id` (guardalo para editar/aprobar/registrar envío).

### `PATCH /internal/email-response-drafts/{id}` — editar borrador
Campos opcionales (solo los que cambian):
```json
{
  "send_account": "hielo_oriental_admin_general",
  "email_to": ["cliente@example.com"],
  "email_cc": [],
  "email_bcc": [],
  "email_subject": "Re: solicitud operativa",
  "email_body": "Texto ajustado del borrador…"
}
```
Reglas:
- `email_to` (si se envía) debe tener al menos un destinatario; ningún valor de correo vacío.
- Si el borrador ya está `sent` ⇒ **`409`** (no se modifica).
- **Editar un borrador ya aprobado lo devuelve a `pending_approval` / `pending_send`** (limpia `reviewed_at`, `approval_channel`, resultados de envío): hay que re-aprobar.

Respuesta `200`: borrador.

### `POST /internal/email-response-drafts/{id}/decision` — aprobar / rechazar
```json
{ "decision": "approved", "approval_channel": "whatsapp" }
```
- `decision`: `approved` | `rejected`.
- Si `approved`, `approval_channel` es **obligatorio** y solo admite `whatsapp`.
- Si el borrador ya fue decidido ⇒ **`409`**.

Respuesta `200`: borrador (con `approval_status`, `reviewed_at`).

### `PATCH /internal/email-response-drafts/{id}/send-result` — registrar resultado del envío real
Llamar **después** de que la skill de correo intentó el envío. El borrador debe estar `approved` (si no ⇒ **`409`**).

Éxito:
```json
{ "send_status": "sent", "provider_sent_message_id": "provider-msg-123" }
```
Fallo:
```json
{ "send_status": "failed", "send_error": "SMTP timeout / estado incierto" }
```
Reglas:
- `sent` ⇒ `provider_sent_message_id` obligatorio (el backend fija `sent_at`).
- `failed` ⇒ `send_error` obligatorio.

Respuesta `200`: borrador con `send_status` actualizado.

---

## Propuestas correo → pendiente (`email_to_pending_proposals`) — ajuste/aprobación

> La propuesta inicial normalmente la crea n8n. OpenClaw la ajusta y la lleva a decisión. **No existe
> endpoint GET de propuesta**: conservá el `id` y los campos recibidos.

### `PATCH /internal/email-to-pending-proposals/{id}` — ajustar propuesta
```json
{
  "operational_context": "Construpanel",
  "suggested_title": "Coordinar entrega pendiente",
  "suggested_description": "El correo solicita coordinar la entrega del lote.",
  "suggested_responsible_name": "Renata",
  "suggested_priority": "high",
  "suggested_due_date": "2026-07-12"
}
```
Reglas:
- Si la propuesta ya creó un pendiente (`created_pending_item_id` presente) ⇒ **`409`**.
- Si la propuesta está `rejected` ⇒ **`409`**.
- Ajustar una propuesta aprobada (aún sin pendiente creado) la devuelve a `pending_approval`.

Respuesta `200`: propuesta.

### `POST /internal/email-to-pending-proposals/{id}/decision` — aprobar / rechazar
```json
{ "decision": "approved", "approval_channel": "whatsapp" }
```
- `approved` requiere `approval_channel: "whatsapp"`.
- **Aprobar crea automáticamente un pendiente** (`source_type=email`, ligado al correo y a la propuesta)
  y devuelve `created_pending_item_id`. No crees el pendiente por separado.
- `rejected` no crea pendiente.
- Si ya fue decidida ⇒ **`409`**.

Respuesta `200`: propuesta (con `created_pending_item_id` si se aprobó).

---

## Correo procesado (`processed_emails`) — solo lectura para OpenClaw

### `GET /internal/emails/{email_id}` — leer correo fuente
Devuelve metadata del correo procesado (contexto para presentar a Renata):
`id`, `source_account`, `source_email_address`, `provider`, `provider_message_id`,
`operational_context`, `from_email`, `to_email`, `subject`, `received_at`, `classification`,
`processing_status`, `created_at`.
- **`404`** si no existe.

> `POST /internal/emails/check-duplicate` y `POST /internal/emails/register` existen pero son parte del
> triage de **n8n**. No los llames desde OpenClaw salvo instrucción explícita.
