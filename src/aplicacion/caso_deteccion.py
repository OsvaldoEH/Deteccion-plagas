"""Casos de uso de detección para imagen y fotograma."""

from typing import Any

from src.aplicacion.estado_actual import EstadoActual
from src.vision.detectar import detectar


class CasoDeteccion:
    def __init__(self, estado: EstadoActual | None = None):
        self.estado = estado or EstadoActual()

    def analizar(self, imagen: Any, confianza: float | None = None, iou: float = 0.45):
        resultado = detectar(imagen, confianza=confianza, iou=iou)
        self.estado.actualizar(resultado)
        return resultado

    def analizar_fotograma(self, fotograma: Any):
        return self.analizar(fotograma)