"""Entrenamiento de YOLO para el detector de plagas.

El flujo valida primero las imágenes y etiquetas, entrena en CPU y copia el
mejor peso a ``models/yolo/best.pt`` para que la aplicación pueda cargarlo.
"""

from pathlib import Path
import shutil

from config.settings import DATASET, MODELO_BASE_YOLO, MODELO_YOLO, MODELOS
from src.vision.validar_dataset import validar


def _crear_modelo(modelo_base: str | None):
    """Carga el peso base preferido y usa YOLO11 como compatibilidad."""

    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise ImportError("Instala ultralytics para entrenar el detector.") from exc

    candidatos = [modelo_base] if modelo_base else [MODELO_BASE_YOLO, "yolo11n.pt"]
    ultimo_error = None
    for candidato in candidatos:
        if not candidato:
            continue
        try:
            return YOLO(candidato)
        except Exception as exc:  # el siguiente peso puede ser compatible
            ultimo_error = exc
    raise RuntimeError("No se pudo cargar un peso base de YOLO.") from ultimo_error


def entrenar(
    epocas: int = 50,
    tamano: int = 512,
    batch: int = 2,
    device: str = "cpu",
    modelo_base: str | None = None,
    nombre: str = "maiz_yolo",
    usar_albumentations: bool = True,
    nivel_aumentacion: str = "moderada",
    tensorboard: bool = True,
    paciencia: int = 20,
) -> Path:
    """Entrena YOLO y devuelve la ruta del mejor peso guardado."""

    if epocas <= 0 or tamano <= 0 or batch <= 0:
        raise ValueError("epocas, tamano y batch deben ser mayores que cero")
    if device != "cpu":
        raise ValueError("Este proyecto está configurado para entrenar únicamente en CPU")
    if nivel_aumentacion not in {"ninguna", "moderada", "fuerte"}:
        raise ValueError("nivel_aumentacion debe ser 'ninguna', 'moderada' o 'fuerte'")

    errores, conteo = validar()
    if errores:
        detalle = "\n".join(errores[:12])
        raise ValueError(f"El dataset no está listo para entrenar:\n{detalle}")
    print("Ejemplos por clase:", dict(conteo))

    modelo = _crear_modelo(modelo_base)
    carpeta_salida = MODELOS / "runs"

    # Ultralytics aplica Albumentations internamente. Estos parámetros ajustan
    # la intensidad y evitan recortes agresivos que podrían perder larvas.
    aumentacion = {
        "hsv_h": 0.015,
        "hsv_s": 0.70,
        "hsv_v": 0.40,
        "degrees": 7.0,
        "translate": 0.05,
        "scale": 0.20,
        "fliplr": 0.5,
    }
    if not usar_albumentations or nivel_aumentacion == "ninguna":
        aumentacion = {clave: 0.0 for clave in aumentacion}
    elif nivel_aumentacion == "fuerte":
        aumentacion.update({"degrees": 12.0, "translate": 0.10, "scale": 0.30})

    modelo.train(
        data=str(DATASET / "data.yaml"),
        epochs=epocas,
        imgsz=tamano,
        batch=batch,
        device=device,
        workers=0,
        project=str(carpeta_salida),
        name=nombre,
        exist_ok=True,
        patience=max(1, paciencia),
        cache=False,
        plots=tensorboard,
        seed=42,
        **aumentacion,
    )

    mejor = getattr(getattr(modelo, "trainer", None), "best", None)
    mejor = Path(mejor) if mejor else carpeta_salida / nombre / "weights" / "best.pt"
    if not mejor.exists():
        raise FileNotFoundError(f"No se encontró el mejor peso entrenado: {mejor}")
    MODELO_YOLO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(mejor, MODELO_YOLO)
    print(f"Mejor modelo guardado en: {MODELO_YOLO}")
    return MODELO_YOLO
