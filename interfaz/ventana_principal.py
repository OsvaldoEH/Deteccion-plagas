from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from interfaz.pantalla_asistente import PantallaAsistente
from interfaz.pantalla_deteccion import PantallaDeteccion
from src.aplicacion.estado_actual import EstadoActual


class VentanaPrincipal(QMainWindow):
    """Ventana principal centrada en la detección y el asistente."""

    def __init__(self, estado=None):
        super().__init__()
        self.setWindowTitle("PlagaMaíz · Detección")
        self.setMinimumSize(1100, 700)
        self.resize(1240, 800)
        self.estado = estado or EstadoActual()

        contenedor = QWidget()
        contenedor.setObjectName("contenedorPrincipal")
        distribucion = QHBoxLayout(contenedor)
        distribucion.setContentsMargins(0, 0, 0, 0)
        distribucion.setSpacing(0)
        distribucion.addWidget(self._crear_barra_lateral())

        contenido = QWidget()
        contenido_layout = QVBoxLayout(contenido)
        contenido_layout.setContentsMargins(0, 0, 0, 0)
        contenido_layout.setSpacing(0)
        contenido_layout.addWidget(self._crear_barra_superior())

        self.paginas = QStackedWidget()
        self.deteccion = PantallaDeteccion(self.estado)
        self.asistente = PantallaAsistente(self.estado)
        self.paginas.addWidget(self.deteccion)
        self.paginas.addWidget(self.asistente)
        contenido_layout.addWidget(self.paginas, 1)
        distribucion.addWidget(contenido, 1)

        self.setCentralWidget(contenedor)
        self.statusBar().showMessage("Listo para analizar el cultivo")
        self._mostrar_pagina(0)

    def _crear_barra_lateral(self):
        barra = QFrame()
        barra.setObjectName("barraLateral")
        barra.setFixedWidth(220)
        layout = QVBoxLayout(barra)
        layout.setContentsMargins(14, 18, 14, 18)
        layout.setSpacing(8)

        marca_layout = QHBoxLayout()
        marca_layout.setSpacing(9)
        logo = QLabel("P")
        logo.setObjectName("logoMarca")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(42, 42)
        marca_layout.addWidget(logo)
        marca_texto = QVBoxLayout()
        marca = QLabel("PlagaMaíz")
        marca.setObjectName("marca")
        subtitulo = QLabel("Monitoreo agrícola")
        subtitulo.setObjectName("submarca")
        marca_texto.addWidget(marca)
        marca_texto.addWidget(subtitulo)
        marca_layout.addLayout(marca_texto)
        layout.addLayout(marca_layout)
        layout.addSpacing(28)

        self._botones_nav = []
        opciones = [
            ("Detección", 0, QStyle.StandardPixmap.SP_FileDialogContentsView),
            ("Asistente", 1, QStyle.StandardPixmap.SP_MessageBoxInformation),
        ]
        for texto, indice, icono in opciones:
            boton = QPushButton(texto)
            boton.setObjectName("botonNavegacion")
            boton.setCheckable(True)
            boton.setIcon(self.style().standardIcon(icono))
            boton.setIconSize(QSize(18, 18))
            boton.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            boton.clicked.connect(lambda _marcado=False, pagina=indice: self._mostrar_pagina(pagina))
            layout.addWidget(boton)
            self._botones_nav.append(boton)

        layout.addStretch(1)
        version = QLabel("Detector de plagas\nVersión 1.0")
        version.setObjectName("version")
        layout.addWidget(version)
        return barra

    def _crear_barra_superior(self):
        barra = QFrame()
        barra.setObjectName("barraSuperior")
        barra.setFixedHeight(70)
        layout = QHBoxLayout(barra)
        layout.setContentsMargins(24, 10, 24, 10)

        textos = QVBoxLayout()
        self.titulo_pantalla = QLabel("Detecciones")
        self.titulo_pantalla.setObjectName("tituloPantalla")
        self.subtitulo_pantalla = QLabel("Cámara en vivo / revisión de incidencias")
        self.subtitulo_pantalla.setObjectName("subtituloPantalla")
        textos.addWidget(self.titulo_pantalla)
        textos.addWidget(self.subtitulo_pantalla)
        layout.addLayout(textos)
        layout.addStretch(1)

        cuenta = QLabel("●  Sistema listo")
        cuenta.setObjectName("estadoSistema")
        layout.addWidget(cuenta)
        return barra

    def _mostrar_pagina(self, indice: int):
        self.paginas.setCurrentIndex(indice)
        textos = {
            0: ("Detecciones", "Cámara en vivo / revisión de incidencias"),
            1: ("Asistente agrícola", "Consulta información sobre plagas y resultados"),
        }
        titulo, subtitulo = textos[indice]
        self.titulo_pantalla.setText(titulo)
        self.subtitulo_pantalla.setText(subtitulo)
        for posicion, boton in enumerate(self._botones_nav):
            boton.setChecked(posicion == indice)
