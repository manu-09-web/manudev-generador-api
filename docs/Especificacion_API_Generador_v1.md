# Especificación de Arquitectura y Contrato de Interfaz: API del Generador de Sitios Estáticos de manu.dev (`manudev-generador-api`)

**Autor:** Manuel Herrera · **Versión:** 1.0 · **Base de las rutas:** `/api/v1`

## PASO 1 DE 6: Contexto y Objetivo General

**Servicio:** API del Generador (`manudev-generador-api`). Está hecha con FastAPI y parte del generador que nos dio el profesor.

**Objetivo:** Esta API arma mi blog. Le pide al CMS las entradas publicadas, hace las páginas en HTML y las sube a Vercel. Mientras trabaja se le puede preguntar cómo va. También puede generar una página suelta y revisar que su archivo no se haya dañado, que es lo que ya hacía el proyecto original.

**Límites (No hace):**

- No crea, edita ni publica entradas. Eso es del CMS.
- No decide los colores ni la letra del blog, porque el CSS se lo da el CMS.
- No cuenta visitas. Solo pone en cada página el script de Métricas.
- No atiende a los lectores. Ellos entran al blog que está en Vercel.

**Consumidores:** la API del CMS, un monitor que revisa si está encendida y quien pruebe las páginas sueltas.

## PASO 2 DE 6: Glosario de Sustantivos del Dominio

| Entidad | Definición en este contexto | ID |
|---|---|---|
| `Construccion` (SiteBuild) | Cada vez que se arma y se sube el blog. Solo se guarda la última. | `build_id` (`site-…`) |
| `Pagina` (Page) | Una página suelta generada a partir de un documento. | `page_id` |
| `Instantanea` (Snapshot) | Copia del documento con la que se hizo la página. Sirve para volver a hacerla. | No lleva |
| `Bloque` (CanvasBlock) | Cada parte del documento: encabezado, párrafo, código, etc. | `block_id` |
| `Fuentes` (SourceBundle) | Archivos intermedios que se escriben antes de compilar. | `page_id` |
| `Trabajo` (BuildJob) | El proceso de compilar una página. | `build_id` (`bld-…`) |
| `Artefacto` (Artifact) | El HTML final de una página, con su huella SHA-256. | `artifact_id` |

## PASO 3 DE 6: Modelado de Datos e Invariantes

Símbolos que uso: `!` obligatorio, `?` opcional, `#` solo lectura y `@` no cambia después de crearse.

### Entidad: `Construccion`

**Estados:** `EN_PROCESO → LISTO` o `EN_PROCESO → FALLO`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `build_id` | String | `! # @` | Identificador de la construcción |
| `status` | Enum | `! #` | Cómo va |
| `started_at` | Timestamp | `! # @` | Cuándo empezó |
| `finished_at` | Timestamp | `? #` | Cuándo terminó |
| `url` | String | `? #` | Dirección del blog publicado |
| `pages` | Integer | `? #` | Cuántas entradas incluyó |
| `error` | String | `? #` | Motivo, si falló |

- **Invariante 1:** Siempre se arma el blog completo con lo que esté `PUBLICADO` en ese momento. Por eso, si archivo una entrada, en la siguiente construcción ya no sale.
- **Invariante 2:** Si el CMS o Vercel fallan, el estado pasa a `FALLO` y el motivo queda en `error`.
- **Invariante 3:** Si empieza otra construcción antes de que termine la anterior, solo se informa la más reciente.
- **Invariante 4:** `url` y `pages` solo tienen valor cuando el estado es `LISTO`.

### Entidad: `Pagina`

**Estados:** `GENERATING → COMPLETED` o `GENERATING → FAILED`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `page_id` | String | `! @` | Identificador de la página. Si no llega, lo genera el sistema |
| `document_id` | String | `!` | Documento del CMS del que sale |
| `slug` | String | `!` | Nombre único de la página |
| `content_type` | String | `?` | Tipo de documento |
| `status` | Enum | `! #` | Cómo va |
| `build_id` | String | `? #` | Último trabajo que la generó |
| `output_url` | String | `? #` | Ruta donde se lee el HTML |
| `source_snapshot` | Object | `! #` | Copia del documento con la que se generó |
| `created_at` | Timestamp | `! # @` | Cuándo se creó |
| `updated_at` | Timestamp | `! #` | Última vez que cambió |

- **Invariante 1:** El `slug` no se repite. Si llega uno que ya existe, se vuelve a generar la misma página y conserva su `page_id`.
- **Invariante 2:** La página guarda la copia del documento con la que se generó.
- **Invariante 3:** El `page_id` es el nombre de una carpeta, así que no acepta diagonales ni puntos.

### Entidad: `Trabajo`

**Estados:** `PROCESSING → COMPLETED` o `PROCESSING → FAILED`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `build_id` | String | `! # @` | Identificador del trabajo |
| `page_id` | String | `! # @` | Página que se está generando |
| `engine` | Enum | `! #` | Motor que se usa |
| `status` | Enum | `! #` | Cómo va |
| `error_message` | String | `? #` | Motivo, si falló |
| `started_at` | Timestamp | `! # @` | Cuándo empezó |
| `completed_at` | Timestamp | `? #` | Cuándo terminó |

