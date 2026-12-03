from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import SQLITE_DB_PATH
from src.shared.database import init_db
from src.adapters.driven.sqlite_page_repository import SqlitePageRepository
from src.adapters.driven.sqlite_artifact_repository import SqliteArtifactRepository
from src.adapters.driven.local_storage_adapter import LocalStorageAdapter
from src.slices.generate_sources.service import GenerateSourcesService
from src.slices.compile_artifact.service import CompileArtifactService
from src.slices.manage_artifacts.service import ManageArtifactsService
from src.adapters.driving.router import router, set_dependencies
from src.adapters.driving.sync_router import router as sync_router, set_sync_service
from src.core.entities import EngineType
from src.slices.generate_sources.adapters import AstroSourceTransformer, HugoSourceTransformer, QuartoSourceTransformer
from src.slices.compile_artifact.adapters import AstroCompilerAdapter, HugoCompilerAdapter, QuartoCompilerAdapter
from src.slices.sync_cms.service import SyncCmsService
from src.slices.sync_cms.adapters.cms_manudev import CmsManudevAdapter
from src.slices.sync_cms.adapters.vercel_api import VercelApiAdapter
from src.slices.sync_cms.adapters.carpeta_local import CarpetaLocalAdapter, CARPETA_SITIO
from src.slices.sync_cms.adapters.estado_en_archivo import EstadoEnArchivoAdapter
from src.slices.sync_cms.adapters.plantilla_blog import armar_sitio
from src.config import VERCEL_TOKEN
from fastapi.staticfiles import StaticFiles

# Ensure database schema is initialized on load
init_db(SQLITE_DB_PATH)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database schema on server startup
    init_db(SQLITE_DB_PATH)
    yield

app = FastAPI(
    title="static_pages_generator",
    description="Hexagonal & Vertical Slice Static Page Generator Pipeline",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Composition Root - Wire Dependencies
page_repo = SqlitePageRepository()
artifact_repo = SqliteArtifactRepository()
storage = LocalStorageAdapter()

generate_service = GenerateSourcesService(
    storage_port=storage,
    transformers={
        EngineType.ASTRO: AstroSourceTransformer(),
        EngineType.HUGO: HugoSourceTransformer(),
        EngineType.QUARTO: QuartoSourceTransformer(),
    }
)
compile_service = CompileArtifactService(
    storage_port=storage,
    artifact_repo=artifact_repo,
    build_repo=page_repo,
    compilers={
        EngineType.ASTRO: AstroCompilerAdapter(),
        EngineType.HUGO: HugoCompilerAdapter(),
        EngineType.QUARTO: QuartoCompilerAdapter(),
    }
)
manage_service = ManageArtifactsService(
    artifact_repo=artifact_repo,
    page_repo=page_repo,
    storage=storage,
    generate_service=generate_service,
    compile_service=compile_service
)

set_dependencies(
    page_repo=page_repo,
    artifact_repo=artifact_repo,
    generate_service=generate_service,
    compile_service=compile_service,
    manage_service=manage_service
)

# Con VERCEL_TOKEN el blog se sube a Vercel; sin él se queda en dist/sitio (para probar en local)
set_sync_service(SyncCmsService(
    lector_cms=CmsManudevAdapter(),
    armar_sitio=armar_sitio,
    publicador=VercelApiAdapter() if VERCEL_TOKEN else CarpetaLocalAdapter(),
    estado=EstadoEnArchivoAdapter(),
))

app.include_router(router)
app.include_router(sync_router)

CARPETA_SITIO.mkdir(parents=True, exist_ok=True)
app.mount("/sitio", StaticFiles(directory=CARPETA_SITIO, html=True), name="sitio")

@app.get("/health")
def health():
    return {"status": "ok", "service": "static_pages_generator"}

if __name__ == "__main__":
    import uvicorn
    from src.config import HOST, PORT
    uvicorn.run("src.main:app", host=HOST, port=PORT, reload=True)
