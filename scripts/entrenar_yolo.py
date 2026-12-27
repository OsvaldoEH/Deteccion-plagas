"""Entrena YOLO con la configuración CPU del proyecto."""

import argparse
import sys
from pathlib import Path


# Permite ejecutar tanto ``python scripts/entrenar_yolo.py`` como
# ``python -m scripts.entrenar_yolo`` desde la raíz del proyecto.
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.vision.entrenar import entrenar


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=512)
    parser.add_argument("--batch", type=int, default=2)
    parser.add_argument("--model", default=None, help="Peso base; por defecto intenta yolo26n.pt y luego yolo11n.pt")
    parser.add_argument("--name", default="maiz_yolo")
    parser.add_argument("--augmentation", choices=("ninguna", "moderada", "fuerte"), default="moderada")
    parser.add_argument("--no-tensorboard", action="store_true")
    parser.add_argument("--quick", action="store_true", help="Configuración de prueba rápida, no apta como modelo final")
    args = parser.parse_args()
    if args.quick:
        args.epochs, args.imgsz, args.patience = 3, 416, 2
    else:
        args.patience = 20
    resultado = entrenar(
        epocas=args.epochs,
        tamano=args.imgsz,
        batch=args.batch,
        modelo_base=args.model,
        nombre=args.name,
        usar_albumentations=args.augmentation != "ninguna",
        nivel_aumentacion="moderada" if args.augmentation == "ninguna" else args.augmentation,
        tensorboard=not args.no_tensorboard,
        paciencia=args.patience,
    )
    print(f"Entrenamiento terminado: {resultado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
