"""Valida un dataset YOLO para las siete clases del proyecto.

Uso: ``python -m src.vision.validar_dataset``.
"""

from collections import Counter
from math import isfinite
from pathlib import Path

from PIL import Image

from config.settings import CLASES, DATASET
from src.vision.catalogo_dataset import leer_nombres_yaml


EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp"}
SUBCONJUNTOS = ("train", "val", "test")


def _validar_catalogo(errores: list[str]) -> None:
    ruta = Path(DATASET) / "data.yaml"
    if not ruta.is_file():
        errores.append(f"No existe la configuración del dataset: {ruta}")
        return
    try:
        nombres = leer_nombres_yaml(ruta)
    except (OSError, UnicodeError, ValueError) as exc:
        errores.append(f"No se pudo leer {ruta}: {exc}")
        return
    esperado = {indice: nombre for indice, nombre in CLASES.items()}
    if nombres != esperado:
        errores.append(
            f"Clases de data.yaml incompatibles. Esperadas={esperado}; encontradas={nombres}"
        )


def _validar_linea(linea: str, ruta: Path, numero: int, errores: list[str], conteo: Counter) -> None:
    partes = linea.split()
    if len(partes) != 5:
        errores.append(f"Anotación inválida: {ruta}, línea {numero} (se esperan 5 valores)")
        return
    try:
        clase = int(partes[0])
        x, y, ancho, alto = (float(valor) for valor in partes[1:])
    except ValueError:
        errores.append(f"Anotación inválida: {ruta}, línea {numero} (valores no numéricos)")
        return
    if clase not in CLASES:
        errores.append(
            f"ID de clase fuera del catálogo 0..{max(CLASES)}: {ruta}, línea {numero}"
        )
        return
    if not all(isfinite(valor) for valor in (x, y, ancho, alto)):
        errores.append(f"Valores no finitos: {ruta}, línea {numero}")
        return
    if not (0 <= x <= 1 and 0 <= y <= 1 and 0 < ancho <= 1 and 0 < alto <= 1):
        errores.append(f"Coordenadas normalizadas inválidas: {ruta}, línea {numero}")
        return
    tolerancia = 1e-6
    if (
        x - ancho / 2 < -tolerancia
        or x + ancho / 2 > 1 + tolerancia
        or y - alto / 2 < -tolerancia
        or y + alto / 2 > 1 + tolerancia
    ):
        errores.append(f"Caja fuera de la imagen: {ruta}, línea {numero}")
        return
    conteo[CLASES[clase]] += 1


def validar():
    errores: list[str] = []
    conteo = Counter()
    _validar_catalogo(errores)
    for parte in SUBCONJUNTOS:
        dir_img = DATASET / "images" / parte
        dir_lab = DATASET / "labels" / parte
        if not dir_img.is_dir():
            errores.append(f"No existe la carpeta de imágenes: {dir_img}")
        if not dir_lab.is_dir():
            errores.append(f"No existe la carpeta de etiquetas: {dir_lab}")
        imagenes = [p for p in dir_img.glob("*") if p.suffix.lower() in EXTENSIONES]
        if not imagenes:
            errores.append(f"Sin imágenes en {dir_img}")
        nombres = {p.stem for p in imagenes}
        if dir_lab.is_dir():
            for huerfana in dir_lab.glob("*.txt"):
                if huerfana.stem not in nombres:
                    errores.append(f"Etiqueta sin imagen: {huerfana}")
        for imagen in imagenes:
            try:
                with Image.open(imagen) as archivo:
                    archivo.verify()
            except Exception as exc:
                errores.append(f"Imagen ilegible: {imagen} ({exc})")
            etiqueta = dir_lab / f"{imagen.stem}.txt"
            if not etiqueta.is_file():
                errores.append(f"Falta la etiqueta: {etiqueta}")
                continue
            try:
                lineas = etiqueta.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError) as exc:
                errores.append(f"No se pudo leer la etiqueta {etiqueta}: {exc}")
                continue
            for numero, linea in enumerate(lineas, 1):
                if linea.strip():
                    _validar_linea(linea, etiqueta, numero, errores, conteo)
    for nombre in CLASES.values():
        if not conteo[nombre]:
            errores.append(f"No hay ejemplos válidos de la clase {nombre}")
    return errores, conteo


if __name__ == "__main__":
    errores, conteo = validar()
    print("Ejemplos por clase:", dict(conteo))
    for error in errores:
        print("ERROR:", error)
    raise SystemExit(1 if errores else 0)
