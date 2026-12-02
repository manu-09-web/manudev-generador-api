import os
from pathlib import Path

# Base project path (one level above src)
BASE_DIR = Path(__file__).resolve().parent.parent

# Storage configuration
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", BASE_DIR / "dist"))
SOURCES_DIR = Path(os.getenv("SOURCES_DIR", BASE_DIR / "sources"))

# Database path
SQLITE_DB_PATH = Path(os.getenv("SQLITE_DB_PATH", DATA_DIR / "data.db"))

# Server settings - Port 8001 to coexist with metrics-collector-retriever (8000) and cms-core-api (8080)
PORT = int(os.getenv("PORT", 8001))
HOST = os.getenv("HOST", "0.0.0.0")

# Lee el archivo .env de la carpeta del proyecto (si existe) sin pisar las variables del sistema
_env = BASE_DIR / ".env"
if _env.exists():
    for _linea in _env.read_text(encoding="utf-8").splitlines():
        if _linea.strip() and not _linea.startswith("#") and "=" in _linea:
            _clave, _valor = _linea.split("=", 1)
            os.environ.setdefault(_clave.strip(), _valor.strip())

# Token que el CMS manda para pedir una construcción del blog
GENERADOR_TOKEN = os.getenv("GENERADOR_TOKEN", "dev-generador-token")

# CMS Core de manu.dev (de donde se leen las entradas publicadas)
CMS_URL = os.getenv("CMS_URL", "http://127.0.0.1:8080")
CMS_TOKEN = os.getenv("CMS_TOKEN", "dev-cms-token")

# Vercel: a qué proyecto se sube el blog. Sin VERCEL_TOKEN el blog solo se arma en local (/sitio/)
VERCEL_TOKEN = os.getenv("VERCEL_TOKEN", "")
VERCEL_PROJECT = os.getenv("VERCEL_PROJECT", "manudev-blog")
VERCEL_TEAM_ID = os.getenv("VERCEL_TEAM_ID", "")

# Métricas: cada página del blog lleva beacon.js con esta clave para contar visitas
METRICAS_URL_PUBLICA = os.getenv("METRICAS_URL_PUBLICA", "http://127.0.0.1:8002")
BLOG_BEACON_KEY = os.getenv("BLOG_BEACON_KEY", "pk_live_blog_000000000000000000000000000000")
METRICAS_SITIO = os.getenv("METRICAS_SITIO", "blog-manudev")

# Ensure required directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
SOURCES_DIR.mkdir(parents=True, exist_ok=True)
