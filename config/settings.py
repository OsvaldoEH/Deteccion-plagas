from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "dataset"
MODELOS = RAIZ / "models"
MODELO_YOLO = RAIZ / "models" / "yolo" / "best.pt"
MODELO_BASE_YOLO = "yolo26n.pt"
DATA = RAIZ / "data"
MODELO_INTENCIONES = DATA / "modelos" / "intenciones.joblib"
RESULTADOS = RAIZ / "resultados"
CORPUS = DATA / "documentos_propios"
INDICE_VECTORIAL = DATA / "indice_vectorial"
MODELO_LLM = DATA / "modelos" / "asistente.gguf"
RAG_DISTANCIA_MAXIMA = 0.33
RAG_MAX_FRAGMENTOS = 3
MUESTRA_AUDIO = 16000
TEMP_AUDIO = DATA / "tmp_audio"
CALIBRACION_MICROFONO = 0.4
UMBRAL_MINIMO_VOZ = 0.0012
FACTOR_RUIDO_MICROFONO = 3.0
BLOQUES_VOZ_CONSECUTIVOS = 2
CLASES = {
    0: "fall-armyworm",
    1: "fall-armyworm-egg",
    2: "fall-armyworm-frass",
    3: "fall-armyworm-larva",
    4: "fall-armyworm-larva-damage",
    5: "stem-borer-larvae",
}

UMBRALES = {
    "fall-armyworm": 0.05,
    "fall-armyworm-egg": 0.25,
    "fall-armyworm-frass": 0.25,
    "fall-armyworm-larva": 0.10,
    "fall-armyworm-larva-damage": 0.25,
    "stem-borer-larvae": 0.25,
}
NOMBRES_CLASES = {
    "fall-armyworm": "Gusano cogollero",
    "fall-armyworm-egg": "Huevo de gusano cogollero",
    "fall-armyworm-frass": "Excremento de gusano cogollero",
    "fall-armyworm-larva": "Larva de gusano cogollero",
    "fall-armyworm-larva-damage": "Daño por gusano cogollero",
    "stem-borer-larvae": "Larva de barrenador del tallo",
}


def preparar_directorios() -> None:
    """Crea las carpetas que la aplicación necesita al iniciar."""

    for carpeta in (
        DATA,
        MODELOS,
        MODELO_YOLO.parent,
        RESULTADOS,
        CORPUS,
        INDICE_VECTORIAL,
        TEMP_AUDIO,
    ):
        carpeta.mkdir(parents=True, exist_ok=True)
