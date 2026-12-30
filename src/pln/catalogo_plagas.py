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
        "diatraea grandiosella",
        "diatraea saccharalis",
    ),
}

ESPECIES_BARRENADOR = {
    "diatraea grandiosella": "Diatraea grandiosella",
    "d. grandiosella": "Diatraea grandiosella",
    "diatraea saccharalis": "Diatraea saccharalis",
    "d. saccharalis": "Diatraea saccharalis",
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


def detectar_especie(texto: str) -> str | None:
    """Devuelve la especie del barrenador cuando fue escrita explícitamente."""

    limpio = normalizar(texto)
    encontrados = [
        (limpio.find(nombre), especie)
        for nombre, especie in ESPECIES_BARRENADOR.items()
        if limpio.find(nombre) >= 0
    ]
    return min(encontrados)[1] if encontrados else None
