"""Cliente HTTP conservador para actualización explícita de fuentes."""

from urllib.parse import urlparse


DOMINIOS_PERMITIDOS = {
    "gob.mx",
    "osiap.senasica.gob.mx",
    "senasica.gob.mx",
    "cabi.org",
    "plantwise.org",
    "fao.org",
    "gd.eppo.int",
    "eppo.int",
}


def _dominio_permitido(url: str) -> bool:
    dominio = (urlparse(url).hostname or "").lower()
    return any(dominio == permitido or dominio.endswith("." + permitido) for permitido in DOMINIOS_PERMITIDOS)


def descargar_documento(url: str, timeout: int = 30) -> dict:
    """Descarga una página o PDF permitido, sin realizar búsquedas abiertas."""

    if not _dominio_permitido(url):
        raise ValueError(f"Dominio no permitido: {url}")
    try:
        import requests
    except ImportError as exc:
        raise ImportError("Instala requests para actualizar fuentes.") from exc
    respuesta = requests.get(url, timeout=timeout, headers={"User-Agent": "PlagasMaiz/1.0"})
    respuesta.raise_for_status()
    tipo = respuesta.headers.get("content-type", "").lower()
    es_pdf = "application/pdf" in tipo or urlparse(url).path.lower().endswith(".pdf")
    if es_pdf:
        return {
            "contenido": respuesta.content,
            "extension": ".pdf",
            "metadatos": {"url": url, "fuente": urlparse(url).hostname or "fuente"},
        }
    try:
        from bs4 import BeautifulSoup
        texto = BeautifulSoup(respuesta.text, "html.parser").get_text(" ", strip=True)
    except ImportError:
        texto = respuesta.text
    return {
        "contenido": texto,
        "extension": ".html",
        "metadatos": {"url": url, "fuente": urlparse(url).hostname or "fuente"},
    }


def descargar_texto(url: str, timeout: int = 30) -> dict:
    """Compatibilidad: descarga una fuente y devuelve texto cuando es HTML."""

    documento = descargar_documento(url, timeout=timeout)
    if documento["extension"] == ".pdf":
        raise ValueError("La fuente es PDF; usa descargar_documento para conservar el archivo.")
    return {"texto": documento["contenido"], "metadatos": documento["metadatos"]}
