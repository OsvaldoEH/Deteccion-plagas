"""Pantalla de detección con visor principal y panel de cámara."""

from pathlib import Path

from PySide6.QtCore import QThread, QTimer, Qt
from PySide6.QtGui import QImage, QPainter, QPen, QPixmap, QColor
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from config.settings import NOMBRES_CLASES
from interfaz.trabajadores import DeteccionWorker
from src.aplicacion.caso_deteccion import CasoDeteccion
from src.aplicacion.estado_actual import EstadoActual
from src.integracion.resultados_yolo import formatear_conteos
from src.vision.camara import abrir_camara, cerrar_camara, leer_fotograma
from src.vision.detectar import color_de_clase, escribir_imagen_anotada


class PantallaDeteccion(QWidget):
    def __init__(self, estado: EstadoActual | None = None):
        super().__init__()
        self.setObjectName("pantallaDeteccion")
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

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)
        layout.addWidget(self._crear_panel_caso(), 0)
        layout.addWidget(self._crear_panel_visor(), 1)

    def _crear_panel_caso(self):
        panel = QFrame()
        panel.setObjectName("panelCaso")
        panel.setFixedWidth(264)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        titulo = QLabel("Sesión de cámara")
        titulo.setObjectName("tituloPanel")
        identificador = QLabel("Análisis actual")
        identificador.setObjectName("textoSecundario")
        layout.addWidget(titulo)
        layout.addWidget(identificador)

        self.estado_camara = QLabel("● Cámara inactiva")
        self.estado_camara.setObjectName("estadoCamara")
        layout.addWidget(self.estado_camara)

        resumen_titulo = QLabel("Resumen")
        resumen_titulo.setObjectName("etiquetaPanel")
        layout.addWidget(resumen_titulo)
        self.total_resultado = QLabel("Sin detecciones")
        self.total_resultado.setObjectName("totalResultado")
        layout.addWidget(self.total_resultado)
        self.resumen = QLabel("Inicia la cámara o carga una imagen para comenzar.")
        self.resumen.setObjectName("resumenResultado")
        self.resumen.setWordWrap(True)

        resumen_contenido = QWidget()
        resumen_layout = QVBoxLayout(resumen_contenido)
        resumen_layout.setContentsMargins(0, 0, 4, 0)
        resumen_layout.setSpacing(8)
        resumen_layout.addWidget(self.resumen)
        self.metricas_layout = QVBoxLayout()
        self.metricas_layout.setSpacing(6)
        resumen_layout.addLayout(self.metricas_layout)
        resumen_layout.addStretch(1)

        scroll_resumen = QScrollArea()
        scroll_resumen.setObjectName("scrollResumen")
        scroll_resumen.setWidgetResizable(True)
        scroll_resumen.setFrameShape(QFrame.Shape.NoFrame)
        scroll_resumen.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_resumen.setWidget(resumen_contenido)
        layout.addWidget(scroll_resumen, 1)

        configuracion = QLabel("Configuración")
        configuracion.setObjectName("etiquetaPanel")
        layout.addWidget(configuracion)
        parametros = QFormLayout()
        parametros.setHorizontalSpacing(8)
        parametros.setVerticalSpacing(6)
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
        parametros.addRow("Confianza", self.confianza)
        parametros.addRow("IoU", self.iou)
        layout.addLayout(parametros)

        self.boton_seleccionar = QPushButton("Cargar imagen")
        self.boton_seleccionar.setObjectName("botonSecundario")
        self.boton_seleccionar.clicked.connect(self.seleccionar_imagen)
        self.boton_abrir = QPushButton("Iniciar cámara")
        self.boton_abrir.setObjectName("botonPrimario")
        self.boton_abrir.clicked.connect(self.iniciar_camara)
        self.boton_detener = QPushButton("Detener cámara")
        self.boton_detener.setObjectName("botonSecundario")
        self.boton_detener.clicked.connect(self.detener_camara)
        self.guardar = QPushButton("Guardar detección")
        self.guardar.setObjectName("botonSecundario")
        self.guardar.setEnabled(False)
        self.guardar.clicked.connect(self.guardar_copia)
        layout.addWidget(self.boton_seleccionar)
        layout.addWidget(self.boton_abrir)
        layout.addWidget(self.boton_detener)
        layout.addWidget(self.guardar)
        layout.addStretch(1)
        return panel

    def _crear_panel_visor(self):
        panel = QFrame()
        panel.setObjectName("panelVisor")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(10)

        encabezado = QHBoxLayout()
        textos = QVBoxLayout()
        titulo = QLabel("Detecciones")
        titulo.setObjectName("tituloVisor")
        self.subtitulo_visor = QLabel("Vista anotada de la cámara")
        self.subtitulo_visor.setObjectName("textoSecundario")
        textos.addWidget(titulo)
        textos.addWidget(self.subtitulo_visor)
        encabezado.addLayout(textos)
        encabezado.addStretch(1)
        layout.addLayout(encabezado)

        self.imagen = QLabel("Inicia la cámara para visualizar el cultivo")
        self.imagen.setObjectName("imagenVisor")
        self.imagen.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imagen.setMinimumSize(520, 470)
        self.imagen.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.imagen.setWordWrap(True)
        layout.addWidget(self.imagen, 1)
        return panel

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
            self.estado_camara.setText("● Cámara activa")
            self.boton_abrir.setEnabled(False)
        except Exception as exc:
            self._error(str(exc))

    def detener_camara(self):
        self.timer.stop()
        cerrar_camara(self.captura)
        self.captura = None
        self.estado_camara.setText("● Cámara inactiva")
        self.boton_abrir.setEnabled(True)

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
            return QImage(
                fotograma.data,
                fotograma.shape[1],
                fotograma.shape[0],
                fotograma.strides[0],
                QImage.Format.Format_Grayscale8,
            ).copy()
        rgb = cv2.cvtColor(fotograma, cv2.COLOR_BGR2RGB)
        alto, ancho, canales = rgb.shape
        return QImage(rgb.data, ancho, alto, canales * ancho, QImage.Format.Format_RGB888).copy()

    @staticmethod
    def _pixmap_escalado(pixmap, etiqueta):
        return pixmap.scaled(
            etiqueta.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def _mostrar_resultado(self, resultado):
        if self._pixmap_pendiente is not None:
            original = self._pixmap_pendiente
        elif self._fotograma_pendiente is not None:
            original = QPixmap.fromImage(self._qimage_desde_cv(self._fotograma_pendiente))
        elif isinstance(self._entrada_actual, (str, Path)):
            original = QPixmap(str(self._entrada_actual))
        else:
            original = QPixmap()

        if resultado.imagen_anotada is not None:
            anotada = QPixmap.fromImage(self._qimage_desde_cv(resultado.imagen_anotada))
        elif not original.isNull():
            anotada = self._dibujar_sin_cv(original, resultado)
        else:
            anotada = QPixmap()

        if original.isNull() or anotada.isNull():
            self._error("No se pudo leer la imagen")
            return
        self.imagen.setPixmap(self._pixmap_escalado(anotada, self.imagen))

        tiempo = (
            f"Tiempo de inferencia: {resultado.tiempo_inferencia_ms:.1f} ms"
            if resultado.tiempo_inferencia_ms is not None
            else ""
        )
        self.resumen.setText(f"{formatear_conteos(resultado.conteos)}\n{tiempo}")
        total = sum(resultado.conteos.values())
        self.total_resultado.setText(f"{total} detección{'es' if total != 1 else ''}")
        self._actualizar_metricas(resultado.conteos)

    def _actualizar_metricas(self, conteos):
        while self.metricas_layout.count():
            elemento = self.metricas_layout.takeAt(0)
            widget = elemento.widget()
            if widget is not None:
                widget.deleteLater()
        if not conteos:
            vacio = QLabel("Sin clases detectadas")
            vacio.setObjectName("textoSecundario")
            self.metricas_layout.addWidget(vacio)
            return
        for clase, cantidad in sorted(conteos.items()):
            fila = QHBoxLayout()
            nombre = QLabel(NOMBRES_CLASES.get(clase, clase.replace("_", " ").replace("-", " ").title()))
            nombre.setObjectName("nombreMetrica")
            valor = QLabel(str(cantidad))
            valor.setObjectName("numeroMetrica")
            fila.addWidget(nombre)
            fila.addStretch(1)
            fila.addWidget(valor)
            contenedor = QWidget()
            contenedor.setLayout(fila)
            self.metricas_layout.addWidget(contenedor)

    @staticmethod
    def _dibujar_sin_cv(pixmap, resultado):
        dibujado = pixmap.copy()
        painter = QPainter(dibujado)
        for deteccion in resultado.detecciones:
            x, y = int(deteccion.x1), int(deteccion.y1)
            ancho, alto = int(deteccion.x2 - deteccion.x1), int(deteccion.y2 - deteccion.y1)
            color = QColor(*color_de_clase(deteccion.clase))
            painter.setPen(QPen(color, 3))
            painter.drawRect(x, y, ancho, alto)
            painter.drawText(x, max(16, y - 4), f"{deteccion.clase} {deteccion.confianza:.2f}")
        painter.end()
        return dibujado

    def guardar_copia(self):
        if self._ultimo_resultado is None or self._ultimo_resultado.imagen_anotada is None:
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar imagen procesada",
            "resultado.jpg",
            "JPEG (*.jpg);;PNG (*.png)",
        )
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
