"""Acceso al corpus local de documentos propios."""

from config.settings import CORPUS
from src.rag.cargar_documentos import cargar


def buscar(consulta: str = "") -> list[dict]:
    return cargar(CORPUS)
