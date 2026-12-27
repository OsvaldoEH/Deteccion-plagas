"""Extracción de entidades agrícolas conocidas."""

from src.pln.catalogo_plagas import detectar_plaga


def extraer_entidades(texto):
    """Devuelve las entidades reconocidas."""

    plaga = detectar_plaga(texto)
    return {"plaga": plaga} if plaga else {}
