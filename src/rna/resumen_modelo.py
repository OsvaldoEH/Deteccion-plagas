"""Resumen de parámetros y tamaño del detector."""

from pathlib import Path


def resumir_modelo(ruta_modelo: str | Path) -> dict:
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise ImportError("Instala ultralytics para inspeccionar el modelo.") from exc
    modelo = YOLO(str(ruta_modelo))
    informacion = modelo.info(verbose=False)
    if isinstance(informacion, dict):
        return informacion
    return {"informacion": informacion}
