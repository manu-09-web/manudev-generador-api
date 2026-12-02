import httpx
from typing import Dict
from src.config import VERCEL_TOKEN, VERCEL_PROJECT, VERCEL_TEAM_ID
from src.core.errors import BuildExecutionError

class VercelApiAdapter:
    """Sube el blog ya armado a Vercel con su API (un "deployment" con los archivos dentro).
    Si el proyecto no existe, Vercel lo crea con el nombre VERCEL_PROJECT."""

    def publicar(self, archivos: Dict[str, str]) -> str:
        cuerpo = {
            "name": VERCEL_PROJECT,
            "target": "production",
            "files": [{"file": ruta, "data": contenido} for ruta, contenido in archivos.items()],
            # Son archivos HTML listos: Vercel no tiene que instalar ni compilar nada
            "projectSettings": {"framework": None, "buildCommand": None, "installCommand": None,
                                "outputDirectory": None},
        }
        parametros = {"skipAutoDetectionConfirmation": "1"}
        if VERCEL_TEAM_ID:
            parametros["teamId"] = VERCEL_TEAM_ID
        try:
            respuesta = httpx.post("https://api.vercel.com/v13/deployments", json=cuerpo, params=parametros,
                                   headers={"Authorization": f"Bearer {VERCEL_TOKEN}"}, timeout=120)
        except httpx.HTTPError as e:
            raise BuildExecutionError(f"No se pudo conectar con Vercel: {e}")
        if respuesta.status_code == 403:
            raise BuildExecutionError("Vercel rechazó el token (VERCEL_TOKEN): créalo de nuevo con acceso a tu cuenta.")
        if respuesta.status_code >= 400:
            raise BuildExecutionError(f"Vercel respondió {respuesta.status_code}: {respuesta.text[:300]}")
        return f"https://{VERCEL_PROJECT}.vercel.app"
