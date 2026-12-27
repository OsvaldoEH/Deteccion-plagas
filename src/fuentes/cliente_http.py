"""Cliente HTTP conservador para actualización explícita de fuentes."""

from urllib.parse import urlparse


DOMINIOS_PERMITIDOS = {
    "gob.mx",
    "osiap.senasica.gob.mx",
    "senasica.gob.mx",
    "cabi.org",
    "plantwise.org",
    "gd.eppo.int",
    "eppo.int",
}


def _dominio_permitido(url: str) -> bool:
    dominio = (urlparse(url).hostname or "").lower()
    return any(dominio == permitido or dominio.endswith("." + permitido) for permitido in DOMINIOS_PERMITIDOS)


def descargar_texto(url: str, timeout: int = 20) -> dict:
    """Descarga una página permitida y devuelve texto con su URL."""

    if not _dominio_permitido(url):
        raise ValueError(f"Dominio no permitido: {url}")
    try:
        import requests
    except ImportError as exc:
        raise ImportError("Instala requests para actualizar fuentes.") from exc
    respuesta = requests.get(url, timeout=timeout, headers={"User-Agent": "PlagasMaiz/1.0"})
    respuesta.raise_for_status()
    try:
        from bs4 import BeautifulSoup
        texto = BeautifulSoup(respuesta.text, "html.parser").get_text(" ", strip=True)
    except ImportError:
        texto = respuesta.text
    return {"texto": texto, "metadatos": {"url": url, "fuente": urlparse(url).hostname or "fuente"}}
