import pytest


def test_aumentaciones_moderadas():
    pytest.importorskip("albumentations")
    from src.vision.aumentaciones import crear_aumentaciones

    transformaciones = crear_aumentaciones("moderada")
    assert len(transformaciones) == 3


def test_aumentaciones_rechaza_nivel_desconocido():
    from src.vision.aumentaciones import crear_aumentaciones

    with pytest.raises((ValueError, ImportError)):
        crear_aumentaciones("desconocida")
