"""Aumentaciones moderadas para imágenes de maíz con cajas YOLO.

Ultralytics ya aplica transformaciones propias. Esta lista se habilita
explícitamente para añadir variación de iluminación, color y geometría sin
usar recortes agresivos que puedan eliminar insectos pequeños.
"""

import os


def crear_aumentaciones(nivel: str = "moderada") -> list:
    """Devuelve transformaciones Albumentations compatibles con YOLO."""

    try:
        os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
        import albumentations as A
    except ImportError as exc:
        raise ImportError("Instala albumentations para usar augmentación avanzada.") from exc

    if nivel not in {"moderada", "fuerte"}:
        raise ValueError("nivel debe ser 'moderada' o 'fuerte'")

    transformaciones = [
        A.HorizontalFlip(p=0.5),
        A.RandomBrightnessContrast(
            brightness_limit=0.15 if nivel == "moderada" else 0.25,
            contrast_limit=0.15 if nivel == "moderada" else 0.25,
            p=0.35,
        ),
        A.HueSaturationValue(
            hue_shift_limit=5 if nivel == "moderada" else 10,
            sat_shift_limit=10 if nivel == "moderada" else 20,
            val_shift_limit=10 if nivel == "moderada" else 20,
            p=0.25,
        ),
    ]
    if nivel == "fuerte":
        transformaciones.append(
            A.Affine(
                scale=(0.9, 1.1),
                translate_percent=(-0.04, 0.04),
                rotate=(-7, 7),
                shear=(-3, 3),
                p=0.25,
            )
        )
    return transformaciones
