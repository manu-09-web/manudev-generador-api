"""Arma el blog público: una página de inicio, una página por entrada, RSS y 404.
El CSS viene del CMS (lo arma a partir de la plantilla elegida como tema); aquí solo va el HTML.
Las rutas son relativas para que funcione igual en Vercel que en /sitio/ (local).
El panel tiene una copia de este HTML para su vista previa (src/plantillas/view/MuestraBlog.tsx)."""
import html
from datetime import datetime
from typing import Any, Dict, List

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

from src.config import BLOG_BEACON_KEY, METRICAS_SITIO, METRICAS_URL_PUBLICA, VERCEL_PROJECT

def _e(valor: Any) -> str:
    return html.escape(str(valor or ""))


def _fecha(iso: str | None) -> str:
    if not iso:
        return ""
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d/%m/%Y")


def _codigo(codigo: str, lenguaje: str) -> str:
    try:
        lexer = get_lexer_by_name(lenguaje) if lenguaje else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    barra = f'<div class="codigo-barra"><span>{_e(lenguaje) or "código"}</span></div>'
    return f'<div class="codigo">{barra}{highlight(codigo, lexer, HtmlFormatter(cssclass="resaltado"))}</div>'


def _bloque(b: Dict[str, Any], numero: int) -> str:
    c, tipo = b.get("content_payload") or {}, b.get("block_type")
    if tipo == "HEADING":
        nivel = 3 if c.get("level") == 3 else 2
        return f'<h{nivel} id="seccion-{numero}">{_e(c.get("text"))}</h{nivel}>'
    if tipo == "PARAGRAPH":
        return f"<p>{_e(c.get('text'))}</p>"
    if tipo == "CODE":
        return _codigo(str(c.get("code") or ""), str(c.get("language") or ""))
    if tipo == "IMAGE":
        pie = f"<figcaption>{_e(c.get('caption'))}</figcaption>" if c.get("caption") else ""
        return f'<figure><img src="{_e(c.get("url"))}" alt="{_e(c.get("alt"))}" loading="lazy">{pie}</figure>'
    if tipo == "QUOTE":
        autor = f"<cite>— {_e(c.get('author'))}</cite>" if c.get("author") else ""
        return f"<blockquote><p>{_e(c.get('text'))}</p>{autor}</blockquote>"
    if tipo == "SECTION":
        return f'<h2 class="seccion" id="seccion-{numero}">{_e(c.get("title"))}</h2>'
    if tipo == "LIST":
        etiqueta = "ol" if c.get("ordered") else "ul"
        elementos = "".join(f"<li>{_e(i)}</li>" for i in c.get("items", []) if str(i).strip())
        return f"<{etiqueta}>{elementos}</{etiqueta}>"
    if tipo == "CALLOUT":
        titulo = f"<strong>{_e(c.get('title'))}</strong>" if c.get("title") else ""
        return f'<aside class="aviso aviso-{_e(c.get("variant", "info"))}">{titulo}<p>{_e(c.get("text"))}</p></aside>'
    return "<hr>"


def _descripcion(entrada: Dict[str, Any]) -> str:
    """La descripción del metadato; si no hay, el primer párrafo recortado."""
    metadata = entrada.get("metadata_values") or {}
    if metadata.get("description"):
        return str(metadata["description"])
    for b in entrada.get("canvas_blocks", []):
        if b.get("block_type") == "PARAGRAPH" and (b.get("content_payload") or {}).get("text"):
            texto = str(b["content_payload"]["text"])
            return texto if len(texto) <= 160 else texto[:157].rsplit(" ", 1)[0] + "…"
    return ""


def _minutos(entrada: Dict[str, Any]) -> int:
    metadata = entrada.get("metadata_values") or {}
    if isinstance(metadata.get("reading_time"), int):
        return metadata["reading_time"]
    palabras = sum(len(str((b.get("content_payload") or {}).get(k, "")).split())
                   for b in entrada.get("canvas_blocks", []) for k in ("text", "code", "title"))
    return max(1, round(palabras / 200))


def _etiquetas(entrada: Dict[str, Any]) -> List[str]:
    return [str(t) for t in (entrada.get("metadata_values") or {}).get("tags") or [] if str(t).strip()]


