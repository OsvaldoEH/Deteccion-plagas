"""Casos de uso de detección para imagen y fotograma."""

from datetime import datetime
from pathlib import Path
from typing import Any

from config.settings import RESULTADOS
from src.aplicacion.estado_actual import EstadoActual
from src.base_datos import RepositorioHistorial
from src.vision.detectar import detectar
from src.vision.detectar import escribir_imagen_anotada


class CasoDeteccion:
    def __init__(self, estado: EstadoActual | None = None, historial: RepositorioHistorial | None = None):
        self.estado = estado or EstadoActual()
        self.historial = historial or RepositorioHistorial()

    def analizar(self, imagen: Any, confianza: float = 0.25, iou: float = 0.45,
                 persistir: bool = False):
        resultado = detectar(imagen, confianza=confianza, iou=iou)
        self.estado.actualizar(resultado)
        if persistir and isinstance(imagen, (str, Path)) and Path(imagen).is_file():
            self.guardar_en_historial(resultado)
        return resultado

    def analizar_fotograma(self, fotograma: Any):
        return self.analizar(fotograma)

    def guardar_en_historial(self, resultado, ruta_procesada: str | Path | None = None) -> int:
        """Guarda la imagen anotada y su resultado en SQLite."""

        origen = Path(resultado.origen or "")
        if not origen.is_file():
            raise ValueError("Solo se puede guardar en historial un análisis de una imagen de archivo")
        if ruta_procesada is None:
            marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            ruta_procesada = RESULTADOS / f"{origen.stem}_{marca}.jpg"
        procesada = escribir_imagen_anotada(resultado, ruta_procesada)
        return self.historial.guardar_analisis(resultado, origen, procesada)
