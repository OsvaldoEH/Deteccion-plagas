"""Tema oscuro para la interfaz de monitoreo agrícola."""

from PySide6.QtWidgets import QApplication


ESTILO_MODERNO = """
* {
    font-family: "Segoe UI";
    font-size: 10pt;
    color: #f4f4f5;
}

QMainWindow, QWidget#contenedorPrincipal, QWidget#pantallaDeteccion, QWidget#pantalla {
    background-color: #1e1e1e;
}

QFrame#barraLateral {
    background-color: #171717;
    border-right: 1px solid #303030;
}

QLabel#logoMarca {
    background-color: #00cbbb;
    border-radius: 8px;
    color: #062c2a;
    font-size: 20pt;
    font-weight: 800;
}

QLabel#marca {
    color: #ffffff;
    font-size: 14pt;
    font-weight: 700;
}

QLabel#submarca, QLabel#version, QLabel#textoSecundario {
    color: #929292;
}

QPushButton#botonNavegacion {
    background-color: transparent;
    border: none;
    border-radius: 7px;
    color: #9b9b9b;
    padding: 11px 14px;
    text-align: left;
}

QPushButton#botonNavegacion:hover {
    background-color: #252525;
    color: #ffffff;
}

QPushButton#botonNavegacion:checked {
    background-color: #073b39;
    color: #00d6c5;
    font-weight: 600;
}

QFrame#barraSuperior {
    background-color: #252525;
    border-bottom: 1px solid #343434;
}

QWidget#panelAsistente {
    background-color: #1e1e1e;
    border-left: 1px solid #3b3b3b;
}

QLabel#tituloPantalla, QLabel#tituloPanel, QLabel#tituloVisor {
    color: #f5f5f5;
    font-size: 15pt;
    font-weight: 700;
}

QLabel#tituloPanel, QLabel#tituloVisor {
    font-size: 12pt;
}

QLabel#estadoSistema {
    color: #00d6c5;
    font-weight: 600;
}

QFrame#panelCaso, QFrame#panelVisor, QFrame#tarjeta {
    background-color: #262626;
    border: 1px solid #353535;
    border-radius: 9px;
}

QLabel#etiquetaPanel {
    color: #a8a8a8;
    font-size: 9pt;
    font-weight: 600;
}

QLabel#estadoCamara {
    background-color: #073b39;
    border-radius: 7px;
    color: #00d6c5;
    padding: 7px 9px;
}

QFrame#panelVisor {
    background-color: #252525;
}

QLabel#imagenVisor {
    background-color: #111111;
    border: 1px solid #3b3b3b;
    border-radius: 7px;
    color: #737373;
    font-size: 11pt;
}

QLabel#totalResultado, QLabel#numeroMetrica {
    color: #00d6c5;
    font-size: 15pt;
    font-weight: 700;
}

QLabel#nombreMetrica, QLabel#resumenResultado {
    color: #c0c0c0;
}

QScrollArea#scrollResumen {
    background-color: #262626;
    border: none;
}

QScrollArea#scrollResumen QWidget {
    background-color: #262626;
}

QScrollBar:vertical {
    background-color: #202020;
    border: none;
    width: 9px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #555555;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background-color: #00a99d;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QPushButton#botonPrimario {
    background-color: #00cbbb;
    border: 1px solid #00cbbb;
    border-radius: 7px;
    color: #062c2a;
    font-weight: 700;
    padding: 9px 12px;
}

QPushButton#botonPrimario:hover {
    background-color: #00e0ce;
}

QPushButton#botonSecundario {
    background-color: #303030;
    border: 1px solid #454545;
    border-radius: 7px;
    color: #e5e5e5;
    padding: 9px 12px;
}

QPushButton#botonSecundario:hover {
    background-color: #3a3a3a;
    border-color: #00cbbb;
}

QPushButton#botonSecundario:checked {
    background-color: #7f1d1d;
    border-color: #ef4444;
    color: #ffffff;
    font-weight: 600;
}

QPushButton:disabled {
    background-color: #2b2b2b;
    border-color: #343434;
    color: #686868;
}

QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox {
    background-color: #303030;
    border: 1px solid #464646;
    border-radius: 6px;
    color: #f4f4f5;
    padding: 7px 9px;
    selection-background-color: #00a99d;
}

QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus {
    border: 1px solid #00cbbb;
}

QComboBox QAbstractItemView {
    background-color: #303030;
    border: 1px solid #454545;
    color: #f4f4f5;
    selection-background-color: #075a55;
}

QTextEdit#respuestaAsistente {
    background-color: #252525;
    border: 1px solid #3b3b3b;
    border-radius: 8px;
    color: #eeeeee;
    padding: 12px;
}

QPushButton#botonPreguntaRapida {
    background-color: #073b39;
    border: 1px solid #096963;
    border-radius: 14px;
    color: #00d6c5;
    padding: 7px 12px;
}

QPushButton#botonPreguntaRapida:hover {
    background-color: #0b4d49;
}

QStatusBar {
    background-color: #171717;
    border-top: 1px solid #303030;
    color: #8c8c8c;
}
"""


def aplicar_estilo(app: QApplication) -> None:
    """Aplica el estilo visual común a toda la aplicación."""

    app.setStyle("Fusion")
    app.setStyleSheet(ESTILO_MODERNO)
