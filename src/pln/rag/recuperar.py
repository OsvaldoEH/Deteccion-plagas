"""Fachada de recuperación para el asistente."""

from src.pln.rag.indice_vectorial import recuperar as recuperar_indice


def recuperar(pregunta, k=4):
    """Devuelve fragmentos relevantes."""
    return recuperar_indice(pregunta, k=k)
