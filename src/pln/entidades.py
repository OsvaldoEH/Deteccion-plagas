"""Extracción de entidades agrícolas conocidas."""

from src.pln.catalogo_plagas import detectar_especie, detectar_plaga


def extraer_entidades(texto):
    """Devuelve las entidades reconocidas."""

    plaga = detectar_plaga(texto)
    especie = detectar_especie(texto)
    entidades = {"plaga": plaga} if plaga else {}
    if especie:
        entidades["especie"] = especie
    return entidades
