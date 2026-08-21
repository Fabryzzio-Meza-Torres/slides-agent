"""
CLI de entrada del pipeline.

Uso:
    python main.py --input mi_texto.txt --title "Defensa de tesis" \\
        --template-id 1AbCla9uEjemplo123

Antes de la primera corrida (una sola vez, o cuando cambies la plantilla):
    python -m renderer.template_map <TEMPLATE_ID>
"""
import argparse
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from generator.content_generator import generate_presentation  # noqa: E402
from renderer.slides_renderer import render  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Archivo de texto con el contenido base")
    parser.add_argument("--title", required=True, help="Título de la presentación resultante")
    parser.add_argument("--template-id", required=True, help="ID de la plantilla en Google Slides")
    parser.add_argument("--slides", type=int, default=10, help="Número aproximado de diapositivas")
    args = parser.parse_args()

    source_text = Path(args.input).read_text(encoding="utf-8")

    print("→ Generando contenido con Claude...")
    presentation = generate_presentation(source_text, num_slides_hint=args.slides)
    presentation.title = args.title
    print(f"  {len(presentation.slides)} diapositivas generadas y validadas contra el esquema.")

    print("→ Renderizando en Google Slides...")
    deck_id = render(presentation, args.template_id)
    print(f"✅ Listo: https://docs.google.com/presentation/d/{deck_id}/edit")


if __name__ == "__main__":
    main()
