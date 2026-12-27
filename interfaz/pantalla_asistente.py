"""Pantalla del asistente de texto y voz."""

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.aplicacion.caso_asistente import CasoAsistente
from src.aplicacion.estado_actual import EstadoActual
from src.voz.texto_a_voz import hablar


class PantallaAsistente(QWidget):
    def __init__(self, estado: EstadoActual | None = None):
        super().__init__()
        self.caso = CasoAsistente(estado)
        self.pregunta = QLineEdit()
        self.pregunta.setPlaceholderText("Pregunta sobre una plaga o la detección actual")
        self.respuesta = QTextEdit()
        self.respuesta.setReadOnly(True)
        self.respuesta.setPlaceholderText("La respuesta aparecerá aquí")

        consultar = QPushButton("Consultar")
        consultar.clicked.connect(self.consultar)
        escuchar = QPushButton("Escuchar pregunta")
        escuchar.clicked.connect(self.escuchar)
        leer = QPushButton("Leer respuesta")
        leer.clicked.connect(self.leer_respuesta)
        segundos = QSpinBox()
        segundos.setRange(2, 15)
        segundos.setValue(6)
        segundos.setSuffix(" s")
        self.segundos = segundos

        controles = QHBoxLayout()
        controles.addWidget(consultar)
        controles.addWidget(escuchar)
        controles.addWidget(leer)
        controles.addWidget(QLabel("Duración:"))
        controles.addWidget(segundos)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Pregunta"))
        layout.addWidget(self.pregunta)
        layout.addLayout(controles)
        layout.addWidget(QLabel("Respuesta"))
        layout.addWidget(self.respuesta, 1)

    def consultar(self):
        resultado = self.caso.responder_texto(self.pregunta.text().strip())
        self._mostrar_resultado(resultado)

    def escuchar(self):
        try:
            pregunta, resultado = self.caso.escuchar_y_responder(self.segundos.value())
            self.pregunta.setText(pregunta)
            self._mostrar_resultado(resultado)
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo usar el micrófono", str(exc))

    def leer_respuesta(self):
        try:
            hablar(self.respuesta.toPlainText())
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo reproducir la respuesta", str(exc))

    def _mostrar_resultado(self, resultado):
        texto = resultado.texto
        if resultado.fuentes:
            texto += "\n\nFuentes:\n"
            for fuente in resultado.fuentes:
                titulo = fuente.get("titulo") or fuente.get("fuente") or "Fuente"
                referencia = fuente.get("url") or fuente.get("archivo") or ""
                texto += f"- {titulo}: {referencia}\n"
        if resultado.intencion:
            texto += f"\nIntención: {resultado.intencion}"
        self.respuesta.setPlainText(texto)
