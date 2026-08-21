# Cómo construir la plantilla maestra

Esta plantilla es un archivo de Google Slides normal, con una diapositiva
por cada layout. El script las detecta automáticamente por un tag en las
notas del orador — no necesitas anotar objectIds a mano.

## Pasos

1. Crea una presentación nueva en Google Slides. Ponle el estilo visual
   que quieras (fuente, colores, márgenes) — eso es exactamente lo que el
   sistema va a respetar en cada presentación generada.
2. Crea **una diapositiva por layout** (7 en total). En cada una:
   - Agrega los cuadros de texto con los placeholders exactos de la
     tabla de abajo.
   - Abre "Ver > Notas del orador" y escribe `LAYOUT:NOMBRE` (ej.
     `LAYOUT:HERO`) en las notas de esa diapositiva. Este es el único
     lugar donde se declara el layout.
3. Borra cualquier diapositiva de más (ej. la de bienvenida que crea
   Slides por defecto) — la plantilla solo debe tener estas 7.
4. Copia el ID de la presentación desde la URL:
   `https://docs.google.com/presentation/d/<ESTE_ES_EL_ID>/edit`
5. Corre `python -m renderer.template_map <ID>` — debería imprimir los 7
   layouts encontrados.

## Placeholders por layout

| Layout     | Notas del orador    | Placeholders a colocar en la diapositiva                                                                               |
| ---------- | ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| HERO       | `LAYOUT:HERO`       | `{{TITLE}}`, `{{SUBTITLE}}`                                                                                            |
| TWO_COLUMN | `LAYOUT:TWO_COLUMN` | `{{TITLE}}`, `{{BODY}}`                                                                                                |
| METRICS    | `LAYOUT:METRICS`    | `{{TITLE}}`, `{{KPI1}}`, `{{KPI2}}`, `{{KPI3}}`, `{{KPI4}}` (deja espacio libre para el gráfico si vas a usar `chart`) |
| TIMELINE   | `LAYOUT:TIMELINE`   | `{{TITLE}}`, `{{BODY}}`                                                                                                |
| COMPARISON | `LAYOUT:COMPARISON` | `{{TITLE}}`, `{{LEFT}}`, `{{RIGHT}}`                                                                                   |
| QUOTE      | `LAYOUT:QUOTE`      | `{{TITLE}}` (opcional), `{{QUOTE}}`                                                                                    |
| TAKEAWAYS  | `LAYOUT:TAKEAWAYS`  | `{{TITLE}}`, `{{BODY}}`                                                                                                |

## Notas

- `{{BODY}}` se reutiliza para bullets, milestones o takeaways según el
  layout — el renderer decide qué texto le corresponde.
- El texto de reemplazo respeta el estilo del placeholder original
  (fuente, tamaño, color). Si quieres que los bullets tengan viñetas
  reales (no el carácter "•" manual que usa el v1), aplica formato de
  lista con viñetas directamente al cuadro `{{BODY}}` en la plantilla.
- No pongas dos placeholders iguales en la misma diapositiva-molde;
  `replaceAllText` los reemplazaría a todos igual.
- Si algún layout necesita un cuadro de imagen, colócalo con el
  placeholder `{{IMAGE}}` y describe la imagen usando el formato de
  `skills/image_descriptions/TEMPLATE.md`, guardando la descripción en
  `skills/image_descriptions/{nombre_presentacion}/`. Nota: hoy ningún
  layout de esta plantilla (ni el schema en `schemas/slide_schema.py`)
  define un campo de imagen — esto es solo la convención a seguir
  cuando se agregue uno.
