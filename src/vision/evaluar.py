"""Evaluación del detector con el conjunto de prueba reservado."""

from pathlib import Path
from typing import Any

from config.settings import DATASET
from src.vision.validar_dataset import validar


def _a_lista(valor: Any) -> list:
    if valor is None:
        return []
    if hasattr(valor, "cpu"):
        valor = valor.cpu()
    if hasattr(valor, "tolist"):
        return valor.tolist()
    return list(valor) if not isinstance(valor, (str, bytes)) else [valor]


def _nombre(nombres: Any, indice: int) -> str:
    if isinstance(nombres, dict):
        return str(nombres.get(indice, indice))
    try:
        return str(nombres[indice])
    except (IndexError, KeyError, TypeError):
        return str(indice)


def _matriz_confusion(metricas: Any) -> list[list[float]]:
    matriz = getattr(getattr(metricas, "confusion_matrix", None), "matrix", None)
    if matriz is None:
        matriz = getattr(metricas, "confusion_matrix", None)
    salida = _a_lista(matriz)
    return [[float(valor) for valor in fila] for fila in salida] if salida and isinstance(salida[0], (list, tuple)) else []


def _tiempo_inferencia(metricas: Any) -> float | None:
    speed = getattr(metricas, "speed", {}) or {}
    if not isinstance(speed, dict) or speed.get("inference") is None:
        return None
    try:
        # Ultralytics expresa speed en ms por imagen.
        return float(speed["inference"])
    except (TypeError, ValueError):
        return None


def evaluar(ruta_modelo: str | Path) -> dict[str, Any]:
    """Evalúa ``ruta_modelo`` sobre ``test`` y devuelve métricas reales.

    Si aún no hay dataset, pesos o evaluación, la función falla de manera
    explícita: nunca devuelve números de ejemplo.
    """

    ruta = Path(ruta_modelo)
    if not ruta.is_file():
        raise FileNotFoundError(f"No existe el modelo a evaluar: {ruta}")
    errores, _ = validar()
    if errores:
        raise ValueError("El dataset no está listo para evaluar:\n" + "\n".join(errores[:12]))
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise ImportError("Instala ultralytics antes de evaluar.") from exc
    modelo = YOLO(str(ruta))
    metricas = modelo.val(
        data=str(DATASET / "data.yaml"),
        split="test",
        device="cpu",
        plots=True,
    )
    caja = getattr(metricas, "box", None)
    if caja is None:
        raise RuntimeError("Ultralytics no devolvió métricas de cajas")
    nombres = getattr(modelo, "names", {})
    mapas = _a_lista(getattr(caja, "maps", []))
    precisiones = _a_lista(getattr(caja, "p", []))
    recalls = _a_lista(getattr(caja, "r", []))
    ap50 = _a_lista(getattr(caja, "ap50", []))
    por_clase = {}
    for indice, valor in enumerate(mapas):
        por_clase[_nombre(nombres, indice)] = {
            "precision": float(precisiones[indice]) if indice < len(precisiones) else None,
            "recall": float(recalls[indice]) if indice < len(recalls) else None,
            "map50": float(ap50[indice]) if indice < len(ap50) else None,
            "map50_95": float(valor),
        }
    return {
        "precision": float(caja.mp),
        "recall": float(caja.mr),
        "map50": float(caja.map50),
        "map50_95": float(caja.map),
        "matriz_confusion": _matriz_confusion(metricas),
        "tiempo_inferencia_ms": _tiempo_inferencia(metricas),
        "por_clase": por_clase,
        "split": "test",
        "modelo": str(ruta),
    }
