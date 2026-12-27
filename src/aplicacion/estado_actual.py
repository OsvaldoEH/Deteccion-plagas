"""Estado efímero de la detección actual."""

from src.integracion.esquemas import ResultadoAnalisis


class EstadoActual:
    def __init__(self):
        self.resultado: ResultadoAnalisis | None = None

    def actualizar(self, resultado: ResultadoAnalisis) -> None:
        self.resultado = resultado

    def limpiar(self) -> None:
        self.resultado = None

    def conteos(self) -> dict[str, int]:
        return self.resultado.conteos if self.resultado else {}
