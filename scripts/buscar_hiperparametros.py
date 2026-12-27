"""Busca hiperparámetros con pocos trials para el equipo CPU."""

import argparse

from src.vision.busqueda_hiperparametros import optimizar


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--model", default=None)
    args = parser.parse_args()
    salida = optimizar(n_trials=args.trials, epocas=args.epochs, modelo_base=args.model)
    print(salida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
