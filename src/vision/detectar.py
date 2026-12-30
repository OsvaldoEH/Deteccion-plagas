"""Inferencia YOLO en CPU y conversión a contratos propios de la aplicación."""

from pathlib import Path
from time import perf_counter
from typing import Any

from config.settings import CLASES, NOMBRES_CLASES, UMBRALES
from src.integracion.esquemas import Deteccion, ResultadoAnalisis, validar
from src.rna.modelo import cargar_modelo


EXTENSIONES = {".jpg", ".jpeg", ".png", ".bmp"}

# Colores en formato RGB. Se mantienen estables para que cada clase conserve
# el mismo color entre fotogramas e imágenes guardadas.
COLORES_CLASE = {
    "fall-armyworm": (121, 85, 72),            # marrón
    "fall-armyworm-egg": (255, 193, 7),        # amarillo ámbar
    "fall-armyworm-frass": (255, 112, 67),     # naranja
    "fall-armyworm-larva": (0, 200, 83),       # verde
    "fall-armyworm-larva-damage": (244, 67, 54), # rojo
    "stem-borer-larvae": (41, 98, 255),        # azul
}


def color_de_clase(clase: str) -> tuple[int, int, int]:
    """Devuelve el color RGB asociado a una clase de detección."""

    return COLORES_CLASE.get(str(clase), (255, 255, 255))


def _lista(valor: Any) -> list:
    if hasattr(valor, "cpu"):
        valor = valor.cpu()
    if hasattr(valor, "tolist"):
        valor = valor.tolist()
    return list(valor)


def _validar_entrada(imagen: str | Path | Any) -> None:
    if isinstance(imagen, (str, Path)):
        ruta = Path(imagen)
        if not ruta.exists():
            raise FileNotFoundError(f"No existe la imagen o carpeta: {ruta}")
        if ruta.is_file():
            try:
                import cv2
                if cv2.imread(str(ruta)) is None:
                    raise ValueError(f"La imagen no se puede leer: {ruta}")
            except ImportError as exc:
                raise ImportError("Instala opencv-python para validar imágenes.") from exc
        elif not ruta.is_dir():
            raise ValueError(f"La entrada no es una imagen ni una carpeta: {ruta}")
        return
    if imagen is None:
        raise ValueError("La imagen no puede ser None")
    forma = getattr(imagen, "shape", None)
    if forma is not None and (len(forma) not in (2, 3) or any(int(valor) <= 0 for valor in forma)):
        raise ValueError("La imagen debe tener dimensiones válidas")


