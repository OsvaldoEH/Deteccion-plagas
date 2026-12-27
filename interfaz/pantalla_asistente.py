"""Pantalla del asistente de texto y voz con presentación tipo chat."""

from html import escape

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
from src.voz.texto_a_voz import hablar


class PantallaAsistente(QWidget):
    def __init__(self, estado: EstadoActual | None = None):
        super().__init__()
        self.setObjectName("pantalla")
        self.caso = CasoAsistente(estado)
        self._ultima_respuesta = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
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

        sugerencias = QHBoxLayout()
        sugerencias.setSpacing(8)
        for texto in (
            "¿Qué se detectó?",
            "¿Cómo controlo esta plaga?",
            "¿Qué síntomas debo revisar?",
        ):
            boton = QPushButton(texto)
            boton.setObjectName("botonPreguntaRapida")
            boton.clicked.connect(lambda _marcado=False, pregunta=texto: self._usar_sugerencia(pregunta))
            sugerencias.addWidget(boton)
        sugerencias.addStretch(1)
        layout.addLayout(sugerencias)

        self.respuesta = QTextEdit()
        self.respuesta.setObjectName("respuestaAsistente")
        self.respuesta.setReadOnly(True)
        self.respuesta.setPlaceholderText("Tus preguntas y respuestas aparecerán aquí")
        layout.addWidget(self.respuesta, 1)

        entrada = QFrame()
        entrada.setObjectName("tarjeta")
        entrada_layout = QHBoxLayout(entrada)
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
        entrada_layout.addWidget(self.pregunta, 1)
        entrada_layout.addWidget(consultar)
        entrada_layout.addWidget(escuchar)
        entrada_layout.addWidget(leer)
        entrada_layout.addWidget(QLabel("Grabación:"))
        entrada_layout.addWidget(segundos)
        layout.addWidget(entrada)

    def _usar_sugerencia(self, pregunta):
        self.pregunta.setText(pregunta)
        self.consultar()

    def consultar(self):
        pregunta = self.pregunta.text().strip()
        resultado = self.caso.responder_texto(pregunta)
        self._mostrar_resultado(resultado, pregunta or "Pregunta vacía")
        self.pregunta.clear()

    def escuchar(self):
        try:
            pregunta, resultado = self.caso.escuchar_y_responder(self.segundos.value())
            self._mostrar_resultado(resultado, pregunta or "Pregunta por voz")
        except Exception as exc:
            QMessageBox.warning(self, "No se pudo usar el micrófono", str(exc))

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
            "<div style='margin:8px 0;'><b style='color:#2563eb'>Tú</b><br>"
            f"{pregunta_html}</div>"
            "<div style='background:#eff6ff; padding:10px; border-radius:8px; margin:8px 0;'>"
            f"<b style='color:#1d4ed8'>Asistente</b><br>{respuesta_html}{fuentes}</div>"
        )
        self.respuesta.append(contenido)
