"""Pantalla del asistente de texto y voz con presentación tipo chat."""

from html import escape
from threading import Event

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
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
    parcial = Signal(object)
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
        self._escuchando = False
        self._detener_audio = None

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
        escuchar = QPushButton("Activar micrófono")
        escuchar.setObjectName("botonSecundario")
        escuchar.setCheckable(True)
        escuchar.clicked.connect(self.escuchar)
        self.microfono = escuchar
        leer = QPushButton("Leer respuesta")
        leer.setObjectName("botonSecundario")
        leer.clicked.connect(self.leer_respuesta)
        fila_pregunta = QHBoxLayout()
        fila_pregunta.addWidget(self.pregunta, 1)
        fila_pregunta.addWidget(consultar)
        fila_herramientas = QHBoxLayout()
        fila_herramientas.addWidget(escuchar)
        fila_herramientas.addWidget(leer)
        fila_herramientas.addStretch(1)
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
        if self._escuchando:
            self._escuchando = False
            self.microfono.setEnabled(False)
            self.microfono.setText("Procesando audio...")
            self._detener_audio.set()
            self.setCursor(Qt.CursorShape.WaitCursor)
            self.pregunta.setPlaceholderText("Procesando lo que dijiste...")
            return

        if self._tarea is not None and self._tarea.isRunning():
            return
        detener()
        self._escuchando = True
        self._detener_audio = Event()
        self.microfono.setChecked(True)
        self.microfono.setText("Desactivar micrófono")
        self.pregunta.setPlaceholderText(
            "Micrófono activo: habla y guarda silencio para recibir la respuesta"
        )
        tarea = Tarea(
            lambda: self.caso.escuchar_continuamente(
                self._detener_audio, tarea.parcial.emit
            ),
            self,
        )
        tarea.parcial.connect(self._recibir_respuesta_voz)
        tarea.lista.connect(self._escucha_finalizada)
        tarea.fallo.connect(self._fallar)
        self._tarea = tarea
        tarea.start()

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
        self._escuchando = False
        self._detener_audio = None
        self.microfono.setEnabled(True)
        self.microfono.setChecked(False)
        self.microfono.setText("Activar micrófono")

    def _terminar(self, datos):
        pregunta, resultado = datos
        self._restaurar()
        if resultado is None:
            return
        self._mostrar_y_hablar(resultado, pregunta or "No se entendió la pregunta")

    def _recibir_respuesta_voz(self, datos):
        pregunta, resultado = datos
        if resultado is None:
            return
        self._mostrar_y_hablar(resultado, pregunta)
        if self._escuchando:
            self.pregunta.setPlaceholderText(
                "Micrófono activo: habla la siguiente pregunta"
            )

    def _escucha_finalizada(self, _datos):
        self._restaurar()

    def _mostrar_y_hablar(self, resultado, pregunta):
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
            f"<span style='color:#f4f4f5'>{respuesta_html}</span></div>"
        )
        self.respuesta.append(contenido)
