# Especificación de Arquitectura y Contrato de Interfaz: API del Generador de Sitios Estáticos de manu.dev (`manudev-generador-api`)

**Autor:** Manuel Herrera · **Versión:** 1.0 · **Base de las rutas:** `/api/v1`

## PASO 1 DE 6: Contexto y Objetivo General

**Servicio:** API del Generador (`manudev-generador-api`), hecha con FastAPI a partir del generador proporcionado por el profesor.

**Objetivo:** Leer del CMS las entradas publicadas, armar con ellas el blog completo en archivos HTML, subirlo a Vercel e informar cómo va la construcción. También genera páginas sueltas a partir de una copia del documento y comprueba que sus archivos no estén dañados.

**Límites (No hace):**

- No crea, edita ni publica documentos: eso lo hace el CMS.
- No decide los colores ni la tipografía: el CSS lo entrega el CMS.
- No cuenta visitas: solo agrega a cada página el script de Métricas.
- No atiende a los lectores: el blog lo sirve Vercel.

**Consumidores:** API del CMS, cliente de pruebas (para las páginas sueltas) y monitor de disponibilidad.

## PASO 2 DE 6: Glosario de Sustantivos del Dominio

| Entidad | Definición en este contexto | ID |
|---|---|---|
| `Construccion` (SiteBuild) | Una corrida que arma el blog completo y lo sube. Solo se conserva la última. | `build_id` (`site-…`) |
| `Pagina` (Page) | Una página suelta generada a partir de un documento. | `page_id` |
| `Instantanea` (Snapshot) | Copia del documento con la que se generó la página. Permite volver a generarla. | — |
| `Bloque` (CanvasBlock) | Cada parte del documento: encabezado, párrafo, código, etc. | `block_id` |
| `Fuentes` (SourceBundle) | Archivos intermedios que se escriben antes de compilar. | `page_id` |
| `Trabajo` (BuildJob) | El proceso de compilar una página. | `build_id` (`bld-…`) |
| `Artefacto` (Artifact) | El HTML final de una página, con su huella SHA-256. | `artifact_id` |

## PASO 3 DE 6: Modelado de Datos e Invariantes

*Simbología: `!` Obligatorio, `?` Opcional, `#` Solo lectura (lo genera el sistema), `@` Inmutable después de crearse.*

### Entidad: `Construccion`

**Estados:** `EN_PROCESO → LISTO` o `EN_PROCESO → FALLO`.

