"""Entrena el clasificador de intenciones desde el CSV del proyecto."""

from src.pln.intenciones import entrenar_clasificador


if __name__ == "__main__":
    modelo = entrenar_clasificador("data/intenciones/preguntas.csv")
    print(f"Clasificador entrenado: {len(modelo.classes_)} intenciones")
