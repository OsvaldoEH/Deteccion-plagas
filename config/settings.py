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
MUESTRA_AUDIO = 16000
TEMP_AUDIO = DATA / "tmp_audio"
CLASES = {
    0: "fall-armyworm",
    1: "fall-armyworm-egg",
    2: "fall-armyworm-frass",
    3: "fall-armyworm-larva",
    4: "fall-armyworm-larva-damage",
    5: "stem-borer-larvae",
}
NOMBRES_CLASES = {
    "fall-armyworm": "Fall Armyworm",
    "fall-armyworm-egg": "Huevo de Fall Armyworm",
    "fall-armyworm-frass": "Excremento de Fall Armyworm",
    "fall-armyworm-larva": "Larva de Fall Armyworm",
    "fall-armyworm-larva-damage": "Daño de Fall Armyworm",
    "stem-borer-larvae": "Barrenador del tallo",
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
