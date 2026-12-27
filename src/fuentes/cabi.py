"""Conector de CABI PlantwisePlus."""

from src.fuentes.cliente_http import descargar_texto

NOMBRE = "CABI PlantwisePlus"


def buscar(consulta: str, urls: list[str] | None = None) -> list[dict]:
    return [descargar_texto(url) for url in (urls or [])]
