from typing import Protocol, Dict, Any, Optional, Tuple
from src.core.entities import Artifact, ArtifactStatus, BuildJob, Page

class PageRepositoryPort(Protocol):
    """Secondary Port: Pages and build jobs"""
    def save_page(self, page: Page) -> None:
        ...

    def get_page(self, page_id: str) -> Optional[Page]:
        ...

    def get_by_slug(self, slug: str) -> Optional[Page]:
        ...

    def get_build(self, build_id: str) -> Optional[BuildJob]:
        ...

class ArtifactQueryPort(Protocol):
    """Secondary Port: Artifact records lookup and status changes"""
    def get_by_page_id(self, page_id: str) -> Optional[Artifact]:
        ...

    def update_status(self, artifact_id: str, status: ArtifactStatus) -> None:
        ...

class ArtifactFilePort(Protocol):
    """Secondary Port: Reading and verifying physical artifact files"""
    def read_artifact(self, file_path: str) -> bytes:
        ...

    def artifact_exists(self, file_path: str) -> bool:
        ...

    def verify_artifact(self, file_path: str, expected_sha: str) -> bool:
        ...

class ManageArtifactsPort(Protocol):
    """Inbound Port for artifact inspection, integrity verification, auto-recovery and content serving"""
    def get_content(self, page_id: str) -> Tuple[bytes, str]:
        """Returns (content_bytes, mime_type)"""
        ...

    def verify_integrity(self, page_id: str, auto_repair: bool = True) -> Dict[str, Any]:
        """Verifies disk existence and SHA-256 hash match, auto-recovering if needed"""
        ...

    def rebuild(self, page_id: str) -> Artifact:
        """Forces a rebuild from the stored immutable snapshot"""
        ...
