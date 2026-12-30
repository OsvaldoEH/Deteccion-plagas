"""Clasificador de intenciones con respaldo determinista."""

import csv
from pathlib import Path
from typing import Any

from config.settings import MODELO_INTENCIONES
from src.pln.preprocesamiento import normalizar

_MODELO: Any = None


def _reglas(texto: str) -> str:
    limpio = normalizar(texto)
    if any(palabra in limpio for palabra in ("hola", "buenos dias", "buenas tardes", "gracias", "adios")):
        return "saludo"
    if any(palabra in limpio for palabra in ("monitoreo", "monitorear", "muestreo", "revisar plantas", "vigilar")):
        return "monitoreo"
    if any(palabra in limpio for palabra in ("biologico", "parasitoide", "beauveria", "trichogramma", "control natural")):
        return "control_biologico"
    if any(palabra in limpio for palabra in ("cultural", "rastrojo", "rotacion", "maleza", "residuo de cosecha")):
        return "control_cultural"
    if any(palabra in limpio for palabra in ("insecticida", "plaguicida", "producto quimico", "dosis", "fumigar")):
        return "control_quimico"
    if any(palabra in limpio for palabra in ("ciclo de vida", "etapa de vida", "adulto", "pupa")):
        return "ciclo_vida"
    if any(palabra in limpio for palabra in ("confianza", "donde esta", "ubicacion", "muestra el resultado")):
        return "detalle_deteccion"
    if any(
        palabra in limpio
        for palabra in (
            "cuantos",
            "cuantas",
            "conteo",
            "detectaste",
            "que se detecto",
            "que se observa",
            "que se ve en la imagen",
            "que aparece en la foto",
            "resultado",
            "imagen",
            "foto",
        )
    ):
        return "consulta_resultados"
    if any(palabra in limpio for palabra in ("prevengo", "prevenir", "evitar", "prevencion")):
        return "prevencion"
    if any(palabra in limpio for palabra in ("manejo", "control", "tratar")):
        return "control_manejo"
    if any(palabra in limpio for palabra in ("dano", "danos", "afecta", "perjudica")):
        return "danos_plaga"
    if any(palabra in limpio for palabra in ("fuente", "referencia", "de donde")):
        return "fuentes"
    if any(palabra in limpio for palabra in ("que es", "informacion", "describe", "caracteristicas", "identifica")):
        return "identificacion"
    return "no_reconocida"


def entrenar_clasificador(ruta_csv, ruta_salida=MODELO_INTENCIONES):
    """Entrena y guarda el modelo."""

    try:
        from joblib import dump
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import FeatureUnion, Pipeline
    except ImportError as exc:
        raise ImportError("Instala scikit-learn y joblib para entrenar intenciones.") from exc

    preguntas, etiquetas = [], []
    with Path(ruta_csv).open("r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        for fila in lector:
            pregunta = fila.get("pregunta", "").strip()
            intencion = fila.get("intencion", "").strip()
            if pregunta and intencion:
                preguntas.append(pregunta)
                etiquetas.append(intencion)
    if len(set(etiquetas)) < 2:
        raise ValueError("Se necesitan al menos dos intenciones para entrenar")

    caracteristicas = FeatureUnion([
        ("palabras", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
        ("caracteres", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)),
    ])
    modelo = Pipeline([
        ("tfidf", caracteristicas),
        ("clasificador", LogisticRegression(max_iter=2000, class_weight="balanced")),
    ])
    modelo.fit(preguntas, etiquetas)
    salida = Path(ruta_salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    dump(modelo, salida)
    global _MODELO
    _MODELO = modelo
    return modelo


def clasificar(texto):
    """Devuelve la intención."""

    global _MODELO
    if not str(texto).strip():
        return "no_reconocida"
    regla = _reglas(texto)
    if regla != "no_reconocida":
        return regla
    if _MODELO is None and Path(MODELO_INTENCIONES).exists():
        try:
            from joblib import load
            _MODELO = load(MODELO_INTENCIONES)
        except Exception:
            _MODELO = None
    if _MODELO is None:
        return _reglas(texto)
    return str(_MODELO.predict([str(texto)])[0])


def clasificar_detallado(texto):
    """Devuelve intención y confianza cuando el modelo la proporciona."""

    intencion = clasificar(texto)
    confianza = None
    if _MODELO is not None and hasattr(_MODELO, "predict_proba"):
        probabilidades = _MODELO.predict_proba([str(texto)])[0]
        confianza = float(max(probabilidades))
    return {"intencion": intencion, "confianza": confianza}
