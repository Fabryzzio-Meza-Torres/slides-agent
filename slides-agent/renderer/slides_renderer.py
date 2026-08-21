"""
Toma una Presentation ya validada y la materializa en una copia de la
plantilla de Google Slides.

Punto importante que el plan original (basado en ChatGPT) pasaba por
alto: `replaceAllText` SIN acotar reemplaza ese placeholder en TODAS las
diapositivas del archivo que lo contengan. Como reutilizamos el mismo
layout varias veces (ej. tres TWO_COLUMN), cada reemplazo debe ir acotado
con `pageObjectIds=[nueva_diapositiva_id]`, o la segunda diapositiva
pisaría el texto de la primera.

Flujo:
  1. Duplicar el ARCHIVO de plantilla completo en Drive (nunca se toca
     el original).
  2. Por cada slide del JSON: duplicar la diapositiva-molde
     correspondiente (`duplicateObject`).
  3. Reemplazar texto y agregar gráficos, acotado a cada copia.
  4. Borrar las diapositivas-molde originales (no deben quedar en el
     resultado final).
  5. Reordenar las copias para que sigan el orden del JSON.
"""
import json
from pathlib import Path

from schemas.slide_schema import Presentation, Slide
from renderer.chart_generator import chart_to_drive_image
from renderer.google_auth import drive_service, slides_service

LAYOUT_MAP_PATH = Path(__file__).parent.parent / "template" / "layout_map.json"


def _load_layout_map() -> dict[str, str]:
    if not LAYOUT_MAP_PATH.exists():
        raise FileNotFoundError(
            "No existe template/layout_map.json. Corre primero:\n"
            "  python -m renderer.template_map <TEMPLATE_ID>"
        )
    return json.loads(LAYOUT_MAP_PATH.read_text())


def _duplicate_template_file(template_id: str, new_title: str) -> str:
    drive = drive_service()
    copy = drive.files().copy(fileId=template_id, body={"name": new_title}).execute()
    return copy["id"]


def _placeholder_requests(page_id: str, slide: Slide) -> list[dict]:
    """replaceAllText acotados a `page_id`, para no afectar otras copias
    del mismo layout."""

    def rep(placeholder: str, value: str) -> dict:
        return {
            "replaceAllText": {
                "containsText": {"text": placeholder, "matchCase": True},
                "replaceText": value or "",
                "pageObjectIds": [page_id],
            }
        }

    requests = [rep("{{TITLE}}", slide.title)]
    if slide.subtitle:
        requests.append(rep("{{SUBTITLE}}", slide.subtitle))
    if slide.bullets:
        requests.append(rep("{{BODY}}", "\n".join(f"• {b}" for b in slide.bullets)))
    if slide.kpis:
        for i, kpi in enumerate(slide.kpis[:4], start=1):
            requests.append(rep(f"{{{{KPI{i}}}}}", kpi))
    if slide.milestones:
        requests.append(rep("{{BODY}}", "\n".join(slide.milestones)))
    if slide.comparison_left:
        requests.append(rep("{{LEFT}}", "\n".join(slide.comparison_left)))
    if slide.comparison_right:
        requests.append(rep("{{RIGHT}}", "\n".join(slide.comparison_right)))
    if slide.quote:
        requests.append(rep("{{QUOTE}}", slide.quote))
    return requests


def render(presentation: Presentation, template_id: str) -> str:
    layout_map = _load_layout_map()
    missing = {s.layout for s in presentation.slides} - set(layout_map)
    if missing:
        raise ValueError(
            f"La plantilla no tiene diapositiva-molde para: {missing}. "
            "Revisa los tags LAYOUT:... en las notas del orador."
        )

    slides = slides_service()
    deck_id = _duplicate_template_file(template_id, presentation.title)

    master_ids = set(layout_map.values())

    # Paso 1: duplicar una diapositiva-molde por cada slide del JSON.
    new_slide_ids = []
    duplicate_requests = []
    for i, slide in enumerate(presentation.slides):
        master_id = layout_map[slide.layout]
        new_id = f"s{i}_{slide.layout.lower()}"
        duplicate_requests.append(
            {"duplicateObject": {"objectId": master_id, "objectIds": {master_id: new_id}}}
        )
        new_slide_ids.append(new_id)

    slides.presentations().batchUpdate(
        presentationId=deck_id, body={"requests": duplicate_requests}
    ).execute()

    # Paso 2: ahora que las copias existen, llenar texto/gráficos —
    # acotado a cada copia — y borrar los moldes originales.
    fill_requests: list[dict] = []
    drive = drive_service()
    for slide, new_id in zip(presentation.slides, new_slide_ids):
        fill_requests += _placeholder_requests(new_id, slide)
        if slide.chart:
            image_url = chart_to_drive_image(slide.chart, drive)
            fill_requests.append(
                {"createImage": {"url": image_url, "elementProperties": {"pageObjectId": new_id}}}
            )

    fill_requests += [{"deleteObject": {"objectId": mid}} for mid in master_ids]

    slides.presentations().batchUpdate(
        presentationId=deck_id, body={"requests": fill_requests}
    ).execute()

    # Paso 3: reordenar para que las copias queden en el orden del JSON.
    slides.presentations().batchUpdate(
        presentationId=deck_id,
        body={
            "requests": [
                {"updateSlidesPosition": {"slideObjectIds": new_slide_ids, "insertionIndex": 0}}
            ]
        },
    ).execute()

    return deck_id
