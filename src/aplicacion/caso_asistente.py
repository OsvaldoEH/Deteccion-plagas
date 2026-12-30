"""Orquestación del asistente de voz y texto."""

from pathlib import Path
from threading import Event

from config.settings import CORPUS
from src.aplicacion.estado_actual import EstadoActual
from src.integracion.esquemas import RespuestaAsistente
from src.pln.entidades import extraer_entidades
from src.pln.intenciones import clasificar
from src.pln.preprocesamiento import normalizar
from src.pln.rag.generar_respuesta import responder
from src.pln.rag.recuperar import recuperar
from src.pln.respuestas import responder_con_ficha


_MENSAJE_SIN_INFORMACION = (
    "No puedo responder esa pregunta porque me falta información relacionada "
    "con el cultivo o las plagas. Pregunta sobre la detección, los síntomas, "
    "el control o la prevención."
)
_TERMINOS_AGRICOLAS = (
    "plaga",
    "cultivo",
    "maiz",
    "gusano",
    "cogollero",
    "barrenador",
    "pulgon",
    "afido",
    "larva",
    "huevo",
    "insecto",
    "planta",
    "hoja",
    "sintoma",
    "detect",
    "deteccion",
    "imagen",
    "foto",
    "resultado",
    "control",
    "manejo",
    "prevencion",
    "prevenir",
    "dano",
    "monitoreo",
    "monitorear",
    "muestreo",
    "biologico",
    "insecticida",
    "plaguicida",
    "fumigar",
    "ciclo de vida",
    "diatraea",
    "spodoptera",
)


def _tiene_contexto_agricola(pregunta: str) -> bool:
    limpio = normalizar(pregunta)
    return bool(extraer_entidades(limpio)) or any(
        termino in limpio for termino in _TERMINOS_AGRICOLAS
    )


class CasoAsistente:
    def __init__(self, estado: EstadoActual | None = None):
        self.estado = estado or EstadoActual()

    def responder_texto(self, pregunta: str) -> RespuestaAsistente:
        pregunta = str(pregunta).strip()
        if not pregunta:
            return RespuestaAsistente("Escribe o dime lo que quieras saber", intencion="no_reconocida")
        intencion = clasificar(pregunta)
        if intencion == "saludo":
            return responder(pregunta, [], detecciones=self.estado.resultado)
        if not _tiene_contexto_agricola(pregunta):
            return RespuestaAsistente(_MENSAJE_SIN_INFORMACION, intencion="no_reconocida")
        if intencion == "no_reconocida":
            return RespuestaAsistente(_MENSAJE_SIN_INFORMACION, intencion=intencion)
        detecciones = self.estado.resultado
        if intencion == "control_quimico":
            return RespuestaAsistente(
                "Puedo orientarte sobre prevención, monitoreo y control biológico, "
                "pero no indico dosis de insecticidas. Consulta la etiqueta vigente "
                "y a un técnico local para elegir un producto autorizado.",
                intencion=intencion,
            )
        ficha = responder_con_ficha(pregunta, intencion, detecciones)
        if ficha is not None:
            return ficha
        if intencion in {"consulta_resultados", "detalle_deteccion"}:
            return responder(pregunta, [], detecciones=detecciones)
        try:
            entidad = extraer_entidades(pregunta)
            fragmentos = recuperar(
                pregunta,
                plaga=entidad.get("plaga"),
                tema=intencion,
                especie=entidad.get("especie"),
            )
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
