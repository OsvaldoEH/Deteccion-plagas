"""Combina Fall Armyworm y Stem Borer en el dataset del proyecto.

Uso:
    python -m scripts.preparar_dataset "ruta/Fall-ArmyWorm" "ruta/Stem-Borer" --limpiar

El resultado tiene seis clases: las cinco del ``data.yaml`` de Fall Armyworm
(IDs 0..4) y ``stem-borer-larvae`` como ID 5. ``--limpiar`` elimina únicamente
archivos generados anteriormente con los prefijos ``fa_``, ``fa2_`` y ``sb_``.
"""

from __future__ import annotations

import argparse
import random
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import CLASES, DATASET
from src.vision.catalogo_dataset import (
    MAPEO_ORIGEN,
    NOMBRES_BARRENADOR,
    escribir_data_yaml,
    leer_nombres_yaml,
    normalizar_caja,
    normalizar_nombre,
)


PARTES = {"train": "train", "valid": "val", "test": "test"}
EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp"}
PREFIJOS_GENERADOS = ("fa_", "fa2_", "sb_")
NOMBRES_BARRENADOR_NORMALIZADOS = {normalizar_nombre(nombre) for nombre in NOMBRES_BARRENADOR}
CLASE_BARRENADOR = next(
    indice
    for indice, nombre in CLASES.items()
    if normalizar_nombre(nombre) in NOMBRES_BARRENADOR_NORMALIZADOS
)


def _pares(origen: Path, parte: str) -> list[tuple[Path, Path]]:
    """Devuelve imágenes con su etiqueta correspondiente."""

    carpeta = origen / parte / "images"
    etiquetas = origen / parte / "labels"
    if not carpeta.is_dir():
        return []
    pares = []
    for imagen in sorted(carpeta.glob("*")):
        if imagen.suffix.lower() not in EXTENSIONES:
            continue
        etiqueta = etiquetas / f"{imagen.stem}.txt"
        if etiqueta.is_file():
            pares.append((imagen, etiqueta))
    return pares


def _mapa_fall_armyworm(origen: Path) -> dict[int, int]:
    nombres = leer_nombres_yaml(origen / "data.yaml")
    if not nombres:
        raise ValueError(f"No se pudieron leer las clases de {origen / 'data.yaml'}")
    mapa = {}
    desconocidas = {}
    for indice, nombre in nombres.items():
        normalizado = normalizar_nombre(nombre)
        if normalizado not in MAPEO_ORIGEN:
            desconocidas[indice] = nombre
        else:
            mapa[indice] = MAPEO_ORIGEN[normalizado]
    if desconocidas or set(mapa.values()) != set(range(5)):
        detalle = ", ".join(f"{indice}={nombre}" for indice, nombre in nombres.items())
        raise ValueError(
            "El dataset Fall Armyworm debe contener exactamente sus cinco clases "
            f"(encontradas: {detalle}; no reconocidas: {desconocidas})"
        )
    return mapa


def _mapa_barrenador(origen: Path) -> dict[int, int]:
    nombres = leer_nombres_yaml(origen / "data.yaml")
    if not nombres:
        raise ValueError(f"No se pudieron leer las clases de {origen / 'data.yaml'}")
    ids = {
        indice
        for indice, nombre in nombres.items()
        if normalizar_nombre(nombre) in NOMBRES_BARRENADOR_NORMALIZADOS
    }
    if not ids or any(normalizar_nombre(nombre) not in NOMBRES_BARRENADOR_NORMALIZADOS for nombre in nombres.values()):
        raise ValueError(
            "El dataset Stem Borer debe identificar explícitamente la clase "
            f"stem-borer-larvae. Clases encontradas: {nombres}"
        )
    return {indice: CLASE_BARRENADOR for indice in ids}


def _leer_cajas(etiqueta: Path, mapa: dict[int, int]) -> tuple[list[str], Counter]:
    cajas: list[str] = []
    conteo: Counter = Counter()
    for numero, linea in enumerate(etiqueta.read_text(encoding="utf-8").splitlines(), 1):
        if not linea.strip():
            continue
        partes = linea.split()
        if len(partes) < 2:
            raise ValueError(f"Etiqueta inválida: {etiqueta}, línea {numero}")
        try:
            clase_origen = int(partes[0])
            valores = [float(valor) for valor in partes[1:]]
        except ValueError as exc:
            raise ValueError(f"Etiqueta inválida: {etiqueta}, línea {numero}") from exc
        if clase_origen not in mapa:
            raise ValueError(f"ID {clase_origen} no reconocido en {etiqueta}, línea {numero}")
        caja = normalizar_caja(valores)
        if caja is None:
            raise ValueError(f"Caja inválida en {etiqueta}, línea {numero}")
        clase = mapa[clase_origen]
        cajas.append(f"{clase} " + " ".join(f"{valor:.8f}" for valor in caja))
        conteo[clase] += 1
    return cajas, conteo


