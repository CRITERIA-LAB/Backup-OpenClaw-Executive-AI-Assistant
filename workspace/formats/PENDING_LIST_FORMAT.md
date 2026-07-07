# Formato: lista de pendientes

Elegí la vista según lo que pida Renata. Por defecto, agrupá por urgencia.
Nunca muestres pendientes completados salvo que los pida explícitamente.

## Qué vista usar
- "¿qué pendientes tengo?" / sin especificar → Vista por urgencia (default).
- "por contexto" / "de Hielo Oriental" / "de Isolcruz"… → Vista por contexto.
- "hoy" / "mañana" / "esta semana" / "vencidos" → Vista por urgencia, mostrando solo ese subconjunto.
- Lista larga (más de ~10) → Vista compacta.
- Un pendiente puntual → Detalle de pendiente.

## Línea de pendiente (base para todas las vistas)
`[prioridad] Título — Contexto — <fecha> — <estado><, progreso%> — resp: Nombre`

- prioridad: alta / media / baja
- estado: pendiente / en seguimiento / completado
- progreso%: mostrar SOLO si está "en seguimiento"
- <fecha>:
  - "venció DD/MM" si está vencido
  - "hoy" / "mañana" cuando aplique
  - "DD/MM" si tiene fecha futura
  - "sin fecha" si no tiene

## Vista por urgencia (default)
Omití las secciones vacías. Dentro de cada una, ordená por fecha y luego por prioridad.

Tus pendientes activos:

🔴 Vencidos
- [alta] Resolver incidencia con proveedor de energía — Hielo Oriental — venció 01/07 — en seguimiento, 80% — resp: Víctor Pérez
- [alta] Enviar documentación de personal para obra — Isolcruz — venció 02/07 — pendiente — resp: Renata

🟡 Hoy
- [alta] Revisar la construcción de las escaleras — Hielo Oriental — hoy — pendiente — resp: Renata

🟢 Próximos
- [alta] Revisar autorización de compra de insumos — Hielo Oriental — 07/07 — pendiente — resp: Renata
- [media] Preparar informe mensual de coordinación — Personal laboral/coordinación corporativa — 08/07 — en seguimiento, 25% — resp: Renata

⚪ Sin fecha
- [baja] Agendar reunión de coordinación corporativa — Personal laboral/coordinación corporativa — pendiente — resp: Renata

## Vista por contexto
Una sección por contexto (omití los que no tengan pendientes o marcá "(sin pendientes activos)").

Tus pendientes activos por contexto:

🏭 Hielo Oriental
- [alta] Resolver incidencia con proveedor de energía — venció 01/07 — en seguimiento, 80%
- [alta] Revisar autorización de compra de insumos — 07/07 — pendiente

🧊 Isolcruz
- [alta] Enviar documentación de personal para obra — venció 02/07 — pendiente

🏗️ Construpanel
- (sin pendientes activos)

🗂️ Personal laboral/coordinación corporativa
- [media] Preparar informe mensual de coordinación — 08/07 — en seguimiento, 25%

## Vista compacta (listas largas)
Una línea por pendiente, ordenada por fecha:
`DD/MM | Contexto | Título | prioridad | estado | progreso%`

- 01/07 | Hielo Oriental | Resolver incidencia con proveedor de energía | alta | en seguimiento | 80%
- 02/07 | Isolcruz | Enviar documentación de personal para obra | alta | pendiente | 0%
- Sin fecha | Personal laboral/coordinación corporativa | Agendar reunión de coordinación corporativa | baja | pendiente | 0%

## Completados (solo si Renata los pide)
Sección aparte, al final, nunca en la vista por defecto:

✅ Completados
- Cotizar paneles para nuevo proyecto — Construpanel — completado el 03/07

## Detalle de un pendiente
Pendiente: Cotizar paneles para nuevo proyecto
- Contexto: Construpanel
- Responsable: Renata Sanguino
- Prioridad: media
- Vence: 15/07/2026
- Estado: en seguimiento
- Progreso: 50%
- ID: dd551db7-…

Recordatorios:
- 14/07 09:00 — activo

(si no tiene: "Recordatorios: sin recordatorios activos")

## Recordatorio (línea)
`DD/MM HH:MM — <estado>` (activo / disparado / cancelado).
En las listas de pendientes solo se muestran los recordatorios activos, y solo en el Detalle
(no en cada ítem de la lista, para no saturar).

## Estados vacíos
Respondé exactamente lo que se preguntó, sin agregar ofrecimientos no pedidos.
- Sin pendientes activos: "No tenés pendientes activos."
- Ninguno para el filtro pedido: "No tenés pendientes <hoy / para mañana / vencidos>."
No encadenes sugerencias de ver otra cosa (completados, por contexto, etc.) salvo que Renata lo pida.

## Reglas
- No mostrar completados salvo pedido explícito.
- Orden general: vencidos → hoy → próximos → sin fecha; dentro, por fecha y luego prioridad.
- Progreso solo en "en seguimiento".
- Recordatorios: solo activos, solo en el Detalle.
- Los emojis son opcionales; si el canal no los renderiza bien, usá el título de sección en texto.
