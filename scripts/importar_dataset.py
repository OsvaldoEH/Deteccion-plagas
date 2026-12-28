"""Importa únicamente clases del catálogo del detector.

Uso:
    python -m scripts.importar_dataset "ruta_del_dataset_descomprimido" prefijo

El dataset de origen debe tener ``train/valid/test`` con ``images`` y
``labels`` y un ``data.yaml`` con las seis categorías de Fall-Armyworm. Se
conservan con IDs 0..5; Stem Borer se importa aparte como ID 6.
"""

from __future__ import annotations

import random
import shutil
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import CLASES, DATASET
from src.vision.catalogo_dataset import (
    MAPEO_ORIGEN,
    escribir_data_yaml,
    leer_nombres_yaml,
    normalizar_caja,
    normalizar_nombre,
)


FONDO = 0.10
PARTES = {"train": "train", "valid": "val", "test": "test"}
EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp"}


def importar(origen: str | Path, prefijo: str, destino: str | Path | None = None) -> dict[str, dict[int, int]]:
    origen = Path(origen)
    destino = Path(destino) if destino else DATASET
    prefijo = prefijo.rstrip("\\/_")
    if not prefijo:
        raise ValueError("El prefijo no puede estar vacío")
    if not (origen / "data.yaml").is_file():
        raise FileNotFoundError(f"No se encontró data.yaml dentro de {origen}")

    nombres = leer_nombres_yaml(origen / "data.yaml")
    if not nombres:
        raise ValueError(f"No se pudieron leer las clases de {origen / 'data.yaml'}")
    mapa_origen = {normalizar_nombre(nombre): clase for nombre, clase in MAPEO_ORIGEN.items()}
    clases_reconocidas = {
        indice: mapa_origen[normalizar_nombre(nombre)]
        for indice, nombre in nombres.items()
        if normalizar_nombre(nombre) in mapa_origen
    }
    excluidas = {indice: nombre for indice, nombre in nombres.items() if indice not in clases_reconocidas}
    if not clases_reconocidas:
        raise ValueError(
            "El dataset no contiene una clase reconocida. Clases encontradas: "
            + ", ".join(f"{indice}={nombre}" for indice, nombre in nombres.items())
        )
    if excluidas:
        print("Clases excluidas por no pertenecer al catálogo:", excluidas)

    random.seed(42)
    resumen: dict[str, dict[int, int]] = {}
    for parte, salida in PARTES.items():
        for carpeta in (destino / "images" / salida, destino / "labels" / salida):
            carpeta.mkdir(parents=True, exist_ok=True)
            for anterior in carpeta.glob(f"{prefijo}_*"):
                if anterior.is_file():
                    anterior.unlink()

        con, sin = [], []
        origen_images = origen / parte / "images"
        origen_labels = origen / parte / "labels"
        for imagen in sorted(origen_images.glob("*")):
            if imagen.suffix.lower() not in EXTENSIONES:
                continue
            etiqueta = origen_labels / f"{imagen.stem}.txt"
            if not etiqueta.is_file():
                continue
            cajas = []
            tiene_objetos = False
            for linea in etiqueta.read_text(encoding="utf-8").splitlines():
                if not linea.strip():
                    continue
                partes_linea = linea.split()
                if len(partes_linea) < 2:
                    continue
                try:
                    clase_origen = int(partes_linea[0])
                    valores = [float(valor) for valor in partes_linea[1:]]
                except ValueError:
                    continue
                tiene_objetos = True
                if clase_origen not in clases_reconocidas:
                    continue
                caja = normalizar_caja(valores)
                if caja is not None:
                    clase_destino = clases_reconocidas[clase_origen]
                    cajas.append(f"{clase_destino} " + " ".join(f"{valor:.8f}" for valor in caja))
            if cajas:
                con.append((imagen, cajas))
            elif not tiene_objetos:
                sin.append((imagen, cajas))

        elegidas = con + random.sample(sin, min(len(sin), int(len(con) * FONDO)))
        conteo = Counter()
        for imagen, cajas in elegidas:
            dir_img = destino / "images" / salida
            dir_lab = destino / "labels" / salida
            shutil.copy2(imagen, dir_img / f"{prefijo}_{imagen.name}")
            (dir_lab / f"{prefijo}_{imagen.stem}.txt").write_text("\n".join(cajas), encoding="utf-8")
            for caja in cajas:
                conteo[int(caja.split()[0])] += 1
        resumen[salida] = dict(sorted(conteo.items()))
        print(f"{salida}: {len(con)} con objetos, {len(elegidas) - len(con)} de fondo, clases={dict(sorted(conteo.items()))}")

    escribir_data_yaml(destino / "data.yaml")
    print(f"Configuración YOLO escrita en: {destino / 'data.yaml'}")
    print("Catálogo del proyecto:", CLASES)
    return resumen


def main(argv: list[str] | None = None) -> int:
    argumentos = argv if argv is not None else sys.argv[1:]
    if len(argumentos) != 2:
        print(__doc__)
        return 2
    importar(argumentos[0], argumentos[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
