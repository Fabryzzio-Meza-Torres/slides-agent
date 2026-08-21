"""
Genera el contenido de la presentación llamando a la API de Claude.

Usa "tool use" forzado (no "pedir JSON en el prompt y esperar"): definimos
el esquema de Presentation como si fuera una tool, y forzamos a Claude a
llamarla (`tool_choice={"type": "tool", "name": ...}`). Esto garantiza que
la respuesta sea JSON estructurado, no texto libre que hay que parsear.

Como capa adicional de seguridad, igual validamos con Pydantic: si algo no
cumple el esquema (por ejemplo se pasó del presupuesto de palabras), se lo
devolvemos a Claude como tool_result de error y le pedimos corregir, hasta
MAX_RETRIES intentos.
"""
import os
from pathlib import Path

import anthropic
from pydantic import ValidationError

from schemas.slide_schema import Presentation

MODEL = "claude-sonnet-5"
MAX_RETRIES = 3
SKILL_PATH = Path(__file__).parent.parent / "skills" / "presentation_skill.md"

BUILD_PRESENTATION_TOOL = {
    "name": "build_presentation",
    "description": (
        "Registra la especificación completa y final de la presentación. "
        "Debe cumplir estrictamente el esquema: layouts válidos, límites de "
        "palabras y bullets, HERO único al inicio, TAKEAWAYS al final."
    ),
    "input_schema": Presentation.model_json_schema(),
    # Si tu cuenta/modelo no soporta "strict" en tools, simplemente borra
    # esta línea — el validador Pydantic de abajo sigue siendo la red de
    # seguridad real.
    "strict": True,
}


def _client() -> anthropic.Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("Falta ANTHROPIC_API_KEY (ver .env.example)")
    return anthropic.Anthropic(api_key=api_key)


def generate_presentation(source_text: str, num_slides_hint: int = 10) -> Presentation:
    """
    source_text: el contenido base (resumen de un paper, brief, notas de
    la tesis, transcripción de una reunión, etc.) — texto plano.
    """
    client = _client()
    skill_md = SKILL_PATH.read_text(encoding="utf-8")

    messages: list[dict] = [
        {
            "role": "user",
            "content": (
                f"Crea una presentación de aproximadamente {num_slides_hint} "
                f"diapositivas a partir de este contenido:\n\n{source_text}\n\n"
                "Llama a build_presentation con la especificación completa."
            ),
        }
    ]

    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=skill_md,
            tools=[BUILD_PRESENTATION_TOOL],
            tool_choice={"type": "tool", "name": "build_presentation"},
            messages=messages,
        )

        tool_call = next((b for b in response.content if b.type == "tool_use"), None)
        if tool_call is None:
            raise RuntimeError(
                "Claude no devolvió un bloque tool_use (inesperado con tool_choice forzado)."
            )

        try:
            return Presentation.model_validate(tool_call.input)
        except ValidationError as e:
            last_error = e
            print(f"  [intento {attempt}] esquema inválido, pidiendo corrección...")
            messages.append({"role": "assistant", "content": response.content})
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_call.id,
                            "content": f"Esquema inválido, corrige y vuelve a llamar a build_presentation:\n{e}",
                            "is_error": True,
                        }
                    ],
                }
            )

    raise RuntimeError(
        f"No se logró una presentación válida tras {MAX_RETRIES} intentos: {last_error}"
    )
