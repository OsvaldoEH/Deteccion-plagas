"""Resumen estadístico del historial."""

from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from config.settings import NOMBRES_CLASES
from src.base_datos import RepositorioHistorial


class PantallaEstadisticas(QWidget):
    def __init__(self, historial: RepositorioHistorial | None = None):
        super().__init__()
        self.historial = historial or RepositorioHistorial()
        self.resumen = QLabel()
        self.resumen.setWordWrap(True)
        self._canvas = None
        self._figura = None
        actualizar = QPushButton("Actualizar estadísticas")
        actualizar.clicked.connect(self.actualizar)
        layout = QVBoxLayout(self)
        layout.addWidget(self.resumen)
        self._crear_grafica(layout)
        layout.addWidget(actualizar)
        self.actualizar()

    def _crear_grafica(self, layout):
        try:
            from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
            from matplotlib.figure import Figure
        except ImportError:
            self.resumen.setText("Matplotlib no está disponible; instala requirements.txt para mostrar gráficas.")
            return
        self._figura = Figure(figsize=(6, 3))
        self._canvas = FigureCanvasQTAgg(self._figura)
        layout.addWidget(self._canvas, 1)

    def actualizar(self):
        datos = self.historial.estadisticas()
        self.resumen.setText(
            f"Imágenes analizadas: {datos['total_analisis']}\n"
            f"Objetos detectados: {datos['total_objetos']}"
        )
        if self._figura is None:
            return
        self._figura.clear()
        eje = self._figura.add_subplot(111)
        por_clase = datos["por_clase"]
        nombres = list(por_clase)
        valores = [por_clase[nombre] for nombre in nombres]
        etiquetas = [NOMBRES_CLASES.get(nombre, nombre) for nombre in nombres]
        eje.bar(etiquetas, valores, color="#2f855a")
        eje.set_ylabel("Objetos")
        eje.set_title("Detecciones por clase")
        eje.tick_params(axis="x", labelrotation=15)
        self._figura.tight_layout()
        self._canvas.draw_idle()
