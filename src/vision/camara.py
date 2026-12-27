"""Captura de cámara con OpenCV."""


def abrir_camara(indice=0):
    """Abre la cámara y entrega fotogramas."""

    try:
        import cv2
    except ImportError as exc:
        raise ImportError("Instala opencv-python para usar la cámara.") from exc
    captura = cv2.VideoCapture(indice)
    if not captura.isOpened():
        captura.release()
        raise RuntimeError(f"No se pudo abrir la cámara {indice}")
    return captura


def leer_fotograma(captura):
    """Lee un fotograma y devuelve ``None`` cuando la cámara termina."""

    correcto, fotograma = captura.read()
    return fotograma if correcto else None


def cerrar_camara(captura) -> None:
    if captura is not None:
        captura.release()
