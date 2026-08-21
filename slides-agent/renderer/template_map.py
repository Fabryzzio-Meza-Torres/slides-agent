"""
Inspecciona la plantilla y construye el mapeo layout -> objectId de la
diapositiva-molde correspondiente.

Requiere que cada diapositiva-molde de la plantilla tenga, en sus NOTAS
DEL ORADOR, una línea con el formato "LAYOUT:NOMBRE" (ej. "LAYOUT:HERO").
Así evitamos copiar objectIds a mano, que es frágil y se rompe cada vez
que editas la plantilla.

Ejecutar una sola vez (o cada vez que cambies la estructura de la
plantilla):

    python -m renderer.template_map <TEMPLATE_ID>

El TEMPLATE_ID es el string largo en la URL de tu plantilla de Google
Slides: https://docs.google.com/presentation/d/<TEMPLATE_ID>/edit
"""
import json
import re
import sys
from pathlib import Path

from renderer.google_auth import slides_service

LAYOUT_TAG = re.compile(r"LAYOUT:(\w+)")
OUT_PATH = Path(__file__).parent.parent / "template" / "layout_map.json"


def _notes_text(slide: dict) -> str:
    notes_page = slide.get("slideProperties", {}).get("notesPage", {})
    text = ""
    for el in notes_page.get("pageElements", []):
        shape = el.get("shape", {})
        if shape.get("placeholder", {}).get("type") == "BODY":
            for te in shape.get("text", {}).get("textElements", []):
                text += te.get("textRun", {}).get("content", "")
    return text


def build_layout_map(template_id: str) -> dict[str, str]:
    service = slides_service()
    presentation = service.presentations().get(presentationId=template_id).execute()

    layout_map: dict[str, str] = {}
    for slide in presentation.get("slides", []):
        match = LAYOUT_TAG.search(_notes_text(slide))
        if match:
            layout_map[match.group(1)] = slide["objectId"]

    if not layout_map:
        raise RuntimeError(
            "No se encontró ningún tag LAYOUT:... en las notas del orador. "
            "Revisa template/TEMPLATE_GUIDE.md."
        )

    OUT_PATH.write_text(json.dumps(layout_map, indent=2, ensure_ascii=False))
    print(f"Mapeados {len(layout_map)} layouts -> {OUT_PATH}")
    for layout, obj_id in layout_map.items():
        print(f"  {layout:12s} -> {obj_id}")
    return layout_map


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python -m renderer.template_map <TEMPLATE_ID>")
        sys.exit(1)
    build_layout_map(sys.argv[1])
