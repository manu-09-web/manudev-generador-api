import uuid
from datetime import datetime, timezone
from typing import Dict, Any
from .ports import SyncCmsPort, LectorCmsPort, PublicadorPort, ArmadorPort, EstadoConstruccionPort

def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()

class SyncCmsService(SyncCmsPort):
    def __init__(self, lector_cms: LectorCmsPort, armar_sitio: ArmadorPort, publicador: PublicadorPort,
                 estado: EstadoConstruccionPort):
        self.lector_cms = lector_cms
        self.armar_sitio = armar_sitio
        self.publicador = publicador
        self.estado = estado

    def ultima(self) -> Dict[str, Any] | None:
        return self.estado.leer()

    def iniciar(self) -> Dict[str, Any]:
        """Registra la construcción como EN_PROCESO; el trabajo real lo hace ejecutar() en segundo plano."""
        estado = {"build_id": f"site-{uuid.uuid4().hex[:12]}", "status": "EN_PROCESO",
                  "started_at": _ahora(), "finished_at": None, "url": None, "pages": None, "error": None}
        self.estado.guardar(estado)
        return estado

    def ejecutar(self, build_id: str) -> None:
        estado = self.ultima() or {}
        try:
            ajustes = self.lector_cms.ajustes()
            tema = self.lector_cms.tema()
            css = self.lector_cms.css()
            entradas = self.lector_cms.entradas_publicadas()
            archivos = self.armar_sitio(ajustes, tema, css, entradas)
            url = self.publicador.publicar(archivos)
            estado.update(status="LISTO", url=url, pages=len(entradas))
        except Exception as e:
            # Cualquier falla (CMS caído, Vercel rechazó el token...) queda escrita para verla en el panel
            estado.update(status="FALLO", error=str(e)[:500])
        # Si mientras tanto empezó otra construcción, esta ya no se reporta
        if (self.ultima() or {}).get("build_id") == build_id:
            estado["finished_at"] = _ahora()
            self.estado.guardar(estado)
