"""Importa Stem Borer como clase 6 (``barrenador``).

Uso:
    python -m scripts.importar_barrenador "ruta_del_dataset_stem_borer"

El ``data.yaml`` de origen debe identificar explícitamente una clase de stem
borer/barrenador. No se acepta un dataset de una sola clase sin nombres,
porque eso podría etiquetar una especie distinta como barrenador.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import CLASES, DATASET
from src.vision.catalogo_dataset import (
    NOMBRES_BARRENADOR,
    escribir_data_yaml,
    leer_nombres_yaml,
    normalizar_caja,
    normalizar_nombre,
)


CLASE = next(indice for indice, nombre in CLASES.items() if nombre == "barrenador")
PREFIJO = "sb"
PARTES = {"train": "train", "valid": "val", "test": "test"}
EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp"}


def importar(origen: str | Path, destino: str | Path | None = None) -> dict[str, int]:
    origen = Path(origen)
    destino = Path(destino) if destino else DATASET
    data_yaml = origen / "data.yaml"
    if not data_yaml.is_file():
        raise FileNotFoundError(f"No se encontró data.yaml dentro de {origen}")
    nombres = leer_nombres_yaml(data_yaml)
    ids_bar = {
        indice for indice, nombre in nombres.items()
        if normalizar_nombre(nombre) in {normalizar_nombre(valor) for valor in NOMBRES_BARRENADOR}
    }
    if not ids_bar:
        raise ValueError(
            "No se encontró una clase explícita de stem borer/barrenador en "
            f"{data_yaml}. Clases encontradas: {nombres}"
        )

    resumen: dict[str, int] = {}
    for parte, salida in PARTES.items():
        dir_img = destino / "images" / salida
        dir_lab = destino / "labels" / salida
        dir_img.mkdir(parents=True, exist_ok=True)
        dir_lab.mkdir(parents=True, exist_ok=True)
        for anterior in (*dir_img.glob(f"{PREFIJO}_*"), *dir_lab.glob(f"{PREFIJO}_*.txt")):
            if anterior.is_file():
                anterior.unlink()
        imagenes = cajas_total = 0
        origen_images = origen / parte / "images"
        origen_labels = origen / parte / "labels"
        if not origen_images.is_dir():
            resumen[salida] = 0
            continue
        for imagen in sorted(origen_images.glob("*")):
            if imagen.suffix.lower() not in EXTENSIONES:
                continue
            etiqueta = origen_labels / f"{imagen.stem}.txt"
            if not etiqueta.is_file():
                continue
            cajas = []
            for linea in etiqueta.read_text(encoding="utf-8").splitlines():
                if not linea.strip():
                    continue
                partes_linea = linea.split()
                if len(partes_linea) < 2:
                    continue
                try:
                    clase_origen = int(partes_linea[0])
                    caja = normalizar_caja([float(valor) for valor in partes_linea[1:]])
                except ValueError:
                    continue
                if clase_origen in ids_bar and caja is not None:
                    cajas.append(f"{CLASE} " + " ".join(f"{valor:.8f}" for valor in caja))
            if not cajas:
                continue
            shutil.copy2(imagen, dir_img / f"{PREFIJO}_{imagen.name}")
            (dir_lab / f"{PREFIJO}_{imagen.stem}.txt").write_text("\n".join(cajas), encoding="utf-8")
            imagenes += 1
            cajas_total += len(cajas)
        resumen[salida] = imagenes
        print(f"{salida}: {imagenes} imágenes, {cajas_total} barrenadores")

    escribir_data_yaml(destino / "data.yaml")
    print("Catálogo del proyecto:", CLASES)
    print(f"Configuración YOLO escrita en: {destino / 'data.yaml'}")
    return resumen


def main(argv: list[str] | None = None) -> int:
    argumentos = argv if argv is not None else sys.argv[1:]
    if len(argumentos) != 1:
        print(__doc__)
        return 2
    importar(argumentos[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
