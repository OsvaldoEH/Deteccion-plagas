"""Catálogo y utilidades comunes para importar datasets YOLO."""

from __future__ import annotations

import math
import ast
import re
import unicodedata
from pathlib import Path

from config.settings import CLASES

# El origen Fall Armyworm coincide con las cinco primeras clases del proyecto.
MAPEO_ORIGEN = {
    "fall-armyworm": 0,
    "fall-armyworm-egg": 1,
    "fall-armyworm-frass": 2,
    "fall-armyworm-larva": 3,
    "fall-armyworm-larva-damage": 4,
    "fall-armyworm-larval-damage": 4,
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
        coincidencia_inline = re.match(r"^\s*names\s*:\s*(\[.*\])\s*$", linea)
        if coincidencia_inline:
            try:
                valores = ast.literal_eval(coincidencia_inline.group(1))
            except (SyntaxError, ValueError):
                valores = []
            if isinstance(valores, (list, tuple)):
                return {indice: str(nombre) for indice, nombre in enumerate(valores)}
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
    nombres = "\n".join(
        f"  {indice}: {nombre}" for indice, nombre in CLASES.items()
    )
    texto = (
        "path: ./dataset\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n\n"
        "names:\n"
        f"{nombres}\n"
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
