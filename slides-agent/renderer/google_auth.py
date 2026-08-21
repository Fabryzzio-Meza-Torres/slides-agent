"""
Autenticación OAuth (flujo de "app de escritorio") para Slides + Drive.

La primera vez que corres el pipeline se abre el navegador para dar
consentimiento con tu cuenta de Google; después reutiliza token.json y
solo refresca en silencio. No necesitas una Service Account para uso
personal — eso agrega fricción (compartir la plantilla explícitamente,
gestionar una cuenta de servicio) que no vale la pena para este caso.

Si en el futuro corres esto en un servidor sin navegador (ej. un cron
job), ahí sí conviene migrar a Service Account con domain-wide delegation.
"""
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/presentations",
    "https://www.googleapis.com/auth/drive",
]

ROOT = Path(__file__).parent.parent
CREDENTIALS_PATH = ROOT / "credentials.json"
TOKEN_PATH = ROOT / "token.json"


def get_credentials() -> Credentials:
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise FileNotFoundError(
                    f"Falta {CREDENTIALS_PATH}. Descárgalo desde Google Cloud "
                    "Console (OAuth Client ID tipo 'Desktop app') y guárdalo "
                    "con ese nombre en la raíz del proyecto. Ver README paso 1."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json())

    return creds


def slides_service():
    return build("slides", "v1", credentials=get_credentials())


def drive_service():
    return build("drive", "v3", credentials=get_credentials())