- **Invariante 1:** Si la compilación falla, el trabajo queda en `FAILED` con el motivo.

### Entidad: `Artefacto`

**Estados:** `HEALTHY`, `CORRUPTED` o `MISSING`.

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `artifact_id` | String | `! # @` | Identificador del artefacto |
| `page_id` | String | `! # @` | Página a la que pertenece |
| `build_id` | String | `! # @` | Trabajo que lo generó |
| `file_path` | String | `! # @` | Dónde está el archivo |
| `checksum_sha256` | String | `! #` | Huella para saber si el archivo cambió |
| `size_bytes` | Integer | `! #` | Tamaño del archivo |
| `mime_type` | String | `! #` | Tipo de archivo (text/html) |
| `status` | Enum | `! #` | Si está sano, dañado o no existe |
| `created_at` | Timestamp | `! # @` | Cuándo se creó |

- **Invariante 1:** Un artefacto está sano solo si su archivo existe y su huella SHA-256 coincide con la guardada.
- **Invariante 2:** Antes de entregar el HTML siempre se comprueba la huella. Si el archivo falta o está dañado, se genera de nuevo con la instantánea.

### Objeto: `Bloque`

**Atributos:**

| Atributo | Tipo | Símbolo | Qué es |
|---|---|---|---|
| `block_id` | String | `?` | Identificador del bloque |
| `block_type` | String | `!` | Tipo de bloque |
| `order_index` | Integer | `?` | Posición en el documento |
| `content_payload` | Object | `!` | Contenido. Cambia según el tipo de bloque |
| `style_config` | Object | `?` | Estilo propio del bloque |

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
| **API del CMS** | Productor | Pedir la construcción con el token y responder en menos de 60 s los ajustes, el tema, el CSS y las entradas publicadas. | 1 |
| **Vercel** | Soporte (publicación) | Recibir los archivos en menos de 120 s y servir el blog a los lectores. | 1 |
| **API de Métricas** | Soporte | Servir `beacon.js` y recibir las visitas de cada página. Si no responde, el blog se sigue viendo. | 2 |
| **Render** | Soporte (alojamiento planeado) | Mantener encendido el contenedor. Todavía no está desplegado. | 2 |
| **SQLite y disco local** | Soporte | Guardar las páginas sueltas, sus artefactos y el estado de la última construcción. | 3 |

## Anexo A: Cómo está organizado el código

Dejé la arquitectura que ya traía el proyecto, que es hexagonal. Cada función está en su propia carpeta (una rebanada o slice) y no habla directo con la base de datos ni con Vercel. Lo hace por medio de puertos, que son los contratos, y de adaptadores, que son las clases que los cumplen.

- `src/adapters/driving/` recibe las peticiones HTTP. Son como los controllers.
- `src/slices/*/service.py` tiene la lógica de cada función. Son como los services.
- `src/slices/*/ports.py` tiene los contratos que usa cada service.
- `src/adapters/driven/` y `src/slices/*/adapters/` hablan con SQLite, el disco, el CMS y Vercel. Son como los repositories.
- `src/core/` tiene las entidades y los errores. Son como los models.
- `src/main.py` decide qué adaptador usa cada puerto.

Hay cuatro rebanadas: `sync_cms` arma el blog completo, `generate_sources` escribe los archivos intermedios, `compile_artifact` los convierte a HTML y calcula la huella, y `manage_artifacts` entrega, revisa y repara las páginas.

Por ejemplo, cuando publico el blog, `sync_router` recibe la petición y llama a `SyncCmsService`. Ese service pide los datos con `LectorCmsPort`, arma los archivos con `ArmadorPort` y los publica con `PublicadorPort`. Si hay token de Vercel, el último lo cumple `VercelApiAdapter`. Si no hay, lo cumple `CarpetaLocalAdapter`, que deja el blog en una carpeta. El service es el mismo en los dos casos.

Las tablas de SQLite son `pages`, `builds` y `artifacts`.

## Anexo B: Qué cambió del proyecto original

- **Blog completo:** el original recibía un documento y generaba una página. Agregué la rebanada `sync_cms`, que lee todo lo publicado y arma el blog entero, porque la portada y el RSS cambian con cada entrada.
- **Páginas sueltas:** siguen funcionando, pero el blog no las usa. El blog tiene su propio armado en HTML porque su diseño depende de la plantilla que se elige en el CMS.
- **Publicación:** antes los archivos se quedaban en el servidor. Ahora el blog se sube a Vercel.
- **Puertos:** algunos services creaban sus propios adaptadores. Ahora los reciben desde `main.py`.
- **Error corregido:** si una página fallaba en segundo plano se quedaba en `GENERATING` para siempre. Ahora pasa a `FAILED`.

Lo que todavía le falta:

- Los motores `astro`, `hugo` y `quarto` no ejecutan esas herramientas, solo escriben un HTML sencillo con Python.
- Si el servidor no tiene disco permanente, al reiniciarse se pierden las páginas sueltas y el estado de la última construcción. El blog que ya está en Vercel no se pierde.
- Las rutas de `/pages` y `/builds` no piden token.
