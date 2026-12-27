from PIL import Image

from src.vision import validar_dataset


def _crear_estructura(raiz):
    for parte in ("train", "val", "test"):
        (raiz / "images" / parte).mkdir(parents=True)
        (raiz / "labels" / parte).mkdir(parents=True)


def test_validador_acepta_dataset_minimo(tmp_path, monkeypatch):
    _crear_estructura(tmp_path)
    for indice, parte in enumerate(("train", "val", "test")):
        imagen = tmp_path / "images" / parte / f"foto_{indice}.jpg"
        Image.new("RGB", (64, 64), "green").save(imagen)
        (tmp_path / "labels" / parte / f"foto_{indice}.txt").write_text(
            f"{indice} 0.5 0.5 0.2 0.2\n", encoding="utf-8"
        )
    monkeypatch.setattr(validar_dataset, "DATASET", tmp_path)

    errores, conteo = validar_dataset.validar()

    assert errores == []
    assert sum(conteo.values()) == 3


def test_validador_rechaza_caja_fuera_de_imagen(tmp_path, monkeypatch):
    _crear_estructura(tmp_path)
    for parte in ("train", "val", "test"):
        imagen = tmp_path / "images" / parte / "foto.jpg"
        Image.new("RGB", (64, 64), "green").save(imagen)
        clase = {"train": 0, "val": 1, "test": 2}[parte]
        (tmp_path / "labels" / parte / "foto.txt").write_text(
            f"{clase} 0.05 0.05 0.2 0.2\n", encoding="utf-8"
        )
    monkeypatch.setattr(validar_dataset, "DATASET", tmp_path)

    errores, _ = validar_dataset.validar()

    assert any("Caja fuera de la imagen" in error for error in errores)
