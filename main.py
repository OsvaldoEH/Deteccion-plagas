import sys

from PySide6.QtWidgets import QApplication

from config.settings import preparar_directorios
from src.aplicacion.estado_actual import EstadoActual
from interfaz.ventana_principal import VentanaPrincipal

if __name__ == "__main__":
    preparar_directorios()
    app = QApplication(sys.argv)
    ventana = VentanaPrincipal(EstadoActual())
    ventana.show()
    sys.exit(app.exec())
