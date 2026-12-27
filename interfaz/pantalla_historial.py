"""Consulta y eliminación explícita del historial SQLite."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.base_datos import RepositorioHistorial


class PantallaHistorial(QWidget):
    def __init__(self, historial: RepositorioHistorial | None = None):
        super().__init__()
        self.historial = historial or RepositorioHistorial()
        self.tabla = QTableWidget(0, 5)
        self.tabla.setHorizontalHeaderLabels(["ID", "Fecha", "Imagen original", "Procesada", "Objetos"])
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla.itemSelectionChanged.connect(self._mostrar_seleccion)
        self.vista = QLabel("Selecciona un análisis para ver la imagen procesada")
        self.vista.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.vista.setMinimumHeight(180)
        self.vista.setWordWrap(True)
        actualizar = QPushButton("Actualizar")
        actualizar.clicked.connect(self.actualizar)
        eliminar = QPushButton("Eliminar análisis")
        eliminar.clicked.connect(self.eliminar_seleccion)
        acciones = QHBoxLayout()
        acciones.addWidget(actualizar)
        acciones.addWidget(eliminar)
        acciones.addStretch()
        layout = QVBoxLayout(self)
        layout.addLayout(acciones)
        layout.addWidget(self.tabla)
        layout.addWidget(self.vista)
        self.actualizar()

    def actualizar(self):
        filas = self.historial.listar_analisis()
        self.tabla.setRowCount(len(filas))
        for fila, datos in enumerate(filas):
            valores = (
                str(datos["id"]),
                datos["fecha_hora"],
                datos["imagen_original"],
                datos["imagen_procesada"] or "",
                str(datos["total_detecciones"]),
            )
            for columna, valor in enumerate(valores):
                item = QTableWidgetItem(valor)
                if columna == 0:
                    item.setData(Qt.ItemDataRole.UserRole, datos["id"])
                self.tabla.setItem(fila, columna, item)
        self.tabla.resizeColumnsToContents()

    def _id_seleccionado(self) -> int | None:
        filas = self.tabla.selectionModel().selectedRows()
        if not filas:
            return None
        item = self.tabla.item(filas[0].row(), 0)
        return int(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def _mostrar_seleccion(self):
        analisis_id = self._id_seleccionado()
        if analisis_id is None:
            return
        datos = self.historial.obtener_analisis(analisis_id)
        ruta = Path(datos["imagen_procesada"]) if datos and datos["imagen_procesada"] else None
        if ruta and ruta.is_file():
            pixmap = QPixmap(str(ruta))
            self.vista.setPixmap(pixmap.scaled(self.vista.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
        else:
            self.vista.setText("La imagen procesada ya no está disponible en disco")

    def eliminar_seleccion(self):
        analisis_id = self._id_seleccionado()
        if analisis_id is None:
            QMessageBox.information(self, "Historial", "Selecciona un análisis")
            return
        confirmacion = QMessageBox.question(
            self,
            "Eliminar análisis",
            "¿Eliminar este análisis y sus detecciones del historial?",
        )
        if confirmacion == QMessageBox.StandardButton.Yes:
            self.historial.eliminar_analisis(analisis_id)
            self.actualizar()
            self.vista.setText("Selecciona un análisis para ver la imagen procesada")
