import shutil
from typing import Dict
import os
from src.config import STORAGE_DIR, PORT

CARPETA_SITIO = STORAGE_DIR / "sitio"

class CarpetaLocalAdapter:
    """Para probar sin Vercel: deja el blog en dist/sitio y el Generador lo sirve en /sitio/."""

    def publicar(self, archivos: Dict[str, str]) -> str:
        if CARPETA_SITIO.exists():
            shutil.rmtree(CARPETA_SITIO)
        for ruta, contenido in archivos.items():
            destino = CARPETA_SITIO / ruta
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(contenido, encoding="utf-8")
        # Dirección completa para que el enlace del panel lleve al Generador y no al propio panel
        return os.getenv("URL_SITIO_LOCAL", f"http://127.0.0.1:{PORT}/sitio")
