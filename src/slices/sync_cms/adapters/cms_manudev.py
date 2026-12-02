import httpx
from typing import Dict, Any, List
from src.config import CMS_URL, CMS_TOKEN
from src.core.errors import CmsNoDisponibleError

class CmsManudevAdapter:
    def __init__(self):
        self.encabezados = {"Authorization": f"Bearer {CMS_TOKEN}"}

    def _pedir(self, ruta: str, parametros: Dict[str, Any] | None = None, como_texto: bool = False) -> Any:
        try:
            # 60 s: en Vercel el CMS puede tardar en arrancar en frío
            respuesta = httpx.get(f"{CMS_URL}{ruta}", params=parametros, headers=self.encabezados, timeout=60)
            respuesta.raise_for_status()
        except httpx.HTTPError as e:
            raise CmsNoDisponibleError(str(e))
        return respuesta.text if como_texto else respuesta.json()

    def ajustes(self) -> Dict[str, Any]:
        return self._pedir("/api/v1/blog")

    def tema(self) -> Dict[str, Any]:
        return self._pedir("/api/v1/blog/theme")

    def css(self) -> str:
        # El CSS del blog lo arma el CMS a partir de la plantilla elegida como tema
        return self._pedir("/api/v1/blog/theme.css", como_texto=True)

    def entradas_publicadas(self) -> List[Dict[str, Any]]:
        entradas: List[Dict[str, Any]] = []
        cursor = None
        while True:
            parametros = {"status": "PUBLICADO", "content_type": "DEV_BLOG", "limit": 100}
            if cursor:
                parametros["cursor"] = cursor
            pagina = self._pedir("/api/v1/documents", parametros)
            # El listado trae la versión corta; cada entrada completa (con bloques) se pide aparte
            entradas += [self._pedir(f"/api/v1/documents/{d['document_id']}") for d in pagina["items"]]
            cursor = pagina["next_cursor"]
            if not cursor:
                return entradas
