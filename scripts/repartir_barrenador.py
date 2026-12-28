"""Mueve parte de las imágenes sb_ de train a val (15 %) y test (15 %).

Uso: python -m scripts.repartir_barrenador
"""
import random
import shutil
import sys
from collections import defaultdict

from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import DATASET

if any(DATASET.glob("images/val/sb_*")) or any(DATASET.glob("images/test/sb_*")):
    sys.exit("Ya hay imágenes sb_ en val o test; no se movió nada.")

# Las copias aumentadas de Roboflow (nombre.rf.codigo) deben quedar juntas
grupos = defaultdict(list)
for img in (DATASET / "images" / "train").glob("sb_*"):
    grupos[img.name.split(".rf.")[0]].append(img)

claves = sorted(grupos)
random.seed(42)
random.shuffle(claves)
n = round(len(claves) * 0.15)
if n == 0:
    sys.exit("Hay muy pocas imágenes distintas para repartir.")

for parte, elegidas in (("val", claves[:n]), ("test", claves[n:2 * n])):
    total = 0
    for clave in elegidas:
        for img in grupos[clave]:
            etiqueta = DATASET / "labels" / "train" / f"{img.stem}.txt"
            shutil.move(img, DATASET / "images" / parte / img.name)
            shutil.move(etiqueta, DATASET / "labels" / parte / etiqueta.name)
            total += 1
    print(f"{parte}: {total} imágenes movidas")
print("train:", len(list((DATASET / "images" / "train").glob("sb_*"))), "imágenes")
