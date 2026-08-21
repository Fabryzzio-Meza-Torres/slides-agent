"""
Convierte un ChartSpec en un PNG (matplotlib) y lo sube a Drive para poder
insertarlo en Slides: `createImage` de la API de Slides necesita una URL
que los servidores de Google puedan leer, así que no basta con tenerlo
localmente.

⚠️ Nota de privacidad: para que Slides pueda leer la imagen, el archivo se
sube a tu Drive y se marca como "cualquiera con el link puede ver". Si tus
datos son sensibles (ej. resultados no publicados de tesis), ten esto en
cuenta — el PNG del gráfico queda con un link público, aunque no listado.
"""
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from schemas.slide_schema import ChartSpec  # noqa: E402


def _render_png(chart: ChartSpec) -> Path:
    fig, ax = plt.subplots(figsize=(6, 3.2), dpi=200)
    if chart.type == "bar":
        ax.bar(chart.labels, chart.values, color="#111111")
    else:
        ax.plot(chart.labels, chart.values, color="#111111", linewidth=2, marker="o")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()

    tmp = Path(tempfile.mkstemp(suffix=".png")[1])
    fig.savefig(tmp, transparent=True)
    plt.close(fig)
    return tmp


def chart_to_drive_image(chart: ChartSpec, drive) -> str:
    from googleapiclient.http import MediaFileUpload

    png_path = _render_png(chart)
    try:
        media = MediaFileUpload(str(png_path), mimetype="image/png")
        file = drive.files().create(body={"name": png_path.name}, media_body=media).execute()
        file_id = file["id"]
        drive.permissions().create(
            fileId=file_id, body={"type": "anyone", "role": "reader"}
        ).execute()
        return f"https://drive.google.com/uc?id={file_id}"
    finally:
        png_path.unlink(missing_ok=True)
