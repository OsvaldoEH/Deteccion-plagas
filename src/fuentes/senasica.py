"""Conector de documentos publicados por SENASICA."""

from src.fuentes.cliente_http import descargar_texto

NOMBRE = "SENASICA"


def buscar(consulta: str, urls: list[str] | None = None) -> list[dict]:
    """Actualiza únicamente URLs oficiales suministradas por el usuario."""

    return [descargar_texto(url) for url in (urls or [])]
