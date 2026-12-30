"""Catálogo canónico de plagas y sus sinónimos."""

from src.pln.preprocesamiento import normalizar


SINONIMOS = {
    "gusano_cogollero": (
        "gusano cogollero",
        "cogollero",
        "collojero",
        "spodoptera frugiperda",
        "spodoptera",
    ),
    "pulgon": ("pulgon", "pulgones", "afido", "afidos"),
    "barrenador": (
        "barrenador",
        "barrenador del tallo",
        "gusano barrenador del tallo",
    ),
}


def detectar_plaga(texto: str) -> str | None:
    limpio = normalizar(texto)
    encontrados: list[tuple[int, str]] = []
    for canonica, sinonimos in SINONIMOS.items():
        for sinonimo in sinonimos:
            posicion = limpio.find(normalizar(sinonimo))
            if posicion >= 0:
                encontrados.append((posicion, canonica))
    return min(encontrados)[1] if encontrados else None
