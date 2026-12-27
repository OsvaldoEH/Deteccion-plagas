"""Contratos de datos compartidos entre visión, PLN, RAG e interfaz."""

from dataclasses import asdict, dataclass, field
from math import isfinite
from typing import Any


@dataclass(frozen=True)
class Deteccion:
    clase_id: int
    clase: str
    confianza: float
    x1: float
    y1: float
    x2: float
    y2: float

    def caja(self) -> tuple[float, float, float, float]:
        return self.x1, self.y1, self.x2, self.y2


@dataclass
class ResultadoAnalisis:
    detecciones: list[Deteccion] = field(default_factory=list)
    origen: str | None = None
    imagen_anotada: Any | None = field(default=None, repr=False, compare=False)
    tiempo_inferencia_ms: float | None = None
    umbral_confianza: float | None = None
    ruta_procesada: str | None = None

    @property
    def conteos(self) -> dict[str, int]:
        conteos: dict[str, int] = {}
        for deteccion in self.detecciones:
            conteos[deteccion.clase] = conteos.get(deteccion.clase, 0) + 1
        return conteos

    def a_dict(self) -> dict[str, Any]:
        return {
            "origen": self.origen,
            "detecciones": [asdict(deteccion) for deteccion in self.detecciones],
            "conteos": self.conteos,
            "tiempo_inferencia_ms": self.tiempo_inferencia_ms,
            "umbral_confianza": self.umbral_confianza,
            "ruta_procesada": self.ruta_procesada,
        }


@dataclass(frozen=True)
class Fragmento:
    texto: str
    metadatos: dict[str, Any] = field(default_factory=dict)


@dataclass
class RespuestaAsistente:
    texto: str
    fuentes: list[dict[str, Any]] = field(default_factory=list)
    intencion: str | None = None

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)


def validar(datos: Any) -> bool:
    """Valida una instancia o diccionario de resultado de detección."""

    if isinstance(datos, ResultadoAnalisis):
        detecciones = datos.detecciones
    elif isinstance(datos, dict):
        detecciones = datos.get("detecciones", [])
    else:
        raise TypeError("El resultado debe ser ResultadoAnalisis o dict")

    for deteccion in detecciones:
        valores = asdict(deteccion) if isinstance(deteccion, Deteccion) else deteccion
        if not isinstance(valores, dict):
            return False
        try:
            confianza = float(valores["confianza"])
            coordenadas = [float(valores[limite]) for limite in ("x1", "y1", "x2", "y2")]
        except (KeyError, TypeError, ValueError):
            return False
        if not isfinite(confianza) or not 0 <= confianza <= 1:
            return False
        if not all(isfinite(valor) and valor >= 0 for valor in coordenadas):
            return False
        x1, y1, x2, y2 = coordenadas
        if x2 <= x1 or y2 <= y1:
            return False
    return True