**Atributos:** `build_id` (!#@ String), `status` (!# Enum), `started_at` (!#@ Timestamp), `finished_at` (?# Timestamp), `url` (?# String), `pages` (?# Integer), `error` (?# String).

- **Invariante 1:** Cada construcción arma el blog completo con lo que esté `PUBLICADO` en ese momento, por eso una entrada archivada desaparece.
- **Invariante 2:** Si el CMS o Vercel fallan, el estado pasa a `FALLO` y el motivo queda en `error`.
- **Invariante 3:** Si empieza otra construcción antes de que termine la anterior, solo se informa la más reciente.
- **Invariante 4:** `url` y `pages` solo tienen valor cuando el estado es `LISTO`.

### Entidad: `Pagina`

**Estados:** `GENERATING → COMPLETED` o `GENERATING → FAILED`.

**Atributos:** `page_id` (!@ String; si no llega, lo genera el sistema), `document_id` (! String), `slug` (! String), `content_type` (? String), `status` (!# Enum), `build_id` (?# String), `output_url` (?# String), `source_snapshot` (!# Object), `created_at` (!#@ Timestamp), `updated_at` (!# Timestamp).

- **Invariante 1:** El `slug` no se repite. Si llega uno que ya existe, se vuelve a generar la misma página y conserva su `page_id`.
- **Invariante 2:** La página siempre guarda la instantánea con la que se generó.
- **Invariante 3:** El `page_id` es el nombre de una carpeta, así que no acepta diagonales ni puntos.

### Entidad: `Trabajo`

**Estados:** `PROCESSING → COMPLETED` o `PROCESSING → FAILED`.

**Atributos:** `build_id` (!#@ String), `page_id` (!#@ String), `engine` (!# Enum), `status` (!# Enum), `error_message` (?# String), `started_at` (!#@ Timestamp), `completed_at` (?# Timestamp).

- **Invariante 1:** Si la compilación falla, el trabajo queda en `FAILED` con el motivo.

### Entidad: `Artefacto`

**Estados:** `HEALTHY`, `CORRUPTED` o `MISSING`.

**Atributos:** `artifact_id` (!#@ String), `page_id` (!#@ String), `build_id` (!#@ String), `file_path` (!#@ String), `checksum_sha256` (!# String), `size_bytes` (!# Integer), `mime_type` (!# String), `status` (!# Enum), `created_at` (!#@ Timestamp).

- **Invariante 1:** Un artefacto está sano solo si su archivo existe y su huella SHA-256 coincide con la guardada.
- **Invariante 2:** Antes de entregar el HTML siempre se comprueba la huella. Si el archivo falta o está dañado, se genera de nuevo con la instantánea.

### Objeto: `Bloque`

**Atributos:** `block_id` (? String), `block_type` (! String), `order_index` (? Integer), `content_payload` (! Object), `style_config` (? Object).

- **Invariante 1:** Los bloques se escriben según su `order_index`.

## PASO 4 DE 6: Diccionario de Tipos de Datos

| Campo | Tipo | Formato / Regla | Ejemplo |
|---|---|---|---|
| `build_id` | string | `site-` (blog completo), `bld-` (página) o `bld-rebuild-` (regenerada) | `site-1d7d6a60b6bf` |
| `status` (Construccion) | string | `EN_PROCESO`, `LISTO` o `FALLO` | `LISTO` |
| `url` | string | Dirección del blog publicado | `https://manudev-blog.vercel.app` |
| `pages` | integer | Número de entradas incluidas | `3` |
| `error` | string | Motivo de la falla, máximo 500 caracteres | `No se pudo leer el CMS` |
| `page_id` | string | `^[A-Za-z0-9_-]{1,64}$` | `page-3fa9c2d1b07e` |
| `document_id` | string | ID del documento en el CMS | `01a23563-218a-7a5c-9506-187b6aa26c1e` |
| `slug` | string | Texto único | `mi-primera-app` |
| `content_type` | string | Por defecto `DEV_BLOG` | `DEV_BLOG` |
| `status` (Pagina) | string | `GENERATING`, `COMPLETED` o `FAILED` | `COMPLETED` |
| `status` (Trabajo) | string | `PROCESSING`, `COMPLETED` o `FAILED` | `COMPLETED` |
| `status` (Artefacto) | string | `HEALTHY`, `CORRUPTED` o `MISSING` | `HEALTHY` |
| `engine` | string | `astro`, `hugo` o `quarto` | `hugo` |
| `engine_hint` | string | Motor que se pide; si no es válido, se ignora | `astro` |
| `async_mode` | boolean | Por defecto `false` | `true` |
| `frozen_template` | object | Copia de la plantilla del documento | `{"engine": "astro"}` |
| `metadata_values` | object | Metadatos del documento | `{"tags": ["kotlin"]}` |
| `canvas_blocks` | array | Lista de bloques | `[{"block_type": "PARAGRAPH", "content_payload": {"text": "Hola"}}]` |
| `output_url` | string | Ruta donde se lee el HTML | `/api/v1/pages/page-3fa9c2d1b07e/content` |
| `checksum_sha256` | string | 64 caracteres hexadecimales | `9f86d081884c7d65…` |
| `size_bytes` | integer | Tamaño del HTML | `2048` |
| `auto_repaired` | boolean | `true` si el archivo se tuvo que regenerar | `false` |
| `started_at` | string | ISO 8601 | `2026-12-03T01:55:27Z` |
| `finished_at` | string | ISO 8601 o `null` | `2026-12-03T01:55:29Z` |

**Cómo se elige el motor de una página:** primero `engine_hint`; si no, `frozen_template.engine`; y si tampoco, `quarto` para `DEV_DOC`, `hugo` para los tipos de blog y `astro` para los demás.

## PASO 5 DE 6: Especificación de Endpoints

**Reglas generales:**

- Las rutas de `/sites` piden `Authorization: Bearer <GENERADOR_TOKEN>`. Es el token que usa el CMS.
- Las rutas de `/pages` y `/builds`, que vienen del proyecto original, no piden token.
- Los errores tienen la forma `{"detail": "..."}`. Cuando los datos están mal formados (422), `detail` es la lista de campos con problema.

### A. Blog completo

#### 1. Construir y publicar el blog

- **Ruta:** `POST /api/v1/sites/build`
- **Actor:** API del CMS
- **Operación:** Asíncrona. Responde de inmediato y trabaja en segundo plano.
- **Reglas:** 401 si el token falta o no es válido. Las fallas del CMS o de Vercel no salen aquí: se consultan en la ruta 2.
- **Entra:** sin cuerpo.
- **Sale (202):** `build_id`, `status` (`EN_PROCESO`), `started_at`, `finished_at`, `url`, `pages`, `error` (los últimos cuatro en `null`).

**Lo que pasa en segundo plano:**

1. Lee del CMS los ajustes, el tema, el CSS y todas las entradas `PUBLICADO` de tipo `DEV_BLOG`.
2. Arma `index.html`, una página por entrada (`blog/{slug}/index.html`), `estilos.css`, `rss.xml` y `404.html`.
3. Sube los archivos a Vercel. Sin `VERCEL_TOKEN`, los deja en una carpeta local que se ve en `/sitio/`.
4. Guarda el resultado como `LISTO` o `FALLO`.

#### 2. Consultar la última construcción

- **Ruta:** `GET /api/v1/sites/builds/latest`
- **Actor:** API del CMS
- **Reglas:** 401 si el token falta o no es válido.
- **Entra:** sin parámetros.
- **Sale (200):** la `Construccion` completa, o `null` si todavía no hay ninguna.

### B. Páginas sueltas

#### 3. Generar una página

- **Ruta:** `POST /api/v1/pages`
- **Actor:** Cliente de pruebas
- **Operación:** Síncrona por defecto. Con `async_mode = true`, en segundo plano.
- **Reglas:** 400 si la compilación falla; 422 si falta `document_id` o `slug`, o si `page_id` no es válido; 500 si ocurre un error inesperado. En los casos 400 y 500 la página queda en `FAILED`.
- **Entra:** `page_id?`, `document_id`, `slug`, `content_type?`, `frozen_template?{}`, `canvas_blocks?[]`, `metadata_values?{}`, `engine_hint?`, `async_mode?`.
- **Sale (201/202):** `page_id`, `document_id`, `slug`, `content_type`, `status`, `build_id`, `output_url`, `checksum_sha256?`, `engine?`, `created_at`. Es 201 con la página terminada y 202 cuando sigue en `GENERATING`.

#### 4. Consultar una página

- **Ruta:** `GET /api/v1/pages/{page_id}`
- **Actor:** Cliente de pruebas
- **Reglas:** 404 si no existe.
- **Entra:** `page_id` (en la ruta).
- **Sale (200):** los mismos datos de la ruta 3, con `engine` en `null`.

#### 5. Leer el HTML de una página

- **Ruta:** `GET /api/v1/pages/{page_id}/content`
- **Actor:** Navegador
- **Operación:** Comprueba la huella y, si hace falta, repara el archivo antes de responder.
- **Reglas:** 404 si la página o su artefacto no existen; 500 si no se pudo reparar.
- **Entra:** `page_id` (en la ruta).
- **Sale (200):** `text/html`.

#### 6. Verificar la integridad

- **Ruta:** `GET /api/v1/pages/{page_id}/verify`
- **Actor:** Cliente de pruebas
- **Reglas:** 404 si la página o su artefacto no existen; 500 si no se pudo comprobar.
- **Entra:** `?auto_repair` (por defecto `true`).
- **Sale (200):** `page_id`, `status`, `checksum_sha256?`, `size_bytes?`, `auto_repaired`, `message?`.

#### 7. Volver a generar una página

- **Ruta:** `POST /api/v1/pages/{page_id}/rebuild`
- **Actor:** Cliente de pruebas
- **Reglas:** 404 si no existe; 500 si falla la compilación. Usa la instantánea guardada, no vuelve a leer el CMS.
- **Entra:** `page_id` (en la ruta).
- **Sale (200):** los mismos datos de la ruta 4, con un `build_id` nuevo.

#### 8. Consultar un trabajo

- **Ruta:** `GET /api/v1/builds/{build_id}`
- **Actor:** Cliente de pruebas
- **Reglas:** 404 si no existe. Es solo para los trabajos de páginas (`bld-…`).
- **Entra:** `build_id` (en la ruta).
- **Sale (200):** `build_id`, `page_id`, `engine`, `status`, `error_message?`, `started_at`, `completed_at?`.

### C. Operación

| # | Ruta | Actor | Qué hace | Sale |
|---|---|---|---|---|
| 9 | `GET /health` | Monitor | Dice si el servicio está encendido, sin token | 200 `status`, `service` |
| 10 | `GET /sitio/` | Navegador | Muestra el blog armado en local, cuando no hay `VERCEL_TOKEN` | 200 `text/html` |

Estas dos rutas no llevan `/api/v1`.

### Catálogo de errores

| HTTP | Cuándo | Rutas |
|---|---|---|
| 400 | Falló la compilación de la página | 3 |
| 401 | El token falta o no es válido | 1, 2 |
| 404 | La página, el artefacto o el trabajo no existe | 4, 5, 6, 7, 8 |
| 422 | Los datos están mal formados | 3, 6 |
| 500 | Error inesperado al generar, leer o reparar | 3, 5, 6, 7 |

**Fallas de la construcción del blog (campo `error`):** no se pudo leer el CMS, no se pudo conectar con Vercel, Vercel rechazó el token o Vercel respondió con error.

## PASO 6 DE 6: Tabla de Relevo y Priorización

| Vecino | Rol | Obligación impuesta | Prio |
|---|---|---|---|
| **API del CMS** | Productor y fuente de verdad | Pedir la construcción con el token y responder en menos de 60 s los ajustes, el tema, el CSS y las entradas publicadas. | 1 |
| **Vercel** | Soporte (publicación) | Recibir los archivos en menos de 120 s y servir el blog a los lectores. | 1 |
| **API de Métricas** | Soporte | Servir `beacon.js` y recibir las visitas de cada página. Si no responde, el blog se sigue viendo. | 2 |
| **Render** | Soporte (alojamiento planeado) | Mantener encendido el contenedor. Todavía no está desplegado. | 2 |
| **SQLite y disco local** | Soporte | Guardar las páginas sueltas, sus artefactos y el estado de la última construcción. | 3 |

## Anexo A: Organización del código (hexagonal y por rebanadas)

El proyecto conserva la arquitectura original: cada función es una **rebanada** (slice) y se comunica con el exterior por medio de **puertos** (contratos) y **adaptadores** (quién los cumple).

| Parte | Carpeta | Responsabilidad |
|---|---|---|
| Entidades y errores | `src/core/` | Cómo son los datos. No depende de nada más. |
| Adaptadores de entrada | `src/adapters/driving/` | Reciben la petición HTTP y llaman a un puerto. Equivalen a los controllers. |
| Servicios | `src/slices/*/service.py` | La lógica de cada función. Equivalen a los services. |
| Puertos | `src/slices/*/ports.py` | Los contratos que usan los servicios. |
| Adaptadores de salida | `src/adapters/driven/` y `src/slices/*/adapters/` | SQLite, disco, CMS y Vercel. Equivalen a los repositories. |
| Armado | `src/main.py` | Decide qué adaptador cumple cada puerto. |

**Rebanadas:** `sync_cms` (blog completo), `generate_sources` (escribe las fuentes), `compile_artifact` (compila y calcula la huella) y `manage_artifacts` (entrega, verifica y repara).

**Ejemplo, al publicar el blog:** `sync_router` recibe la petición; `SyncCmsService` pide los datos por `LectorCmsPort`, arma los archivos por `ArmadorPort` y los publica por `PublicadorPort`. En internet ese último puerto lo cumple `VercelApiAdapter` y en local `CarpetaLocalAdapter`, sin cambiar el servicio.

**Tablas (SQLite):** `pages`, `builds` y `artifacts`.

## Anexo B: Diferencias con el proyecto original

| Proyecto original | Lo implementado | Motivo |
|---|---|---|
| El CMS manda cada documento al generador | Se agregó la rebanada `sync_cms`, que lee lo publicado y arma el blog completo | La portada y el RSS cambian con cada entrada |
| Genera páginas sueltas con Astro, Hugo o Quarto | Se conserva, pero el blog no las usa: tiene su propio armado en HTML | El diseño del blog depende de la plantilla elegida en el CMS |
| Los archivos se quedan en el servidor | El blog se sube a Vercel | Para que esté en internet |
| Los servicios creaban sus propios adaptadores | Los reciben desde `main.py` por medio de puertos | Para respetar la arquitectura hexagonal |
| Una página en segundo plano que fallaba se quedaba en `GENERATING` | Ahora queda en `FAILED` | Para poder saber que falló |

**Limitaciones conocidas:**

- Los motores `astro`, `hugo` y `quarto` escriben un HTML sencillo con Python; no ejecutan esas herramientas.
- Si el servidor no tiene disco permanente, al reiniciarse se pierden las páginas sueltas y el estado de la última construcción. El blog ya publicado en Vercel no se pierde.
