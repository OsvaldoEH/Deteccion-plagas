"""Catálogo y utilidades comunes para importar datasets YOLO."""

from __future__ import annotations

import math
import re
import unicodedata
from pathlib import Path


CLASES_PROYECTO = {
    0: "gusano_huevo",
    1: "gusano_excremento",
    2: "gusano_larva",
    3: "gusano_dano",
    4: "maiz_sano",
    5: "maiz_rayado",
    6: "barrenador",
}

# El origen fall-armyworm ya identifica explícitamente las seis categorías.
MAPEO_ORIGEN = {
    "fall-armyworm-egg": 0,
    "fall-armyworm-frass": 1,
    "fall-armyworm-larva": 2,
    "fall-armyworm-larval-damage": 3,
    "healthy-maize": 4,
    "maize-streak-disease": 5,
}

NOMBRES_BARRENADOR = {
    "stem-borer",
    "stem-borer-larvae",
    "stem borer",
    "stem borer larvae",
    "barrenador",
    "barrenador del tallo",
}


def normalizar_nombre(nombre: str) -> str:
    valor = unicodedata.normalize("NFKD", str(nombre).strip().lower())
    valor = "".join(caracter for caracter in valor if not unicodedata.combining(caracter))
    return re.sub(r"\s+", " ", valor.replace("_", "-")).strip()


def leer_nombres_yaml(ruta: str | Path) -> dict[int, str]:
    """Lee ``names`` como lista o diccionario, con fallback sin PyYAML."""

    archivo = Path(ruta)
    texto = archivo.read_text(encoding="utf-8")
    try:
        import yaml

        datos = yaml.safe_load(texto) or {}
        nombres = datos.get("names")
        if isinstance(nombres, dict):
            return {int(indice): str(nombre) for indice, nombre in nombres.items()}
        if isinstance(nombres, list):
            return {indice: str(nombre) for indice, nombre in enumerate(nombres)}
    except (ImportError, OSError, TypeError, ValueError):
        pass

    nombres: dict[int, str] = {}
    leyendo = False
    for linea in texto.splitlines():
        if linea.strip() == "names:":
            leyendo = True
            continue
        if not leyendo:
            continue
        if linea and not linea[0].isspace() and not linea.startswith("-"):
            break
        coincidencia = re.match(r"^\s*(?:(\d+)\s*:\s*|-)\s*['\"]?([^'\"#]+?)['\"]?\s*$", linea)
        if coincidencia:
            indice = int(coincidencia.group(1)) if coincidencia.group(1) is not None else len(nombres)
            nombres[indice] = coincidencia.group(2).strip()
    return nombres


def escribir_data_yaml(ruta: str | Path) -> Path:
    """Escribe siempre el catálogo exacto del proyecto."""

    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = (
        "path: ./dataset\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n\n"
        "names:\n"
        "  0: gusano_huevo\n"
        "  1: gusano_excremento\n"
        "  2: gusano_larva\n"
        "  3: gusano_dano\n"
        "  4: maiz_sano\n"
        "  5: maiz_rayado\n"
        "  6: barrenador\n"
    )
    destino.write_text(texto, encoding="utf-8")
    return destino


def normalizar_caja(valores: list[float]) -> list[float] | None:
    """Convierte YOLO o un polígono a una caja YOLO válida."""

    try:
        valores = [float(valor) for valor in valores]
    except (TypeError, ValueError):
        return None
    if len(valores) > 4:
        if len(valores) % 2:
            return None
        xs, ys = valores[0::2], valores[1::2]
        valores = [
            (min(xs) + max(xs)) / 2,
            (min(ys) + max(ys)) / 2,
            max(xs) - min(xs),
            max(ys) - min(ys),
        ]
    if len(valores) != 4 or not all(math.isfinite(valor) for valor in valores):
        return None
    x, y, ancho, alto = valores
    x1, y1 = max(0.0, x - ancho / 2), max(0.0, y - alto / 2)
    x2, y2 = min(1.0, x + ancho / 2), min(1.0, y + alto / 2)
    if x2 <= x1 or y2 <= y1:
        return None
    return [(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1]
