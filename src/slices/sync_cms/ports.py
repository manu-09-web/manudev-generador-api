from typing import Protocol, Dict, Any, List

class LectorCmsPort(Protocol):
    """Puerto de salida: leer lo que está publicado en el CMS de manu.dev"""
    def ajustes(self) -> Dict[str, Any]:
        ...

    def tema(self) -> Dict[str, Any]:
        ...

    def css(self) -> str:
        ...

    def entradas_publicadas(self) -> List[Dict[str, Any]]:
        ...

class PublicadorPort(Protocol):
    """Puerto de salida: poner el blog armado en internet (Vercel) o en una carpeta local"""
    def publicar(self, archivos: Dict[str, str]) -> str:
        """Recibe {ruta: contenido} y regresa la URL donde quedó el blog"""
        ...

class ArmadorPort(Protocol):
    """Puerto de salida: convertir los datos del CMS en los archivos del blog"""
    def __call__(self, ajustes: Dict[str, Any], tema: Dict[str, Any], css: str,
                 entradas: List[Dict[str, Any]]) -> Dict[str, str]:
        ...

class EstadoConstruccionPort(Protocol):
    """Puerto de salida: recordar cómo va la última construcción"""
    def guardar(self, estado: Dict[str, Any]) -> None:
        ...

    def leer(self) -> Dict[str, Any] | None:
        ...

class SyncCmsPort(Protocol):
    """Puerto de entrada: armar el blog con lo publicado en el CMS y publicarlo"""
    def iniciar(self) -> Dict[str, Any]:
        ...

    def ejecutar(self, build_id: str) -> None:
        ...

    def ultima(self) -> Dict[str, Any] | None:
        ...
