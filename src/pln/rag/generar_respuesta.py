"""Generación conservadora y fundamentada por fragmentos recuperados."""

import re
from pathlib import Path

from config.settings import MODELO_LLM, NOMBRES_CLASES
from src.integracion.esquemas import RespuestaAsistente
from src.integracion.resultados_yolo import formatear_conteos
from src.pln.intenciones import clasificar
from src.pln.preprocesamiento import normalizar

_LLM = None


def _quitar_urls(texto: str) -> str:
    return re.sub(r"https?://\S+", "", str(texto)).replace("  ", " ").strip()


def _resumen_fragmento(texto: str, limite: int = 420) -> str:
    limpio = _quitar_urls(" ".join(str(texto).split()))
    return limpio if len(limpio) <= limite else limpio[:limite].rsplit(" ", 1)[0] + "…"


def _generar_con_llm(pregunta: str, contexto: str) -> str | None:
    """Usa un GGUF local solo si está configurado y disponible."""

    global _LLM
    if not Path(MODELO_LLM).exists():
        return None
    try:
        from llama_cpp import Llama
    except ImportError:
        return None
    if _LLM is None:
        _LLM = Llama(model_path=str(MODELO_LLM), n_ctx=4096, n_threads=4, verbose=False)
    salida = _LLM.create_chat_completion(
        messages=[
            {
                "role": "system",
                "content": (
                    "Responde en español de México, de forma breve y natural. "
                    "Usa únicamente el CONTEXTO suministrado. Da una respuesta "
                    "directa y después como máximo cuatro acciones concretas. "
                    "No inventes dosis, productos, resultados, especies ni fuentes. "
                    "Si el contexto no responde la pregunta, di que no tienes "
                    "información suficiente y pide el dato que falta. No muestres URLs."
                ),
            },
            {"role": "user", "content": f"PREGUNTA:\n{pregunta}\n\nCONTEXTO:\n{contexto}"},
        ],
        temperature=0.1,
        max_tokens=300,
    )
    return _quitar_urls(salida["choices"][0]["message"]["content"])


def _respuesta_social(texto: str) -> str:
    """Distingue entre despedida, agradecimiento y saludo."""

    limpio = normalizar(texto)
    if re.search(r"\b(adios|bye|chao|chau|hasta (luego|pronto|manana)|nos vemos)\b", limpio):
        return "¡Hasta luego! Que te vaya bien con tu cultivo."
    if re.search(r"\b(gracias|agradezco)\b", limpio):
        return "¡De nada! Si tienes otra duda sobre las plagas del maíz, aquí estoy."
    return "Hola. Puedo ayudarte con las plagas del maíz o con la detección actual."


def responder(pregunta, fragmentos, detecciones=None):
    """Devuelve respuesta y fuentes."""

    intencion = clasificar(pregunta)
    conteos = detecciones.conteos if hasattr(detecciones, "conteos") else (detecciones or {})
    if intencion == "saludo":
        return RespuestaAsistente(_respuesta_social(pregunta), intencion=intencion)
    if intencion == "consulta_resultados":
        return RespuestaAsistente(formatear_conteos(conteos), intencion=intencion)
    if intencion == "detalle_deteccion" and getattr(detecciones, "detecciones", None):
        detalles = [
            f"{NOMBRES_CLASES.get(d.clase, d.clase)} con confianza {d.confianza:.2f}"
            for d in detecciones.detecciones
        ]
        return RespuestaAsistente("Detecciones actuales:\n• " + "\n• ".join(detalles), intencion=intencion)
    if not fragmentos:
        if intencion == "detalle_deteccion":
            return RespuestaAsistente("No hay una detección actual para consultar.", intencion=intencion)
        return RespuestaAsistente(
            "No tengo información suficiente en los documentos para responder con seguridad. "
            "Indica la plaga, el síntoma o la etapa del cultivo.",
            intencion=intencion,
        )

    fuentes = []
    partes = ["Encontré la siguiente información:"]
    vistos = set()
    contexto = []
    for fragmento in fragmentos[:3]:
        metadata = fragmento.get("metadatos", {}) if isinstance(fragmento, dict) else fragmento.metadatos
        texto = fragmento.get("texto", "") if isinstance(fragmento, dict) else fragmento.texto
        contexto.append(str(texto))
        partes.append(f"• {_resumen_fragmento(texto)}")
        clave = (metadata.get("titulo"), metadata.get("url"), metadata.get("archivo"))
        if clave not in vistos:
            fuentes.append(metadata)
            vistos.add(clave)
    if conteos:
        partes.append(formatear_conteos(conteos))
    respuesta_llm = _generar_con_llm(pregunta, "\n\n".join(contexto))
    return RespuestaAsistente(respuesta_llm or "\n".join(partes), fuentes=fuentes, intencion=intencion)
