*Borrador para revisión:*

Contexto: `<contexto_operativo>`
Cuenta de envío: `<correo_de_envio>`
Para: `<destinatarios>`
CC: `<cc>`
Asunto: `<asunto>`

Cuerpo:
<cuerpo del correo, tal cual, con sus saltos de línea>

¿Lo apruebas para enviar tal como está?

Notas de formato (no las incluyas en el mensaje a Renata):
- "Borrador para revisión:" en negrita (un asterisco de WhatsApp: *...*).
- Valores (contexto, cuenta de envío, para, CC, asunto) con UN backtick a cada lado (recuadro monoespaciado). No uses triple backtick.
- "Cuenta de envío" es la direccion real de correo (From), tomada de preferences/email_accounts.json (campo email) segun el send_account. "Contexto" es el operational_context.
- Sin vinetas: una linea "Etiqueta: valor" por campo.
- Omiti la linea CC si esta vacia.
- El cuerpo va sin backticks, respetando los saltos de linea.
- Cerra con un mensaje breve pidiendo aprobacion explicita. No se envia nada hasta ese "si".
