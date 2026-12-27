from PySide6.QtWidgets import QMainWindow, QTabWidget

from interfaz.pantalla_asistente import PantallaAsistente
from interfaz.pantalla_deteccion import PantallaDeteccion
from interfaz.pantalla_inicio import PantallaInicio
from src.aplicacion.estado_actual import EstadoActual


class VentanaPrincipal(QMainWindow):
    def __init__(self, estado=None):
        super().__init__()
        self.setWindowTitle("Detector de plagas del maíz")
        self.resize(900, 600)
        self.estado = estado or EstadoActual()
        pestanas = QTabWidget()
        pestanas.addTab(PantallaInicio(), "Inicio")
        pestanas.addTab(PantallaDeteccion(self.estado), "Detección")
        pestanas.addTab(PantallaAsistente(self.estado), "Asistente")
        self.setCentralWidget(pestanas)
