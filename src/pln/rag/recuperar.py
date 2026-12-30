"""Fachada de recuperación para el asistente."""

from config.settings import RAG_MAX_FRAGMENTOS
from src.pln.rag.indice_vectorial import recuperar as recuperar_indice


def recuperar(pregunta, k=RAG_MAX_FRAGMENTOS, plaga=None, tema=None, especie=None):
    """Devuelve fragmentos relevantes."""
    return recuperar_indice(pregunta, k=k, plaga=plaga, tema=tema, especie=especie)
