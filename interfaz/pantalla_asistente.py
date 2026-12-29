"""Pantalla del asistente de texto y voz con presentación tipo chat."""

from html import escape

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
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
from src.pln.voz.texto_a_voz import detener, hablar


class Tarea(QThread):
    """Ejecuta un trabajo lento fuera del hilo de la interfaz."""

    lista = Signal(object)
    fallo = Signal(str)

    def __init__(self, funcion, parent=None):
        super().__init__(parent)
        self.funcion = funcion

    def run(self):
        try:
            self.lista.emit(self.funcion())
        except Exception as exc:
            self.fallo.emit(str(exc))


class PantallaAsistente(QWidget):
    def __init__(self, estado: EstadoActual | None = None):
        super().__init__()
        self.setObjectName("pantalla")
        self.caso = CasoAsistente(estado)
        self._ultima_respuesta = ""
        self._tarea = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 18, 16, 18)
        layout.setSpacing(14)

        introduccion = QFrame()
        introduccion.setObjectName("tarjeta")
        intro_layout = QVBoxLayout(introduccion)
        intro_layout.setContentsMargins(18, 14, 18, 14)
        titulo = QLabel("Asistente agrícola")
        titulo.setObjectName("tituloSeccion")
        descripcion = QLabel("Pregunta sobre plagas, síntomas o el resultado de tu última detección.")
        descripcion.setObjectName("textoSecundario")
        intro_layout.addWidget(titulo)
        intro_layout.addWidget(descripcion)
        layout.addWidget(introduccion)

        sugerencias = QVBoxLayout()
        sugerencias.setSpacing(8)
        for texto in (
            "¿Qué se detectó?",
            "¿Cómo controlo esta plaga?",
            "¿Qué síntomas debo revisar?",
        ):
            boton = QPushButton(texto)
            boton.setObjectName("botonPreguntaRapida")
            boton.setMinimumHeight(32)
            boton.clicked.connect(lambda _marcado=False, pregunta=texto: self._usar_sugerencia(pregunta))
            sugerencias.addWidget(boton)
        layout.addLayout(sugerencias)

        self.respuesta = QTextEdit()
        self.respuesta.setObjectName("respuestaAsistente")
        self.respuesta.setReadOnly(True)
        self.respuesta.setPlaceholderText("Tus preguntas y respuestas aparecerán aquí")
        layout.addWidget(self.respuesta, 1)

        entrada = QFrame()
        entrada.setObjectName("tarjeta")
        entrada_layout = QVBoxLayout(entrada)
        entrada_layout.setContentsMargins(10, 10, 10, 10)
        self.pregunta = QLineEdit()
        self.pregunta.setPlaceholderText("Escribe una pregunta sobre el cultivo...")
        self.pregunta.returnPressed.connect(self.consultar)
        consultar = QPushButton("Enviar")
        consultar.setObjectName("botonPrimario")
        consultar.clicked.connect(self.consultar)
        escuchar = QPushButton("Usar micrófono")
        escuchar.setObjectName("botonSecundario")
        escuchar.clicked.connect(self.escuchar)
        leer = QPushButton("Leer respuesta")
        leer.setObjectName("botonSecundario")
        leer.clicked.connect(self.leer_respuesta)
        segundos = QSpinBox()
        segundos.setRange(2, 15)
        segundos.setValue(6)
        segundos.setSuffix(" s")
        segundos.setToolTip("Duración de la grabación")
        self.segundos = segundos
        fila_pregunta = QHBoxLayout()
        fila_pregunta.addWidget(self.pregunta, 1)
        fila_pregunta.addWidget(consultar)
        fila_herramientas = QHBoxLayout()
        fila_herramientas.addWidget(escuchar)
        fila_herramientas.addWidget(leer)
        fila_herramientas.addStretch(1)
        fila_herramientas.addWidget(QLabel("Grabación:"))
        fila_herramientas.addWidget(segundos)
        entrada_layout.addLayout(fila_pregunta)
        entrada_layout.addLayout(fila_herramientas)
        layout.addWidget(entrada)

    def _usar_sugerencia(self, pregunta):
        self.pregunta.setText(pregunta)
        self.consultar()

    def consultar(self):
        pregunta = self.pregunta.text().strip()
        if self._ejecutar(lambda: (pregunta, self.caso.responder_texto(pregunta)), "Buscando..."):
            self.pregunta.clear()

    def escuchar(self):
        segundos = self.segundos.value()
        self._ejecutar(
            lambda: self.caso.escuchar_y_responder(segundos),
            f"Habla ahora ({segundos} s); después se procesará el audio...",
        )

    def _ejecutar(self, funcion, aviso):
        if self._tarea is not None and self._tarea.isRunning():
            return False
        detener()
        self.setCursor(Qt.CursorShape.WaitCursor)
        self.pregunta.setPlaceholderText(aviso)
        self._tarea = Tarea(funcion, self)
        self._tarea.lista.connect(self._terminar)
        self._tarea.fallo.connect(self._fallar)
        self._tarea.start()
        return True

    def _restaurar(self):
        self.unsetCursor()
        self.pregunta.setPlaceholderText("Escribe una pregunta sobre el cultivo...")

    def _terminar(self, datos):
        pregunta, resultado = datos
        self._restaurar()
        self._mostrar_resultado(resultado, pregunta or "No se entendió la pregunta")
        try:
            hablar(resultado.texto)
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo reproducir la respuesta", str(exc))

    def _fallar(self, mensaje):
        self._restaurar()
        QMessageBox.warning(self, "No se pudo completar la consulta", mensaje)

    def leer_respuesta(self):
        if not self._ultima_respuesta:
            return
        try:
            hablar(self._ultima_respuesta)
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo reproducir la respuesta", str(exc))

    def _mostrar_resultado(self, resultado, pregunta):
        self._ultima_respuesta = resultado.texto
        fuentes = ""
        if resultado.fuentes:
            fuentes = "<br><br><b>Fuentes consultadas</b><br>"
            for fuente in resultado.fuentes:
                titulo = escape(str(fuente.get("titulo") or fuente.get("fuente") or "Fuente"))
                referencia = escape(str(fuente.get("url") or fuente.get("archivo") or ""))
                fuentes += f"• {titulo}"
                if referencia:
                    fuentes += f"<br><span style='color:#6b7280'>{referencia}</span>"
                fuentes += "<br>"
        pregunta_html = escape(pregunta)
        respuesta_html = escape(resultado.texto).replace("\n", "<br>")
        contenido = (
            "<div style='background-color:#252525; color:#f4f4f5; padding:10px; "
            "border-radius:8px; margin:8px 0;'>"
            "<b style='color:#60a5fa'>Tú</b><br>"
            f"<span style='color:#f4f4f5'>{pregunta_html}</span></div>"
            "<div style='background-color:#303030; color:#f4f4f5; padding:10px; "
            "border:1px solid #3b3b3b; border-radius:8px; margin:8px 0;'>"
            "<b style='color:#00d6c5'>Asistente</b><br>"
            f"<span style='color:#f4f4f5'>{respuesta_html}</span>{fuentes}</div>"
        )
        self.respuesta.append(contenido)
