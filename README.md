# manu.dev · API del Generador

Servicio hecho con **FastAPI** que lee del CMS las entradas publicadas, arma el blog completo en HTML y lo sube a
**Vercel**. También genera páginas sueltas y comprueba que sus archivos no estén dañados.
Parte del generador proporcionado por el profesor y conserva su **arquitectura hexagonal por rebanadas**.

- **Documentación de la API:** [PDF](docs/Especificacion_API_Generador_v1.pdf) · [Markdown](docs/Especificacion_API_Generador_v1.md)
- **Contrato OpenAPI:** [api/openapi.yaml](api/openapi.yaml)
- **API del CMS:** [manudev-cms-api](https://github.com/manu-09-web/manudev-cms-api)

| Puerto | Token de desarrollo | Datos |
|---|---|---|
| 8001 | `dev-generador-token` (variable `GENERADOR_TOKEN`) | SQLite y archivos en disco |

## Estructura

Una petición entra por un **adaptador de entrada**, la atiende el **servicio** de una rebanada y el servicio usa
**puertos** (contratos) para llegar a los **adaptadores de salida**. `main.py` decide qué adaptador cumple cada puerto.

| Parte | Carpeta | Equivale a |
|---|---|---|
| Adaptadores de entrada | `src/adapters/driving/` | Controllers |
| Servicios | `src/slices/*/service.py` | Services |
| Adaptadores de salida | `src/adapters/driven/` y `src/slices/*/adapters/` | Repositories |
| Entidades | `src/core/` | Models |

```
static-sites-generator/
├── src/
│   ├── main.py                          ← arma la app y conecta puertos con adaptadores
│   ├── config.py                        ← variables de entorno
│   ├── core/
│   │   ├── entities.py                  ← Page, BuildJob, Artifact, CanvasBlock...
│   │   └── errors.py
│   ├── adapters/
│   │   ├── driving/                     ← lo que entra (HTTP)
│   │   │   ├── sync_router.py           ← /sites: blog completo
│   │   │   ├── router.py                ← /pages y /builds: páginas sueltas
│   │   │   └── schemas.py               ← forma de las peticiones y respuestas
│   │   └── driven/                      ← lo que sale (datos)
│   │       ├── sqlite_page_repository.py
│   │       ├── sqlite_artifact_repository.py
│   │       └── local_storage_adapter.py
│   ├── slices/                          ← una carpeta por función
│   │   ├── sync_cms/                    ← blog completo (agregada para manu.dev)
│   │   │   ├── ports.py
│   │   │   ├── service.py
│   │   │   └── adapters/
│   │   │       ├── cms_manudev.py       ← lee el CMS
│   │   │       ├── plantilla_blog.py    ← arma el HTML, el RSS y el 404
│   │   │       ├── vercel_api.py        ← sube los archivos a Vercel
│   │   │       ├── carpeta_local.py     ← los deja en dist/sitio si no hay token
│   │   │       └── estado_en_archivo.py ← guarda el estado de la última construcción
│   │   ├── generate_sources/            ← escribe los archivos intermedios
│   │   │   ├── ports.py   service.py
│   │   │   └── adapters/                ← astro, hugo y quarto
│   │   ├── compile_artifact/            ← compila a HTML y calcula la huella SHA-256
│   │   │   ├── ports.py   service.py
│   │   │   └── adapters/                ← astro, hugo y quarto
│   │   └── manage_artifacts/            ← entrega, verifica y repara
│   │       └── ports.py   service.py
│   └── shared/                          ← conexión a SQLite y manejo de archivos
├── api/openapi.yaml                     ← contrato generado desde el código
├── docs/                                ← especificación de la API
├── tests/test_api.py
├── pruebas-curl.txt
├── Dockerfile   docker-compose.yml   render.yaml
└── requirements.txt
```

## Instalar y correr

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn src.main:app --port 8001 --reload
```

Documentación interactiva: http://localhost:8001/docs · Pruebas: `pruebas-curl.txt`.

Con Docker: `docker compose up -d --build`.

## Rutas

| # | Método y ruta | Qué hace | Token |
|---|---|---|---|
| 1 | `POST /api/v1/sites/build` | Armar el blog completo y subirlo (202) | Sí |
| 2 | `GET /api/v1/sites/builds/latest` | Estado de la última construcción | Sí |
| 3 | `POST /api/v1/pages` | Generar una página suelta (201, o 202 con `async_mode`) | No |
| 4 | `GET /api/v1/pages/{page_id}` | Ver una página | No |
| 5 | `GET /api/v1/pages/{page_id}/content` | Leer su HTML (se repara si está dañado) | No |
| 6 | `GET /api/v1/pages/{page_id}/verify` | Verificar su huella SHA-256 | No |
| 7 | `POST /api/v1/pages/{page_id}/rebuild` | Volver a generarla | No |
| 8 | `GET /api/v1/builds/{build_id}` | Ver un trabajo de compilación | No |
| 9 | `GET /health` | Saber si el servicio está encendido | No |

## Variables de entorno

Se pueden poner en un archivo `.env`, que **no se sube a GitHub**.

| Variable | Por defecto | Para qué |
|---|---|---|
| `GENERADOR_TOKEN` | `dev-generador-token` | Token que manda el CMS |
| `CMS_URL` | `http://127.0.0.1:8080` | Dirección del CMS |
| `CMS_TOKEN` | `dev-cms-token` | Token para leer el CMS |
| `VERCEL_TOKEN` | (vacío) | Para subir el blog. Vacío: se queda en `/sitio/` |
| `VERCEL_PROJECT` | `manudev-blog` | Proyecto de Vercel donde se publica |
| `VERCEL_TEAM_ID` | (vacío) | Solo si el proyecto es de un equipo |
| `METRICAS_URL_PUBLICA` | `http://127.0.0.1:8002` | De dónde carga el blog `beacon.js` |
| `BLOG_BEACON_KEY` | clave de desarrollo | Clave pública del blog en Métricas |
| `METRICAS_SITIO` | `blog-manudev` | Nombre del sitio en Métricas |
| `DATA_DIR`, `STORAGE_DIR`, `SOURCES_DIR`, `SQLITE_DB_PATH` | `data`, `dist`, `sources`, `data/data.db` | Dónde se guarda todo |

## Pruebas

```powershell
python -m unittest tests.test_api
```
