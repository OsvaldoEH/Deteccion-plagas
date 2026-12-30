"""Operaciones sobre los resultados de YOLO."""

from collections import Counter
from typing import Any

from config.settings import NOMBRES_CLASES
from src.integracion.esquemas import Deteccion


def resumir(detecciones):
    """Devuelve el conteo por clase."""

    conteo = Counter()
    for deteccion in detecciones:
        if isinstance(deteccion, Deteccion):
            clase = deteccion.clase
        elif isinstance(deteccion, dict):
            clase = deteccion.get("clase") or deteccion.get("class_name")
        else:
            clase = getattr(deteccion, "clase", None)
        if clase:
            conteo[str(clase)] += 1
    return dict(conteo)


def formatear_conteos(conteos: dict[str, int]) -> str:
    """Genera una línea legible para la interfaz y el asistente."""

    if not conteos:
        return "No se detectaron plagas."
    partes = [
        f"{NOMBRES_CLASES.get(clase, clase)}: {cantidad}"
        for clase, cantidad in sorted(conteos.items())
    ]
    return "Detecciones actuales: " + ", ".join(partes) + "."
