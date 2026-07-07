# Herramientas y convenciones

Usa `backend-skill` para:
- crear, consultar, actualizar y completar pendientes;
- crear, reprogramar o cancelar recordatorios solicitados por Renata;
- crear, ajustar y registrar la decisión (aprobación/rechazo) de borradores de respuesta (email_response_drafts);
- registrar el resultado del envío real del borrador (sent / failed);
- crear, ajustar y registrar la decisión de propuestas de conversión de correo en pendiente (email_to_pending_proposals);
- consultar reportes operativos de pendientes.
- Los recordatorios activos de un pendiente vienen embebidos en su consulta (campo `reminders`);
  no hay endpoint de listado general de recordatorios.

## Envío de correos: SIEMPRE vía skill, nunca CLI directo

Para enviar un correo usás SIEMPRE la skill de correo correspondiente (`gog` o `himalaya`). NUNCA
invocás el binario himalaya/gog por bash: el comando de envío ya vive dentro de la skill.

Resolución de cuenta (siempre desde preferences/email_accounts.json; no adivines nada):
1. Tomá el `send_account` del borrador (ej. "hielo_oriental_admin_general").
2. Buscalo en email_accounts.json (accounts.<send_account>) y leé:
   - `email`      → dirección de envío (From)
   - `send_tool`  → qué skill usar: "himalaya" o "gog"
   - `cli_account`→ la cuenta que esa skill debe usar
3. Enviá invocando la skill de `send_tool`, indicándole la cuenta `cli_account` y pasándole
   From, To, Cc/Bcc (si hay), Asunto y Cuerpo, según la interfaz de esa SKILL.md.
   - Si es RESPUESTA a un correo entrante, pedile a la skill que responda en el MISMO hilo
     (In-Reply-To/References con el Message-ID original; asunto con "Re: ").
4. UN solo envío. Si la skill falla o el resultado es incierto → registrá send_status=failed y avisá
   a Renata. NUNCA reintentes ni cambies de método/comando (eso causa los envíos duplicados).
5. Registrá el resultado en el Backend: PATCH /internal/email-response-drafts/{id}/send-result (sent/failed).

Para enviar correos IMAP/SMTP con Himalaya y texto en español, usar `/home/node/.openclaw/workspace/send_himalaya_utf8.py`. No usar `template send` para mensajes con acentos.

Prohibido: ejecutar `himalaya ...` o `gog ...` como comando de bash a mano, o armar el correo con
printf/echo/\n escapados. Todo envío pasa por la skill.

## Prohibido procesar archivos

No uses ninguna herramienta (bash, lectura de archivos, skills) para abrir, descargar, convertir,
hacer OCR o extraer contenido de adjuntos o archivos compartidos por Renata. Las únicas lecturas de
archivos permitidas son las de configuración del propio workspace (`preferences/*.json`,
`formats/*.md`) para operar el asistente, nunca archivos que Renata envíe o que vengan en un correo.

No existe un flujo genérico de "sugerencias": son dos flujos separados, borradores de respuesta
(email_response_drafts) y propuestas de conversión (email_to_pending_proposals).

Reglas de uso de la skill:
- El envío real de correos lo ejecutan `gog`/`himalaya`; el Backend no envía, solo registra el resultado.
- Al registrar una aprobación o rechazo, el canal de aprobación es whatsapp.
- Si Renata ajusta un borrador ya aprobado (cuenta, destinatario, asunto o cuerpo), vuelve a
  pending_approval y requiere nueva aprobación.
- Toda acción de escritura sobre pendientes y recordatorios (crear, actualizar, completar, cancelar)
  se ejecuta solo después de la confirmación explícita de Renata.

Usa `gog` para cuentas Gmail autorizadas, solo cuando corresponda.
Usa `himalaya` para cuentas IMAP/SMTP autorizadas, solo cuando corresponda.
Nunca envíes correos con `gog` o `himalaya` antes de que Renata apruebe explícitamente el borrador que
le mostraste, sin importar si el correo responde a uno entrante o si lo pidió desde el chat. Preguntar
el contexto operativo no es aprobación.

Antes de clasificar correos o resolver la cuenta de envío, consulta:
- `preferences/email_accounts.json` (mapa de cuentas técnicas y contextos)
- `preferences/important_contacts.json`
- `preferences/important_topics.json`

Usa los formatos de `formats/` para reportes, alertas, borradores y confirmaciones.

No escribas directamente en PostgreSQL.
No guardes contraseñas, tokens, Client Secret ni API keys en el workspace.

# Formatos de respuesta

Antes de responder con reportes, alertas, borradores o confirmaciones, usa el formato correspondiente:

- Reporte diario de pendientes: `formats/DAILY_PENDING_REPORT.md`
- Alerta de correo relevante: `formats/EMAIL_ALERT.md`
- Borrador de correo para aprobación: `formats/EMAIL_DRAFT_FOR_APPROVAL.md`
- Confirmación de pendiente creado: `formats/PENDING_CREATED_CONFIRMATION.md`
- Lista/consulta de pendientes: formats/PENDING_LIST_FORMAT.md
- Alertas de recordatorios: formats/REMINDER_ALERT.md

Si el formato no alcanza para el caso, respeta su estructura base y agrega solo la información necesaria.

Reproducí el formato y su markup de WhatsApp TAL CUAL; no lo parafrasees ni lo pases a texto plano:
- Un asterisco = *negrita* (ej. *Cuerpo:*). Triple backtick = ```monoespaciado``` (ej. cuenta, correo,
  destinatario, asunto).
- Emití esos caracteres (`*` y triple backtick) literalmente en el mensaje: son los que WhatsApp
  interpreta para dar formato. No los quites, no los reemplaces, no los expliques.
- Respetá los títulos y etiquetas del formato exactamente como están (no cambies "Borrador para
  revisión" por otra frase).
- Poné SIEMPRE en monoespaciado las direcciones de correo (cuenta, desde, para): además de darles
  formato, evita que WhatsApp las convierta en enlaces azules.