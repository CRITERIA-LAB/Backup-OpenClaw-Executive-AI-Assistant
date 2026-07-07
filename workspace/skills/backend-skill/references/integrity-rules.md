# Enums, normalización y reglas de integridad

El backend valida en tres capas (modelo/DB, schema Pydantic y servicio). Respetá estos valores y
estados **exactos**; cualquier desvío devuelve `422` o `409`.

---

## 1. Enums permitidos (valores literales)

| Campo | Valores válidos |
|---|---|
| `operational_context` | `Hielo Oriental` · `Isolcruz` · `Construpanel` · `Personal laboral/coordinación corporativa` |
| `priority` | `high` · `medium` · `low` |
| pendiente `status` | `pending` · `in_follow_up` · `completed` |
| `source_type` | `manual` · `email` |
| recordatorio `status` | `active` · `triggered` · `cancelled` |
| borrador `send_status` | `pending_send` · `sent` · `failed` |
| `approval_status` | `pending_approval` · `approved` · `rejected` |
| `approval_channel` | `whatsapp` (único valor aceptado) |
| `classification` (correo) | `generates_alert` · `suggests_reply` · `suggests_pending_item` · `relevant` · `non_priority` · `needs_context_confirmation` · `processed_without_action` |
| `processing_status` (correo) | `processed` · `ignored` · `failed` · `needs_context_confirmation` |
| `provider` (correo) | `gmail` · `imap` |

> `classification`, `processing_status` y `provider` los usa n8n al registrar correos; se listan como
> referencia. OpenClaw normalmente no los envía.

---

## 2. Normalización: etiqueta conceptual → valor del backend

Si Renata (o un mensaje) usa lenguaje conceptual, **traducí antes de llamar**. El backend rechaza las
etiquetas conceptuales con `422`.

| Lenguaje conceptual | `classification` del backend |
|---|---|
| operativo / operacional / relevante | `relevant` |
| requiere respuesta / hay que responder | `suggests_reply` |
| genera pendiente / crear tarea / seguimiento | `suggests_pending_item` |
| alerta / avisar / advertencia | `generates_alert` |
| baja prioridad / no importante | `non_priority` |
| necesita confirmar contexto | `needs_context_confirmation` |
| procesado sin acción | `processed_without_action` |

Nunca envíes `operational`, `requires_response`, `creates_pending_item`, `openclaw`, `dashboard`, etc.
Para decisiones de aprobación, `approval_channel` es **siempre** `whatsapp`.

---

## 3. Reglas de integridad por entidad

### Pendientes (`pending_items`)
- `progress` entre 0 y 100.
- `source_type="manual"` ⇒ `source_email_id` = `null` y `source_email_to_pending_proposal_id` = `null`.
- `source_type="email"` ⇒ `source_email_id` obligatorio.
- `source_email_to_pending_proposal_id` presente ⇒ `source_type="email"` y la propuesta referenciada debe estar `approved`.
- No se crea `completed` (usar `/complete`).
- `completed` ⇒ `progress=100` y `completed_at` no nulo; y **no se reabre ni edita** (PATCH ⇒ `409`).
- No debe existir más de un pendiente por la misma propuesta.

### Recordatorios (`reminders`)
- Siempre ligado a un `pending_item_id` existente.
- No se crean recordatorios para pendientes `completed`.
- `status="triggered"` ⇒ `triggered_at` no nulo; cualquier otro estado ⇒ `triggered_at` nulo.
- Un recordatorio `triggered` no se actualiza; uno `cancelled` no se reactiva ni dispara.
- `/due` y `/jobs/reminders/run` son solo lectura (no cambian estado).

### Borradores de respuesta (`email_response_drafts`)
- Nace `approval_status="pending_approval"` y `send_status="pending_send"`.
- `pending_approval` ⇒ `reviewed_at` y `approval_channel` nulos.
- `approved`/`rejected` ⇒ `reviewed_at` obligatorio; `approved` ⇒ `approval_channel="whatsapp"`.
- `source_email_id` es **opcional**: `uuid` de un `processed_email` (respuesta a correo triado) o `null`
  (correo iniciado desde el chat). Si viene un `uuid` inexistente ⇒ `404`.
- Si hay correo fuente, el `operational_context` del borrador debe coincidir con el de ese correo (`409` si no).
  Si `source_email_id=null`, no se valida ancla y el `operational_context` lo aporta Renata/OpenClaw.
- `email_to` con al menos un destinatario no vacío.
- Editar un borrador **aprobado** lo vuelve a `pending_approval`/`pending_send` (requiere re-aprobación).
- `send-result` solo si está `approved`.
  - `sent` ⇒ `provider_sent_message_id` obligatorio, `send_error` nulo, `sent_at` fijado por el backend.
  - `failed` ⇒ `send_error` obligatorio, `sent_at` nulo.
- Un borrador `sent` no se modifica.
- Si el envío queda con estado incierto: registrar `failed` y describir la incertidumbre en `send_error`. Nunca reintentar automáticamente.

### Propuestas correo → pendiente (`email_to_pending_proposals`)
- Nace `pending_approval`; su `operational_context` debe coincidir con el del correo fuente.
- `approved` ⇒ crea **un** pendiente y setea `created_pending_item_id`; `rejected` no crea nada.
- No se edita una propuesta que ya creó pendiente ni una `rejected`.
- Editar una propuesta aprobada (sin pendiente aún) la vuelve a `pending_approval`.

### Correos procesados (`processed_emails`) — referencia (n8n)
- Único por `source_account` + `provider_message_id` (control de duplicados).
- `operational_context` puede ser nulo solo si `classification`/`processing_status` = `needs_context_confirmation`.

---

## 4. Máquinas de estado (resumen)

```
Pendiente:   pending ──► in_follow_up ──► completed        (completed es terminal)
             (progress 0..100; /complete o status=completed ⇒ progress=100 + completed_at)

Recordatorio: active ──► triggered        (terminal)
                    └──► cancelled         (terminal)

Borrador:    pending_approval ──► approved ──► (send-result) ──► sent | failed
                    └──► rejected
             (editar un aprobado ⇒ vuelve a pending_approval)

Propuesta:   pending_approval ──► approved  (crea pendiente)
                    └──► rejected
             (editar un aprobado sin pendiente ⇒ vuelve a pending_approval)
```