def _info(entrada: Dict[str, Any], tema: Dict[str, Any]) -> str:
    partes = [_fecha(entrada.get("published_at"))]
    if tema.get("show_reading_time", True):
        partes.append(f"{_minutos(entrada)} min")
    etiquetas = ""
    if tema.get("show_tags", True):
        etiquetas = " " + "".join(f'<span class="etiqueta">#{_e(t)}</span>' for t in _etiquetas(entrada))
    return f'<div class="meta">{" · ".join(partes)}{etiquetas}</div>'


def _articulo(e: Dict[str, Any], tema: Dict[str, Any]) -> str:
    """Una entrada: cabecera (insignia, fecha, título, resumen), índice opcional y el cuerpo con los bloques."""
    bloques = sorted(e.get("canvas_blocks", []), key=lambda b: b.get("order_index", 0))
    cuerpo = "\n".join(_bloque(b, i) for i, b in enumerate(bloques, start=1))

    # La insignia es la de la plantilla; si no tiene, la primera etiqueta de la entrada
    insignia = tema.get("badge") or next(iter(_etiquetas(e)), "")
    partes = [_fecha(e.get("published_at"))]
    if tema.get("show_reading_time", True):
        partes.append(f"{_minutos(e)} min")
    meta = ('<div class="entrada-meta">'
            + (f'<span class="insignia">{_e(insignia)}</span>' if insignia else "")
            + f'<span class="meta">{" · ".join(partes)}</span></div>')
    resumen = (e.get("metadata_values") or {}).get("description")
    etiquetas = ""
    if tema.get("show_tags", True) and _etiquetas(e):
        etiquetas = '<div class="meta">' + "".join(f'<span class="etiqueta">#{_e(t)}</span>' for t in _etiquetas(e)) + "</div>"
    cabecera = (f'<header class="entrada-cabecera">{meta}<h1>{_e(e["title"])}</h1>'
                + (f'<p class="resumen">{_e(resumen)}</p>' if resumen else "")
                + f"{etiquetas}</header>")

    indice = ""
    secciones = []
    for i, b in enumerate(bloques, start=1):
        c = b.get("content_payload") or {}
        if b.get("block_type") == "SECTION" or (b.get("block_type") == "HEADING" and c.get("level") != 3):
            secciones.append((i, c.get("text") or c.get("title")))
    if tema.get("show_toc") and len(secciones) >= 2:
        elementos = "".join(f'<li><a href="#seccion-{i}">{_e(texto)}</a></li>' for i, texto in secciones)
        indice = f'<nav class="indice" aria-label="Índice"><strong>En esta entrada</strong><ol>{elementos}</ol></nav>'

    return (f'<article><a class="meta volver" href="../../">← todas las entradas</a>{cabecera}{indice}'
            f'<div class="cuerpo">{cuerpo}</div></article>')


def _tarjeta(entrada: Dict[str, Any], tema: Dict[str, Any]) -> str:
    enlace = f'blog/{_e(entrada["slug"])}/'
    texto = (f'{_info(entrada, tema)}<h2><a href="{enlace}">{_e(entrada["title"])}</a></h2>'
             f'<p>{_e(_descripcion(entrada))}</p>')
    if tema.get("layout", "list") == "list":
        return f"<li>{texto}</li>"
    portada = (entrada.get("metadata_values") or {}).get("cover_url")
    imagen = (f'<img class="portadilla" src="{_e(portada)}" alt="" loading="lazy">' if portada
              else '<span class="portadilla"></span>')
    return f'<li><a href="{enlace}" tabindex="-1" aria-hidden="true">{imagen}</a><div class="tarjeta-texto">{texto}</div></li>'


