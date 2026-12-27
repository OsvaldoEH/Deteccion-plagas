"""Trabajadores Qt para no bloquear la interfaz durante la inferencia."""

from PySide6.QtCore import QObject, Signal, Slot

from src.vision.detectar import detectar


class DeteccionWorker(QObject):
    terminado = Signal(object)
    error = Signal(str)

    @Slot(object)
    def ejecutar(self, entrada, confianza=0.25, iou=0.45):
        try:
            self.terminado.emit(detectar(entrada, confianza=confianza, iou=iou))
        except Exception as exc:
            self.error.emit(str(exc))
