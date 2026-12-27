"""Uso: python importar_dataset.py "ruta_del_dataset_descomprimido" prefijo"""
import random
import shutil
import sys
from collections import Counter
from pathlib import Path

import yaml

# Orden de clases usado por YOLO. Debe coincidir con los IDs del data.yaml.
CLASES = [
    "fall-armyworm-egg",
    "fall-armyworm-frass",
    "fall-armyworm-larva",
    "fall-armyworm-larval-damage",
    "healthy-maize",
    "maize-streak-disease",
]
MAPA = {nombre: indice for indice, nombre in enumerate(CLASES)}
FONDO = 0.10  # imágenes sin plaga que se conservan, respecto a las que sí tienen
PARTES = {"train": "train", "valid": "val", "test": "test"}

if len(sys.argv) != 3:
    sys.exit(__doc__)
origen, prefijo = Path(sys.argv[1]), sys.argv[2]
prefijo = prefijo.rstrip("\\/_")
if not prefijo:
    sys.exit("El prefijo no puede estar vacío")
destino = Path(__file__).resolve().parent / "dataset"
nombres = yaml.safe_load((origen / "data.yaml").read_text(encoding="utf-8"))["names"]
random.seed(42)


def nombre_origen(indice: int) -> str:
    """Obtiene el nombre de clase de YAML aunque venga como lista o diccionario."""

    if isinstance(nombres, dict):
        return str(nombres.get(indice, nombres.get(str(indice), "")))
    return str(nombres[indice])


def normalizar_caja(valores: list[float]) -> list[float] | None:
    """Convierte una caja o polígono a YOLO y la recorta a [0, 1]."""

    if len(valores) > 4:
        if len(valores) % 2:
            return None
        xs, ys = valores[0::2], valores[1::2]
        valores = [
            (min(xs) + max(xs)) / 2,
            (min(ys) + max(ys)) / 2,
            max(xs) - min(xs),
            max(ys) - min(ys),
        ]
    if len(valores) != 4:
        return None
    x, y, ancho, alto = valores
    x1, y1 = max(0.0, x - ancho / 2), max(0.0, y - alto / 2)
    x2, y2 = min(1.0, x + ancho / 2), min(1.0, y + alto / 2)
    if x2 <= x1 or y2 <= y1:
        return None
    return [(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1]

for parte in PARTES.values():
    for carpeta in (destino / "images" / parte, destino / "labels" / parte):
        carpeta.mkdir(parents=True, exist_ok=True)
        for anterior in carpeta.glob(f"{prefijo}_*"):
            if anterior.is_file():
                anterior.unlink()

for parte, salida in PARTES.items():
    con, sin = [], []
    for img in sorted((origen / parte / "images").glob("*")):
        etiqueta = origen / parte / "labels" / f"{img.stem}.txt"
        if not etiqueta.exists():
            continue
        cajas = []
        tiene_objetos = False
        for linea in etiqueta.read_text(encoding="utf-8").splitlines():
            if not linea.strip():
                continue
            clase, *v = linea.split()
            tiene_objetos = True
            nombre = nombre_origen(int(clase))
            if nombre not in MAPA:
                continue
            v = normalizar_caja([float(n) for n in v])
            if v is not None:
                cajas.append(f"{MAPA[nombre]} " + " ".join(f"{n:.8f}" for n in v))
        # Una imagen con clases no seleccionadas no debe convertirse en fondo:
        # podría enseñar al modelo que un objeto real es una imagen negativa.
        if cajas:
            con.append((img, cajas))
        elif not tiene_objetos:
            sin.append((img, cajas))
    elegidas = con + random.sample(sin, min(len(sin), int(len(con) * FONDO)))
    for img, cajas in elegidas:
        dir_img, dir_lab = destino / "images" / salida, destino / "labels" / salida
        dir_img.mkdir(parents=True, exist_ok=True)
        dir_lab.mkdir(parents=True, exist_ok=True)
        shutil.copy2(img, dir_img / f"{prefijo}_{img.name}")
        (dir_lab / f"{prefijo}_{img.stem}.txt").write_text("\n".join(cajas), encoding="utf-8")
    conteo = Counter()
    for _, cajas in con:
        for caja in cajas:
            conteo[int(caja.split()[0])] += 1
    print(
        f"{salida}: {len(con)} con objetos, "
        f"{len(elegidas) - len(con)} de fondo, clases={dict(sorted(conteo.items()))}"
    )

data_yaml = {
    "train": "images/train",
    "val": "images/val",
    "test": "images/test",
    "names": CLASES,
}
(destino / "data.yaml").write_text(
    yaml.safe_dump(data_yaml, sort_keys=False, allow_unicode=True),
    encoding="utf-8",
)
print(f"Configuración YOLO escrita en: {destino / 'data.yaml'}")
