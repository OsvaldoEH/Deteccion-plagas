"""Persistencia SQLite del historial de análisis.

Las consultas usan parámetros en todo momento. El repositorio se puede
instanciar con una ruta temporal, lo que permite probarlo sin tocar el
historial real de la aplicación.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from config.settings import DATABASE
from src.integracion.esquemas import ResultadoAnalisis, validar


class RepositorioHistorial:
    """Repositorio de análisis y detecciones relacionados."""

    def __init__(self, ruta: str | Path | None = None):
        self.ruta = Path(ruta or DATABASE)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.inicializar()

    @contextmanager
    def _conexion(self) -> Iterator[sqlite3.Connection]:
        conexion = sqlite3.connect(self.ruta)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON")
        try:
            yield conexion
        except Exception:
            conexion.rollback()
            raise
        else:
            conexion.commit()
        finally:
            conexion.close()

    def inicializar(self) -> None:
        with self._conexion() as conexion:
            conexion.executescript(
                """
                CREATE TABLE IF NOT EXISTS analisis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha_hora TEXT NOT NULL,
                    imagen_original TEXT NOT NULL,
                    imagen_procesada TEXT,
                    total_detecciones INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS detecciones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    analisis_id INTEGER NOT NULL,
                    clase_id INTEGER NOT NULL,
                    clase TEXT NOT NULL,
                    confianza REAL NOT NULL,
                    x1 REAL NOT NULL,
                    y1 REAL NOT NULL,
                    x2 REAL NOT NULL,
                    y2 REAL NOT NULL,
                    FOREIGN KEY (analisis_id) REFERENCES analisis(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_detecciones_analisis
                    ON detecciones(analisis_id);
                CREATE INDEX IF NOT EXISTS idx_analisis_fecha
                    ON analisis(fecha_hora DESC);
                """
            )

    def guardar_analisis(
        self,
        resultado: ResultadoAnalisis,
        imagen_original: str | Path | None = None,
        imagen_procesada: str | Path | None = None,
    ) -> int:
        if not validar(resultado):
            raise ValueError("No se puede guardar un resultado con detecciones inválidas")
        original = str(imagen_original or resultado.origen or "")
        if not original or original.startswith("<"):
            raise ValueError("El historial necesita una ruta de imagen original")
        procesada = str(imagen_procesada or resultado.ruta_procesada or "") or None
        fecha = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._conexion() as conexion:
            cursor = conexion.execute(
                """
                INSERT INTO analisis (fecha_hora, imagen_original, imagen_procesada, total_detecciones)
                VALUES (?, ?, ?, ?)
                """,
                (fecha, original, procesada, len(resultado.detecciones)),
            )
            analisis_id = int(cursor.lastrowid)
            conexion.executemany(
                """
                INSERT INTO detecciones
                    (analisis_id, clase_id, clase, confianza, x1, y1, x2, y2)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        analisis_id,
                        deteccion.clase_id,
                        deteccion.clase,
                        deteccion.confianza,
                        deteccion.x1,
                        deteccion.y1,
                        deteccion.x2,
                        deteccion.y2,
                    )
                    for deteccion in resultado.detecciones
                ],
            )
        return analisis_id

    def listar_analisis(self, limite: int = 100) -> list[dict[str, Any]]:
        if limite <= 0:
            raise ValueError("limite debe ser mayor que cero")
        with self._conexion() as conexion:
            filas = conexion.execute(
                """
                SELECT id, fecha_hora, imagen_original, imagen_procesada, total_detecciones
                FROM analisis ORDER BY fecha_hora DESC, id DESC LIMIT ?
                """,
                (int(limite),),
            ).fetchall()
        return [dict(fila) for fila in filas]

    def obtener_analisis(self, analisis_id: int) -> dict[str, Any] | None:
        with self._conexion() as conexion:
            fila = conexion.execute(
                """
                SELECT id, fecha_hora, imagen_original, imagen_procesada, total_detecciones
                FROM analisis WHERE id = ?
                """,
                (analisis_id,),
            ).fetchone()
            if fila is None:
                return None
            detecciones = conexion.execute(
                """
                SELECT id, clase_id, clase, confianza, x1, y1, x2, y2
                FROM detecciones WHERE analisis_id = ? ORDER BY id
                """,
                (analisis_id,),
            ).fetchall()
        salida = dict(fila)
        salida["detecciones"] = [dict(deteccion) for deteccion in detecciones]
        return salida

    def eliminar_analisis(self, analisis_id: int) -> bool:
        with self._conexion() as conexion:
            cursor = conexion.execute("DELETE FROM analisis WHERE id = ?", (analisis_id,))
        return cursor.rowcount > 0

    def estadisticas(self) -> dict[str, Any]:
        with self._conexion() as conexion:
            total_analisis = conexion.execute("SELECT COUNT(*) FROM analisis").fetchone()[0]
            total_objetos = conexion.execute("SELECT COUNT(*) FROM detecciones").fetchone()[0]
            filas = conexion.execute(
                "SELECT clase, COUNT(*) AS cantidad FROM detecciones GROUP BY clase ORDER BY clase"
            ).fetchall()
        return {
            "total_analisis": int(total_analisis),
            "total_objetos": int(total_objetos),
            "por_clase": {str(fila["clase"]): int(fila["cantidad"]) for fila in filas},
        }
