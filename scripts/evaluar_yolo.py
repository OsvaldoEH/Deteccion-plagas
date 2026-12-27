"""Evalúa un peso YOLO sobre el conjunto de prueba reservado."""

import argparse
import json

from config.settings import MODELO_YOLO
from src.vision.evaluar import evaluar


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=str(MODELO_YOLO))
    args = parser.parse_args()
    print(json.dumps(evaluar(args.model), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
