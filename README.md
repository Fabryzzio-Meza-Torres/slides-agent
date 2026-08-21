# slides-agent

Genera presentaciones de Google Slides con calidad de consultoría a partir
de un texto (paper, brief, notas de tesis), usando Claude para el
contenido y una plantilla propia para el diseño.

## Arquitectura

```
texto de entrada
      │
      ▼
Claude API (skill.md + tool use forzado)  →  JSON validado con Pydantic
      │
      
      ▼
Google Slides API (duplica plantilla, llena placeholders acotados por slide)
      │
      ▼
Presentación editable en tu Google Drive
```

Claude nunca decide coordenadas, fuentes ni colores — eso vive en la
plantilla. Claude solo decide **qué** va en cada diapositiva y en qué
**layout**, dentro de reglas estrictas (`skills/presentation_skill.md`).

## Paso 1 — Google Cloud (una sola vez)

1. Ve a [Google Cloud Console](https://console.cloud.google.com/) y crea
   un proyecto nuevo (o usa uno existente).
2. En "APIs y servicios > Biblioteca", habilita:
   - **Google Slides API**
   - **Google Drive API**
3. En "APIs y servicios > Pantalla de consentimiento OAuth": configúrala
   como app "Externa" (o "Interna" si tienes Workspace), tipo de usuario
   de prueba = tu propio correo. No necesitas publicarla.
4. En "[APIs y servicios](https://console.cloud.google.com/) > Credenciales > Crear credenciales > ID de
   cliente de OAuth": tipo de aplicación **"Aplicación de escritorio"**.
5. Descarga el JSON y guárdalo en la raíz del proyecto como
   `credentials.json`.

> **Seguridad:** `credentials.json` y `token.json` son secretos personales
> (client_secret de OAuth y tokens de tu cuenta de Google). Nunca los subas
> a GitHub — ya están en `.gitignore`. Cada persona que clone este repo
> debe generar los suyos siguiendo el Paso 1.

## Paso 2 — Instalar

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # y pega tu ANTHROPIC_API_KEY ahí
```

## Paso 3 — Construir la plantilla

Sigue `template/TEMPLATE_GUIDE.md` — es la parte que se hace a mano en la
UI de Google Slides (una vez). Ahí defines el estilo visual real.

Después de crearla:

```bash
python -m renderer.template_map <TEMPLATE_ID>
```

Esto genera `template/layout_map.json`. Vuelve a correrlo cada vez que
cambies la estructura de la plantilla.

## Paso 4 — Generar una presentación

```bash
python main.py \
  --input mi_contenido.txt \
  --title "Defensa de tesis" \
  --template-id <TEMPLATE_ID> \
  --slides 12
```

La primera vez se abre el navegador para autorizar tu cuenta de Google;
después queda guardado en `token.json`.

## Limitaciones conocidas (v1) y próximos pasos

- **Bullets**: se insertan como texto con "• " manual, no como viñetas
  reales de la API. Si quieres viñetas nativas, aplica el formato de
  lista directamente al placeholder `{{BODY}}` en la plantilla (el texto
  insertado hereda el estilo del párrafo original).
- **Gráficos**: se generan con matplotlib y se suben a tu Drive como
  imagen pública ("cualquiera con el link puede ver") porque la API de
  Slides necesita una URL que Google pueda leer para insertar la imagen.
  Si tus datos son sensibles, ten esto en cuenta.
- **Diagramas de arquitectura/proceso** (ej. pipeline con cajas y
  flechas) no están en v1 — se pueden agregar generando las `Shapes` vía
  `batchUpdate`, pero es la parte más laboriosa de la API y conviene
  construirla después de tener el flujo básico funcionando.
- **Reviewer Agent**: una segunda llamada a Claude que critique el JSON
  antes de renderizar (claridad, redundancia, jerarquía visual) es una
  mejora de calidad razonable para v2 — se integra fácil en
  `generator/content_generator.py`, después de la validación de Pydantic.
- **Imágenes de contenido** (no gráficos): v1 no las genera. Se podrían
  añadir con un generador de imágenes IA, subiendo el resultado a Drive
  igual que los gráficos.

## Estructura del proyecto

```
slides-agent/
├── skills/presentation_skill.md   # reglas de diseño (system prompt)
├── schemas/slide_schema.py        # contrato tipado (Pydantic)
├── generator/content_generator.py # llamada a Claude, tool use forzado
├── renderer/
│   ├── google_auth.py             # OAuth Slides + Drive
│   ├── template_map.py            # mapea layouts -> diapositivas-molde
│   ├── slides_renderer.py         # duplica plantilla y llena placeholders
│   └── chart_generator.py         # matplotlib -> Drive -> Slides
├── template/
│   ├── TEMPLATE_GUIDE.md          # cómo construir la plantilla a mano
│   └── layout_map.json            # generado por template_map.py
└── main.py                        # CLI
```
