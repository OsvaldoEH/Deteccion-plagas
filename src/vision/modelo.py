"""Carga perezosa del modelo YOLO para no ralentizar el arranque de la GUI."""

from pathlib import Path
from typing import Any

from config.settings import MODELO_YOLO

_MODELO: Any = None
_RUTA_CARGADA: Path | None = None


def cargar_modelo(ruta: str | Path | None = None):
    """Carga y reutiliza el modelo entrenado."""

    global _MODELO, _RUTA_CARGADA
    ruta_modelo = Path(ruta or MODELO_YOLO)
    if not ruta_modelo.exists():
        raise FileNotFoundError(
            f"No existe el modelo YOLO en {ruta_modelo}. Entrena el modelo o configura PLAGAS_MODELO_YOLO."
        )
    if _MODELO is None or _RUTA_CARGADA != ruta_modelo:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise ImportError("Instala ultralytics antes de usar la detección.") from exc
        _MODELO = YOLO(str(ruta_modelo))
        _RUTA_CARGADA = ruta_modelo
    return _MODELO


def establecer_modelo(modelo: Any, ruta: str | Path | None = None) -> None:
    """Permite inyectar un modelo falso en pruebas sin cargar pesos."""

    global _MODELO, _RUTA_CARGADA
    _MODELO = modelo
    _RUTA_CARGADA = Path(ruta) if ruta else None


def limpiar_cache() -> None:
    global _MODELO, _RUTA_CARGADA
    _MODELO = None
    _RUTA_CARGADA = None
