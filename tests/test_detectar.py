import pytest

from src.vision.detectar import detectar


cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")


class _Tensor:
    def __init__(self, valor):
        self.valor = valor

    def cpu(self):
        return self

    def tolist(self):
        return self.valor


class _Boxes:
    xyxy = _Tensor([[2, 3, 20, 25]])
    cls = _Tensor([1])
    conf = _Tensor([0.87])


class _Resultado:
    boxes = _Boxes()


class _Modelo:
    def __init__(self):
        self.llamada = None

    def predict(self, **kwargs):
        self.llamada = kwargs
        return [_Resultado()]


def test_detectar_devuelve_caja_conteo_imagen_y_cpu():
    modelo = _Modelo()
    imagen = numpy.zeros((32, 32, 3), dtype=numpy.uint8)

    resultado = detectar(imagen, confianza=0.4, iou=0.5, modelo=modelo)

    assert resultado.conteos == {"fall-armyworm-egg": 1}
    assert resultado.imagen_anotada is not None
    assert resultado.tiempo_inferencia_ms >= 0
    assert modelo.llamada["device"] == "cpu"
    assert modelo.llamada["conf"] == 0.4
    assert modelo.llamada["iou"] == 0.5


def test_detectar_rechaza_imagen_inexistente():
    with pytest.raises(FileNotFoundError):
        detectar("no-existe.jpg", modelo=_Modelo())


def test_detectar_sin_detecciones():
    class ResultadoVacio:
        class boxes:
            xyxy = _Tensor([])
            cls = _Tensor([])
            conf = _Tensor([])

    class ModeloVacio:
        def predict(self, **kwargs):
            return [ResultadoVacio()]

    resultado = detectar(numpy.zeros((16, 16, 3), dtype=numpy.uint8), modelo=ModeloVacio())
    assert resultado.detecciones == []
    assert resultado.conteos == {}
