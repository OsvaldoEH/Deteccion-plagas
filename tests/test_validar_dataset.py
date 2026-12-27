from PIL import Image

from src.vision import validar_dataset


def _crear_estructura(raiz):
    (raiz / "data.yaml").write_text(
        "path: ./dataset\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "names:\n  0: gusano_huevo\n  1: gusano_excremento\n  2: gusano_larva\n"
        "  3: gusano_dano\n  4: maiz_sano\n  5: maiz_rayado\n  6: barrenador\n",
        encoding="utf-8",
    )
    for parte in ("train", "val", "test"):
        (raiz / "images" / parte).mkdir(parents=True)
        (raiz / "labels" / parte).mkdir(parents=True)


def test_validador_acepta_dataset_minimo(tmp_path, monkeypatch):
    _crear_estructura(tmp_path)
    for indice, parte in enumerate(("train", "val", "test")):
        imagen = tmp_path / "images" / parte / f"foto_{indice}.jpg"
        Image.new("RGB", (64, 64), "green").save(imagen)
        etiquetas = [f"{clase} {0.1 + clase * 0.1:.1f} 0.5 0.05 0.05" for clase in range(7)]
        (tmp_path / "labels" / parte / f"foto_{indice}.txt").write_text("\n".join(etiquetas), encoding="utf-8")
    monkeypatch.setattr(validar_dataset, "DATASET", tmp_path)

    errores, conteo = validar_dataset.validar()

    assert errores == []
    assert sum(conteo.values()) == 21


def test_validador_rechaza_caja_fuera_de_imagen(tmp_path, monkeypatch):
    _crear_estructura(tmp_path)
    for parte in ("train", "val", "test"):
        imagen = tmp_path / "images" / parte / "foto.jpg"
        Image.new("RGB", (64, 64), "green").save(imagen)
        clase = {"train": 0, "val": 1, "test": 2}[parte]
        etiquetas = [f"{otro} 0.5 0.5 0.05 0.05" for otro in range(1, 7)]
        etiquetas.append(f"{clase} 0.05 0.05 0.2 0.2")
        (tmp_path / "labels" / parte / "foto.txt").write_text(
            "\n".join(etiquetas), encoding="utf-8"
        )
    monkeypatch.setattr(validar_dataset, "DATASET", tmp_path)

    errores, _ = validar_dataset.validar()

    assert any("Caja fuera de la imagen" in error for error in errores)