def _pagina(titulo: str, descripcion: str, cuerpo: str, raiz: str, ajustes: Dict[str, Any],
            tema: Dict[str, Any]) -> str:
    enlaces = [(ajustes.get("github_url"), "github"), (ajustes.get("linkedin_url"), "linkedin"),
               (ajustes.get("portfolio_url"), "portafolio")]
    redes = "".join(f'<a href="{_e(url)}" rel="noopener">{nombre}</a>' for url, nombre in enlaces if url)
    # Si la plantilla fija claro u oscuro, ese es el inicial; el lector puede cambiarlo con el botón
    modo = {"claro": "claro", "oscuro": "oscuro"}.get(tema.get("mode", "auto"), "")
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)}</title>
<meta name="description" content="{_e(descripcion)}">
<meta property="og:title" content="{_e(titulo)}">
<meta property="og:description" content="{_e(descripcion)}">
<link rel="alternate" type="application/rss+xml" title="{_e(ajustes.get('title'))}" href="{raiz}rss.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="{raiz}estilos.css">
<script>try{{var t=localStorage.getItem('tema')||'{modo}';if(t)document.documentElement.dataset.tema=t}}catch(e){{}}</script>
<script defer src="{_e(METRICAS_URL_PUBLICA)}/v1/beacon.js" data-key="{_e(BLOG_BEACON_KEY)}" data-site="{_e(METRICAS_SITIO)}"></script>
</head>
<body class="cabecera-{_e(tema.get('header', 'minimal'))}">
<header class="barra"><div class="contenedor">
  <a class="marca" href="{raiz}">{_e(ajustes.get('title'))}<span>_</span></a>
  <button class="tema" type="button" onclick="cambiarTema()">claro / oscuro</button>
</div></header>
<main class="contenedor">{cuerpo}</main>
<footer><div class="contenedor">
  {redes}<a href="{raiz}rss.xml">rss</a><br>© {datetime.now().year} {_e(ajustes.get('author'))}
</div></footer>
<script>
function cambiarTema() {{
  var oscuro = matchMedia('(prefers-color-scheme: dark)').matches;
  var actual = document.documentElement.dataset.tema || (oscuro ? 'oscuro' : 'claro');
  var nuevo = actual === 'oscuro' ? 'claro' : 'oscuro';
  document.documentElement.dataset.tema = nuevo;
  try {{ localStorage.setItem('tema', nuevo); }} catch (e) {{}}
}}
</script>
</body>
</html>
"""


def armar_sitio(ajustes: Dict[str, Any], tema: Dict[str, Any], css: str,
                entradas: List[Dict[str, Any]]) -> Dict[str, str]:
    entradas = sorted(entradas, key=lambda e: e.get("published_at") or "", reverse=True)
    archivos: Dict[str, str] = {"estilos.css": css}
    pagina = lambda titulo, desc, cuerpo, raiz: _pagina(titulo, desc, cuerpo, raiz, ajustes, tema)

    lista = "".join(_tarjeta(e, tema) for e in entradas) or "<li><p>Todavía no hay entradas publicadas.</p></li>"
    portada = (f'<section class="portada"><h1>{_e(ajustes.get("title"))}</h1>'
               f'<p>{_e(ajustes.get("description"))}</p></section>')
    archivos["index.html"] = pagina(ajustes.get("title", ""), ajustes.get("description", ""),
                                    f'{portada}<ul class="lista lista-{_e(tema.get("layout", "list"))}">{lista}</ul>', "")

    for e in entradas:
        archivos[f"blog/{e['slug']}/index.html"] = pagina(f"{e['title']} · {ajustes.get('title')}",
                                                          _descripcion(e), _articulo(e, tema), "../../")

    archivos["404.html"] = pagina("No encontrado", "", '<section class="portada"><h1>404</h1>'
                                  '<p>Esta página no existe. <a href="/">Volver al inicio</a></p></section>', "/")

    base = f"https://{VERCEL_PROJECT}.vercel.app"
    items = "".join(f"<item><title>{_e(e['title'])}</title><link>{base}/blog/{_e(e['slug'])}/</link>"
                    f"<guid>{base}/blog/{_e(e['slug'])}/</guid><description>{_e(_descripcion(e))}</description></item>"
                    for e in entradas)
    archivos["rss.xml"] = (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
                           f"<title>{_e(ajustes.get('title'))}</title><link>{base}</link>"
                           f"<description>{_e(ajustes.get('description'))}</description>{items}</channel></rss>")
    return archivos
