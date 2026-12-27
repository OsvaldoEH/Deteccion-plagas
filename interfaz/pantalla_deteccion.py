"""Pantalla de detección de imágenes y cámara."""

from pathlib import Path

from PySide6.QtCore import QThread, QTimer, Qt
from PySide6.QtGui import QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.aplicacion.caso_deteccion import CasoDeteccion
from src.aplicacion.estado_actual import EstadoActual
from src.integracion.resultados_yolo import formatear_conteos
from src.vision.camara import abrir_camara, cerrar_camara, leer_fotograma
from src.vision.detectar import escribir_imagen_anotada
from interfaz.trabajadores import DeteccionWorker


class PantallaDeteccion(QWidget):
    def __init__(self, estado: EstadoActual | None = None):
        super().__init__()
        self.caso = CasoDeteccion(estado)
        self.captura = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._leer_camara)
        self._hilo = None
        self._trabajador = None
        self._procesando = False
        self._fotograma_pendiente = None
        self._pixmap_pendiente = None
        self._entrada_actual = None
        self._ultimo_resultado = None

        self.imagen_original = QLabel("Imagen original")
        self.imagen = QLabel("Resultado anotado")
        for etiqueta in (self.imagen_original, self.imagen):
            etiqueta.setAlignment(Qt.AlignmentFlag.AlignCenter)
            etiqueta.setMinimumSize(320, 380)
            etiqueta.setStyleSheet("background-color: #202020; color: white;")
        self.resumen = QLabel("Sin análisis actual")
        self.resumen.setWordWrap(True)

        self.confianza = QDoubleSpinBox()
        self.confianza.setRange(0.01, 1.0)
        self.confianza.setSingleStep(0.05)
        self.confianza.setDecimals(2)
        self.confianza.setValue(0.25)
        self.confianza.setToolTip("Confianza mínima de cada detección")
        self.iou = QDoubleSpinBox()
        self.iou.setRange(0.01, 1.0)
        self.iou.setSingleStep(0.05)
        self.iou.setDecimals(2)
        self.iou.setValue(0.45)
        self.iou.setToolTip("IoU usado por la supresión de no máximos")
        parametros = QFormLayout()
        parametros.addRow("Confianza mínima", self.confianza)
        parametros.addRow("IoU de NMS", self.iou)

        seleccionar = QPushButton("Seleccionar imagen")
        seleccionar.clicked.connect(self.seleccionar_imagen)
        abrir = QPushButton("Abrir cámara")
        abrir.clicked.connect(self.iniciar_camara)
        detener = QPushButton("Detener cámara")
        detener.clicked.connect(self.detener_camara)
        self.guardar = QPushButton("Guardar imagen procesada")
        self.guardar.setEnabled(False)
        self.guardar.clicked.connect(self.guardar_copia)

        botones = QHBoxLayout()
        botones.addWidget(seleccionar)
        botones.addWidget(abrir)
        botones.addWidget(detener)
        botones.addWidget(self.guardar)

        layout = QVBoxLayout(self)
        layout.addLayout(parametros)
        layout.addLayout(botones)
        visuales = QHBoxLayout()
        visuales.addWidget(self.imagen_original, 1)
        visuales.addWidget(self.imagen, 1)
        layout.addLayout(visuales, 1)
        layout.addWidget(self.resumen)

    def seleccionar_imagen(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen",
            "",
            "Imágenes (*.jpg *.jpeg *.png *.bmp)",
        )
        if ruta:
            self._iniciar_trabajo(ruta, QPixmap(ruta))

    def iniciar_camara(self):
        if self.captura is not None:
            return
        try:
            self.captura = abrir_camara(0)
            self.timer.start(250)
        except Exception as exc:
            self._error(str(exc))

    def detener_camara(self):
        self.timer.stop()
        cerrar_camara(self.captura)
        self.captura = None

    def _leer_camara(self):
        fotograma = leer_fotograma(self.captura)
        if fotograma is None:
            self.detener_camara()
            return
        if self._procesando:
            return
        self._fotograma_pendiente = fotograma.copy()
        self._iniciar_trabajo(fotograma.copy(), None)

    def _iniciar_trabajo(self, entrada, pixmap):
        if self._procesando:
            return
        self._procesando = True
        self._entrada_actual = entrada
        self._pixmap_pendiente = pixmap
        self._hilo = QThread(self)
        self._trabajador = DeteccionWorker()
        self._trabajador.moveToThread(self._hilo)
        confianza, iou = self.confianza.value(), self.iou.value()
        self._hilo.started.connect(lambda: self._trabajador.ejecutar(entrada, confianza, iou))
        self._trabajador.terminado.connect(self._deteccion_terminada)
        self._trabajador.error.connect(self._deteccion_fallida)
        self._hilo.finished.connect(self._trabajo_finalizado)
        self._hilo.start()

    def _deteccion_terminada(self, resultado):
        self.caso.estado.actualizar(resultado)
        if isinstance(self._entrada_actual, (str, Path)) and Path(self._entrada_actual).is_file():
            try:
                self.caso.guardar_en_historial(resultado)
            except Exception as exc:
                self.resumen.setText(f"{formatear_conteos(resultado.conteos)}\nAviso: no se guardó el historial ({exc})")
        self._ultimo_resultado = resultado
        self.guardar.setEnabled(resultado.imagen_anotada is not None)
        self._mostrar_resultado(resultado)
        if self._hilo is not None:
            self._hilo.quit()

    def _deteccion_fallida(self, mensaje):
        if self._hilo is not None:
            self._hilo.quit()
        self._error(mensaje)

    def _trabajo_finalizado(self):
        self._procesando = False
        if self._trabajador is not None:
            self._trabajador.deleteLater()
        if self._hilo is not None:
            self._hilo.deleteLater()
        self._trabajador = None
        self._hilo = None
        self._fotograma_pendiente = None
        self._pixmap_pendiente = None

    @staticmethod
    def _qimage_desde_cv(fotograma):
        import cv2

        if len(fotograma.shape) == 2:
            return QImage(fotograma.data, fotograma.shape[1], fotograma.shape[0], fotograma.strides[0], QImage.Format.Format_Grayscale8).copy()
        rgb = cv2.cvtColor(fotograma, cv2.COLOR_BGR2RGB)
        alto, ancho, canales = rgb.shape
        return QImage(rgb.data, ancho, alto, canales * ancho, QImage.Format.Format_RGB888).copy()

    def _mostrar_resultado(self, resultado):
        if self._pixmap_pendiente is not None:
            original = self._pixmap_pendiente
        elif self._fotograma_pendiente is not None:
            original = QPixmap.fromImage(self._qimage_desde_cv(self._fotograma_pendiente))
        elif isinstance(self._entrada_actual, (str, Path)):
            original = QPixmap(str(self._entrada_actual))
        else:
            original = QPixmap()
        if not original.isNull():
            self.imagen_original.setPixmap(original.scaled(
                self.imagen_original.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        if resultado.imagen_anotada is not None:
            pixmap = QPixmap.fromImage(self._qimage_desde_cv(resultado.imagen_anotada))
        elif self._pixmap_pendiente is not None:
            pixmap = self._pixmap_pendiente
        elif self._fotograma_pendiente is not None:
            pixmap = QPixmap.fromImage(self._qimage_desde_cv(self._fotograma_pendiente))
        else:
            pixmap = QPixmap()
        if pixmap.isNull():
            self._error("No se pudo leer la imagen")
            return
        if resultado.imagen_anotada is None:
            pixmap = self._dibujar_sin_cv(pixmap, resultado)
        self.imagen.setPixmap(pixmap.scaled(self.imagen.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                            Qt.TransformationMode.SmoothTransformation))
        tiempo = f"Tiempo CPU: {resultado.tiempo_inferencia_ms:.1f} ms" if resultado.tiempo_inferencia_ms is not None else ""
        self.resumen.setText(f"{formatear_conteos(resultado.conteos)}\n{tiempo}")

    @staticmethod
    def _dibujar_sin_cv(pixmap, resultado):
        dibujado = pixmap.copy()
        painter = QPainter(dibujado)
        painter.setPen(QPen(Qt.GlobalColor.red, 3))
        for deteccion in resultado.detecciones:
            x, y = int(deteccion.x1), int(deteccion.y1)
            ancho, alto = int(deteccion.x2 - deteccion.x1), int(deteccion.y2 - deteccion.y1)
            painter.drawRect(x, y, ancho, alto)
            painter.drawText(x, max(16, y - 4), f"{deteccion.clase} {deteccion.confianza:.2f}")
        painter.end()
        return dibujado

    def guardar_copia(self):
        if self._ultimo_resultado is None or self._ultimo_resultado.imagen_anotada is None:
            return
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar imagen procesada", "resultado.jpg", "JPEG (*.jpg);;PNG (*.png)")
        if not ruta:
            return
        try:
            escribir_imagen_anotada(self._ultimo_resultado, ruta)
            self.resumen.setText(self.resumen.text() + f"\nGuardado en: {ruta}")
        except Exception as exc:
            self._error(str(exc))

    def _error(self, mensaje: str):
        QMessageBox.warning(self, "No se pudo completar la operación", mensaje)

    def closeEvent(self, evento):
        self.detener_camara()
        if self._hilo is not None:
            self._hilo.quit()
            self._hilo.wait(1000)
        super().closeEvent(evento)
