import secrets
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Header
from fastapi.responses import JSONResponse
from src.config import GENERADOR_TOKEN
from src.slices.sync_cms.ports import SyncCmsPort

def verificar_token(authorization: str | None = Header(None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    if not secrets.compare_digest(token.encode(), GENERADOR_TOKEN.encode()):
        raise HTTPException(status_code=401, detail="Token del generador inválido.")

router = APIRouter(prefix="/api/v1/sites", dependencies=[Depends(verificar_token)])

_sync_service: Optional[SyncCmsPort] = None

def set_sync_service(sync_service: SyncCmsPort):
    global _sync_service
    _sync_service = sync_service

@router.post("/build", status_code=202)
def construir_blog(tareas: BackgroundTasks):
    # Responde al momento (202) y arma + sube el blog en segundo plano
    estado = _sync_service.iniciar()
    tareas.add_task(_sync_service.ejecutar, estado["build_id"])
    return JSONResponse(status_code=202, content=estado)

@router.get("/builds/latest")
def ultima_construccion():
    return _sync_service.ultima()
