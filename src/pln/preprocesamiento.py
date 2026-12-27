"""Limpieza determinista de preguntas en español."""

import re
import unicodedata


def normalizar(texto):
    """Devuelve el texto normalizado."""

    if texto is None:
        return ""
    valor = unicodedata.normalize("NFKD", str(texto).lower())
    valor = "".join(caracter for caracter in valor if not unicodedata.combining(caracter))
    return re.sub(r"\s+", " ", valor).strip()
