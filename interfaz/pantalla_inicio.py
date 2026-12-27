from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class PantallaInicio(QWidget):
    def __init__(self):
        super().__init__()
        etiqueta = QLabel(
            "Detector de plagas del maíz\n\n"
            "Selecciona una imagen o abre la cámara para identificar huevos, "
            "excremento, larvas, daño larval y enfermedades del maíz.\n\n"
            "El asistente responde con información recuperada de fuentes agrícolas indexadas."
        )
        etiqueta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        etiqueta.setWordWrap(True)
        QVBoxLayout(self).addWidget(etiqueta)
