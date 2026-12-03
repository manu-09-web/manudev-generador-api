import json
from pathlib import Path
from typing import Any, Dict
from src.config import DATA_DIR

class EstadoEnArchivoAdapter:
    """Guarda el estado de la última construcción en un archivo JSON, para que el panel pueda consultarlo."""

    def __init__(self, archivo: Path = DATA_DIR / "ultima_construccion.json"):
        self.archivo = archivo

    def guardar(self, estado: Dict[str, Any]) -> None:
        self.archivo.write_text(json.dumps(estado), encoding="utf-8")

    def leer(self) -> Dict[str, Any] | None:
        return json.loads(self.archivo.read_text(encoding="utf-8")) if self.archivo.exists() else None
