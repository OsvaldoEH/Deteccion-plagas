import pytest

from src.vision.modelo import cargar_modelo


def test_falla_con_mensaje_claro_si_falta_modelo(tmp_path):
    with pytest.raises(FileNotFoundError, match="No existe el modelo YOLO"):
        cargar_modelo(tmp_path / "best.pt")