def _imagen_anotada(imagen: Any, detecciones: list[Deteccion]) -> Any | None:
    """Dibuja cajas con OpenCV cuando la entrada representa una sola imagen."""

    if isinstance(imagen, (str, Path)) and Path(imagen).is_dir():
        return None
    try:
        import cv2
    except ImportError:
        return None
    if isinstance(imagen, (str, Path)):
        salida = cv2.imread(str(imagen))
    elif hasattr(imagen, "copy"):
        salida = imagen.copy()
    else:
        salida = None
    if salida is None:
        return None
    for deteccion in detecciones:
        x1, y1, x2, y2 = (int(round(valor)) for valor in deteccion.caja())
        etiqueta = f"{NOMBRES_CLASES.get(deteccion.clase, deteccion.clase)} {deteccion.confianza:.2f}"
        color_rgb = color_de_clase(deteccion.clase)
        color_bgr = tuple(reversed(color_rgb))
        color_texto = (0, 0, 0) if sum(color_rgb) > 430 else (255, 255, 255)
        cv2.rectangle(salida, (x1, y1), (x2, y2), color_bgr, 2)
        (_, alto_texto), base_texto = cv2.getTextSize(
            etiqueta,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            1,
        )
        ancho_etiqueta = max(120, len(etiqueta) * 8)
        arriba = max(0, y1 - alto_texto - base_texto - 8)
        cv2.rectangle(salida, (x1, arriba), (x1 + ancho_etiqueta, y1), color_bgr, -1)
        cv2.putText(
            salida,
            etiqueta,
            (x1 + 2, max(alto_texto + 2, y1 - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            tuple(reversed(color_texto)),
            1,
            cv2.LINE_AA,
        )
    return salida


def detectar(imagen: str | Path | Any, confianza: float | None = None, iou: float = 0.45,
             modelo: Any | None = None) -> ResultadoAnalisis:
    """Devuelve cajas, clases, confianza, conteo e imagen anotada.

    La inferencia se fija deliberadamente en CPU para respetar el hardware
    objetivo del proyecto. Una entrada de carpeta debe procesarse con
    :func:`detectar_lote`, porque un único ``ResultadoAnalisis`` representa
    una sola imagen.
    """

    # Sin un valor explícito, cada clase usa su propio umbral.
    por_clase = confianza is None
    if por_clase:
        confianza = min(UMBRALES.values())
    try:
        confianza = float(confianza)
        iou = float(iou)
    except (TypeError, ValueError) as exc:
        raise ValueError("confianza e iou deben ser números entre 0 y 1") from exc
    if not 0 <= confianza <= 1 or not 0 <= iou <= 1:
        raise ValueError("confianza e iou deben estar entre 0 y 1")
    _validar_entrada(imagen)
    detector = modelo if modelo is not None else cargar_modelo()
    inicio = perf_counter()
    resultados = detector.predict(
        source=imagen,
        conf=confianza,
        iou=iou,
        device="cpu",
        verbose=False,
    )
    tiempo_inferencia_ms = (perf_counter() - inicio) * 1000
    if not isinstance(resultados, (list, tuple)):
        resultados = [resultados]
    detecciones: list[Deteccion] = []
    for resultado in resultados:
        cajas = getattr(resultado, "boxes", None)
        if cajas is None:
            continue
        xyxy = _lista(cajas.xyxy)
        clases = _lista(cajas.cls)
        confianzas = _lista(cajas.conf)
        for caja, clase_id, score in zip(xyxy, clases, confianzas):
            indice = int(clase_id)
            if indice not in CLASES:
                maximo = max(CLASES)
                raise ValueError(f"El modelo devolvió la clase {indice}, que no pertenece al catálogo 0..{maximo}")
            nombre = CLASES[indice]
            if por_clase and float(score) < UMBRALES[nombre]:
                continue
            detecciones.append(
                Deteccion(
                    clase_id=indice,
                    clase=nombre,
                    confianza=float(score),
                    x1=float(caja[0]),
                    y1=float(caja[1]),
                    x2=float(caja[2]),
                    y2=float(caja[3]),
                )
            )
    salida = ResultadoAnalisis(
        detecciones=detecciones,
        origen=str(imagen) if isinstance(imagen, (str, Path)) else "<imagen_en_memoria>",
        imagen_anotada=_imagen_anotada(imagen, detecciones),
        tiempo_inferencia_ms=tiempo_inferencia_ms,
        umbral_confianza=confianza,
    )
    if not validar(salida):
        raise ValueError("YOLO produjo una detección con valores inválidos")
    return salida


def detectar_lote(carpeta: str | Path, confianza: float | None = None, iou: float = 0.45,
                  modelo: Any | None = None) -> dict[str, ResultadoAnalisis]:
    """Procesa las imágenes directas de una carpeta y devuelve un resultado por archivo."""

    ruta = Path(carpeta)
    if not ruta.is_dir():
        raise NotADirectoryError(f"No existe la carpeta de imágenes: {ruta}")
    imagenes = sorted(p for p in ruta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONES)
    if not imagenes:
        raise ValueError(f"No hay imágenes compatibles en {ruta}")
    detector = modelo if modelo is not None else cargar_modelo()
    return {str(imagen): detectar(imagen, confianza, iou, modelo=detector) for imagen in imagenes}


def escribir_imagen_anotada(resultado: ResultadoAnalisis, ruta: str | Path) -> Path:
    """Escribe la imagen anotada y actualiza su ruta en el resultado."""

    if resultado.imagen_anotada is None:
        raise ValueError("El resultado no contiene una imagen anotada para guardar")
    try:
        import cv2
    except ImportError as exc:
        raise ImportError("Instala opencv-python para guardar imágenes procesadas.") from exc
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(destino), resultado.imagen_anotada):
        raise OSError(f"No se pudo guardar la imagen procesada en {destino}")
    resultado.ruta_procesada = str(destino)
    return destino