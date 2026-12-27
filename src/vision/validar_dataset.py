"""Valida el dataset en formato YOLO. Uso: python -m src.vision.validar_dataset"""
from collections import Counter
from pathlib import Path

from PIL import Image
import yaml

from config.settings import CLASES, DATASET

EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp"}


def _clases_del_dataset() -> dict[int, str]:
    """Lee las clases del YAML y conserva un respaldo para pruebas aisladas."""

    ruta = Path(DATASET) / "data.yaml"
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        nombres = datos.get("names")
        if isinstance(nombres, dict):
            return {int(indice): str(nombre) for indice, nombre in nombres.items()}
        if isinstance(nombres, list):
            return {indice: str(nombre) for indice, nombre in enumerate(nombres)}
    except (OSError, TypeError, ValueError, yaml.YAMLError):
        pass
    return dict(CLASES)


def validar():
    errores, conteo = [], Counter()
    clases = _clases_del_dataset()
    for parte in ("train", "val", "test"):
        dir_img, dir_lab = DATASET / "images" / parte, DATASET / "labels" / parte
        imagenes = [p for p in dir_img.glob("*") if p.suffix.lower() in EXTENSIONES]
        if not imagenes:
            errores.append(f"Sin imágenes en {dir_img}")
        nombres = {p.stem for p in imagenes}
        for huerfana in dir_lab.glob("*.txt"):
            if huerfana.stem not in nombres:
                errores.append(f"Etiqueta sin imagen: {huerfana}")
        for img in imagenes:
            try:
                with Image.open(img) as im:
                    im.verify()
            except Exception:
                errores.append(f"Imagen ilegible: {img}")
            etiqueta = dir_lab / f"{img.stem}.txt"
            if not etiqueta.exists():
                errores.append(f"Falta la etiqueta: {etiqueta}")
                continue
            for n, linea in enumerate(etiqueta.read_text(encoding="utf-8").splitlines(), 1):
                if not linea.strip():
                    continue
                try:
                    clase, *coords = linea.split()
                    clase = int(clase)
                    x, y, ancho, alto = map(float, coords)
                    assert clase in clases
                    assert 0 <= x <= 1 and 0 <= y <= 1 and 0 < ancho <= 1 and 0 < alto <= 1
                    tolerancia = 1e-6
                    assert x - ancho / 2 >= -tolerancia and x + ancho / 2 <= 1 + tolerancia
                    assert y - alto / 2 >= -tolerancia and y + alto / 2 <= 1 + tolerancia
                except (ValueError, AssertionError):
                    errores.append(f"Caja fuera de la imagen o anotación inválida: {etiqueta}, línea {n}")
                else:
                    conteo[clases[clase]] += 1
    for nombre in clases.values():
        if not conteo[nombre]:
            print(f"AVISO: no hay ejemplos de la clase {nombre}")
    return errores, conteo


if __name__ == "__main__":
    errores, conteo = validar()
    print("Ejemplos por clase:", dict(conteo))
    for error in errores:
        print("ERROR:", error)
    raise SystemExit(1 if errores else 0)
