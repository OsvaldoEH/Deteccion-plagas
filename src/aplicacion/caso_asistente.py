"""Orquestación del asistente de voz y texto."""

from pathlib import Path
from threading import Event

from config.settings import CORPUS
from src.aplicacion.estado_actual import EstadoActual
from src.integracion.esquemas import RespuestaAsistente
from src.pln.entidades import extraer_entidades
from src.pln.intenciones import clasificar
from src.pln.rag.generar_respuesta import responder
from src.pln.rag.recuperar import recuperar


class CasoAsistente:
    def __init__(self, estado: EstadoActual | None = None):
        self.estado = estado or EstadoActual()

    def responder_texto(self, pregunta: str) -> RespuestaAsistente:
        pregunta = str(pregunta).strip()
        if not pregunta:
            return RespuestaAsistente("Escribe o dime lo que quieras saber", intencion="no_reconocida")
        intencion = clasificar(pregunta)
        detecciones = self.estado.resultado
        if intencion in {"consulta_resultados", "detalle_deteccion"}:
            return responder(pregunta, [], detecciones=detecciones)
        try:
            fragmentos = recuperar(pregunta, k=4)
        except (ImportError, RuntimeError, OSError):
            fragmentos = []
        respuesta = responder(pregunta, fragmentos, detecciones=detecciones)
        respuesta.intencion = intencion
        return respuesta

    def escuchar_y_responder(self, segundos: int = 6) -> tuple[str, RespuestaAsistente]:
        from src.pln.voz.grabar import grabar
        from src.pln.voz.voz_a_texto import transcribir

        ruta = Path(grabar(segundos))
        pregunta = transcribir(ruta)
        respuesta = self.responder_texto(pregunta)
        return pregunta, respuesta

    def escuchar_hasta_detener(
        self, detener: Event
    ) -> tuple[str, RespuestaAsistente | None]:
        from src.pln.voz.grabar import grabar_hasta_detener
        from src.pln.voz.voz_a_texto import transcribir

        ruta = grabar_hasta_detener(detener)
        if ruta is None:
            return "", None
        pregunta = transcribir(Path(ruta)).strip()
        if not pregunta:
            return "", None
        respuesta = self.responder_texto(pregunta)
        return pregunta, respuesta

    def escuchar_continuamente(self, detener: Event, emitir) -> None:
        from src.pln.voz.grabar import grabar_frase
        from src.pln.voz.voz_a_texto import transcribir

        while not detener.is_set():
            ruta = grabar_frase(detener)
            if ruta is None:
                continue
            pregunta = transcribir(Path(ruta)).strip()
            if not pregunta:
                continue
            respuesta = self.responder_texto(pregunta)
            emitir((pregunta, respuesta))
