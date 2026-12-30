from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QCloseEvent

from interfaz.pantalla_asistente import PantallaAsistente
from interfaz.pantalla_deteccion import PantallaDeteccion
from src.aplicacion.estado_actual import EstadoActual


class VentanaPrincipal(QMainWindow):
    """Ventana única con detección completa y asistente lateral desplegable."""

    def __init__(self, estado=None):
        super().__init__()
        self.setWindowTitle("PlagaMaíz · Detección")
        self.setMinimumSize(1320, 700)
        self.resize(1500, 820)
        self.estado = estado or EstadoActual()

        contenedor = QWidget()
        contenedor.setObjectName("contenedorPrincipal")
        contenido_layout = QVBoxLayout(contenedor)
        contenido_layout.setContentsMargins(0, 0, 0, 0)
        contenido_layout.setSpacing(0)
        contenido_layout.addWidget(self._crear_barra_superior())

        paneles = QWidget()
        paneles_layout = QHBoxLayout(paneles)
        paneles_layout.setContentsMargins(0, 0, 0, 0)
        paneles_layout.setSpacing(0)
        self.deteccion = PantallaDeteccion(self.estado)
        self.asistente = PantallaAsistente(self.estado)
        self.asistente.setObjectName("panelAsistente")
        self.asistente.setFixedWidth(420)
        paneles_layout.addWidget(self.deteccion, 1)
        paneles_layout.addWidget(self.asistente, 0)
        contenido_layout.addWidget(paneles, 1)

        self.setCentralWidget(contenedor)
        self.statusBar().showMessage("Listo para analizar el cultivo")

    def _crear_barra_superior(self):
        barra = QFrame()
        barra.setObjectName("barraSuperior")
        barra.setFixedHeight(70)
        layout = QHBoxLayout(barra)
        layout.setContentsMargins(24, 10, 24, 10)

        textos = QVBoxLayout()
        titulo = QLabel("Sistema de detección de plagas en maíz")
        titulo.setObjectName("tituloPantalla")
        subtitulo = QLabel("Cámara en vivo y resultados de detección")
        subtitulo.setObjectName("subtituloPantalla")
        textos.addWidget(titulo)
        textos.addWidget(subtitulo)
        layout.addLayout(textos)
        layout.addStretch(1)

        cuenta = QLabel("")
        cuenta.setObjectName("estadoSistema")
        layout.addWidget(cuenta)
        return barra

    def closeEvent(self, evento: QCloseEvent):
        self.asistente.detener_tarea()
        super().closeEvent(evento)