def _dividir_grupos(pares: list[tuple[Path, Path]]) -> dict[str, list[tuple[Path, Path]]]:
    """Divide un único train por grupos de imágenes aumentadas, evitando fugas."""

    grupos: dict[str, list[tuple[Path, Path]]] = defaultdict(list)
    for par in pares:
        grupos[par[0].name.split(".rf.", 1)[0]].append(par)
    claves = sorted(grupos)
    random.Random(42).shuffle(claves)
    cantidad_val = round(len(claves) * 0.15)
    cantidad_test = round(len(claves) * 0.15)
    test = claves[:cantidad_test]
    valid = claves[cantidad_test:cantidad_test + cantidad_val]
    train = claves[cantidad_test + cantidad_val:]
    por_clave = {clave: grupos[clave] for clave in grupos}
    return {
        "train": [par for clave in train for par in por_clave[clave]],
        "val": [par for clave in valid for par in por_clave[clave]],
        "test": [par for clave in test for par in por_clave[clave]],
    }


def _pares_barrenador(origen: Path) -> dict[str, list[tuple[Path, Path]]]:
    """Conserva splits existentes o crea val/test si el origen solo trae train."""

    directos = {}
    for parte, salida in PARTES.items():
        pares = _pares(origen, parte)
        if pares:
            directos[salida] = pares
    if directos.get("val") or directos.get("test"):
        return {salida: directos.get(salida, []) for salida in ("train", "val", "test")}
    return _dividir_grupos(directos.get("train", []))


def _limpiar(destino: Path) -> int:
    eliminados = 0
    for parte in ("train", "val", "test"):
        for carpeta in (destino / "images" / parte, destino / "labels" / parte):
            carpeta.mkdir(parents=True, exist_ok=True)
            for prefijo in PREFIJOS_GENERADOS:
                for archivo in carpeta.glob(f"{prefijo}*"):
                    if archivo.is_file():
                        archivo.unlink()
                        eliminados += 1
    return eliminados


def _hay_generados(destino: Path) -> bool:
    return any(
        archivo.is_file()
        for parte in ("train", "val", "test")
        for carpeta in (destino / "images" / parte, destino / "labels" / parte)
        for prefijo in PREFIJOS_GENERADOS
        for archivo in carpeta.glob(f"{prefijo}*")
    )


def _importar_pares(
    pares_por_parte: dict[str, list[tuple[Path, Path]]],
    mapa: dict[int, int],
    destino: Path,
    prefijo: str,
    conteo_total: Counter,
) -> None:
    for parte, pares in pares_por_parte.items():
        imagenes = etiquetas = 0
        for imagen, etiqueta in pares:
            cajas, conteo = _leer_cajas(etiqueta, mapa)
            if not cajas:
                continue
            (destino / "images" / parte).mkdir(parents=True, exist_ok=True)
            (destino / "labels" / parte).mkdir(parents=True, exist_ok=True)
            shutil.copy2(imagen, destino / "images" / parte / f"{prefijo}_{imagen.name}")
            (destino / "labels" / parte / f"{prefijo}_{imagen.stem}.txt").write_text(
                "\n".join(cajas), encoding="utf-8"
            )
            imagenes += 1
            etiquetas += sum(conteo.values())
            conteo_total.update(conteo)
        print(f"{prefijo} {parte}: {imagenes} imágenes, {etiquetas} cajas")


def preparar(
    fall_armyworm: str | Path,
    stem_borer: str | Path,
    destino: str | Path | None = None,
    limpiar: bool = False,
) -> dict[int, int]:
    destino = Path(destino) if destino else DATASET
    fall_armyworm = Path(fall_armyworm)
    stem_borer = Path(stem_borer)
    for origen in (fall_armyworm, stem_borer):
        if not (origen / "data.yaml").is_file():
            raise FileNotFoundError(f"No se encontró data.yaml dentro de {origen}")
    if limpiar:
        print(f"Archivos generados eliminados: {_limpiar(destino)}")
    elif _hay_generados(destino):
        raise ValueError("Ya existen archivos importados. Repite con --limpiar para reconstruirlos.")

    mapa_fall_armyworm = _mapa_fall_armyworm(fall_armyworm)
    mapa_stem_borer = _mapa_barrenador(stem_borer)
    pares_fall_armyworm = {
        salida: _pares(fall_armyworm, origen) for origen, salida in PARTES.items()
    }
    pares_stem_borer = _pares_barrenador(stem_borer)
    conteo = Counter()
    _importar_pares(pares_fall_armyworm, mapa_fall_armyworm, destino, "fa", conteo)
    _importar_pares(pares_stem_borer, mapa_stem_borer, destino, "sb", conteo)
    escribir_data_yaml(destino / "data.yaml")
    print("Clases:", CLASES)
    print("Cajas por clase:", dict(sorted(conteo.items())))
    print(f"Configuración escrita en: {destino / 'data.yaml'}")
    return dict(sorted(conteo.items()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fall_armyworm")
    parser.add_argument("stem_borer")
    parser.add_argument("--destino", default=str(DATASET))
    parser.add_argument("--limpiar", action="store_true")
    argumentos = parser.parse_args(argv)
    preparar(argumentos.fall_armyworm, argumentos.stem_borer, argumentos.destino, argumentos.limpiar)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
