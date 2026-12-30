"""Respuestas breves y revisadas, según la plaga y la intención."""

import re
from functools import lru_cache

import yaml

from config.settings import RAIZ
from src.integracion.esquemas import RespuestaAsistente
from src.pln.catalogo_plagas import detectar_especie, detectar_plaga
from src.pln.preprocesamiento import normalizar

INTENCIONES = {
    "control_manejo",
    "prevencion",
    "danos_plaga",
    "informacion_plaga",
    "identificacion",
}
PREGUNTA_GENERAL = re.compile(r"\b(que|cuales)( son)?( (tipos?|clases?) de)?( las)? plagas\b")
SOBRE_IMAGEN = ("detect", "imagen", "foto", "aparece", "ves", "hay aqui")


@lru_cache
def _fichas() -> dict:
    ruta = RAIZ / "config" / "respuestas.yaml"
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def _plagas_detectadas(resultado) -> list[str]:
    plagas = []
    for clase in (resultado.conteos if resultado else {}):
        if clase.startswith("fall-armyworm"):
            plaga = "gusano_cogollero"
        elif clase.startswith("stem-borer"):
            plaga = "barrenador"
        else:
            continue
        if plaga not in plagas:
            plagas.append(plaga)
    return plagas


def responder_con_ficha(pregunta, intencion, resultado) -> RespuestaAsistente | None:
    """Devuelve None si la pregunta debe resolverse con la búsqueda normal."""

    limpio = normalizar(pregunta)
    if PREGUNTA_GENERAL.search(limpio) and not any(p in limpio.split() or (len(p) > 3 and p in limpio) for p in SOBRE_IMAGEN):
        return RespuestaAsistente(
            _fichas()["general"]["lista_plagas"].strip(), intencion="informacion_plaga"
        )
    intencion_ficha = "informacion_plaga" if intencion == "identificacion" else intencion
    if intencion_ficha not in INTENCIONES:
        return None
    nombrada = detectar_plaga(pregunta)
    if detectar_especie(pregunta):
        return None
    plagas = [nombrada] if nombrada else []
    if not plagas:
        return RespuestaAsistente(
            "¿De qué plaga quieres saber: gusano cogollero o barrenador del tallo?",
            intencion=intencion,
        )
    fichas = _fichas()
    partes, fuentes = [], []
    for plaga in plagas:
        ficha = fichas.get(plaga)
        if ficha is None:
            return None
        partes.append(f"Para el {ficha['nombre']}:\n{ficha[intencion_ficha].strip()}")
        fuentes.append({"titulo": ficha["fuente"]})
    return RespuestaAsistente("\n\n".join(partes), fuentes=fuentes, intencion=intencion)
