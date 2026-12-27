from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "dataset"
MODELOS = RAIZ / "models"
MODELO_YOLO = RAIZ / "models" / "yolo" / "best.pt"
MODELO_BASE_YOLO = "yolo26n.pt"
DATA = RAIZ / "data"
MODELO_INTENCIONES = DATA / "modelos" / "intenciones.joblib"
DATABASE = DATA / "historial.sqlite3"
RESULTADOS = RAIZ / "resultados"
CORPUS = DATA / "documentos_propios"
INDICE_VECTORIAL = DATA / "indice_vectorial"
MODELO_LLM = DATA / "modelos" / "asistente.gguf"
MUESTRA_AUDIO = 16000
TEMP_AUDIO = DATA / "tmp_audio"
CLASES = {
    0: "gusano_huevo",
    1: "gusano_excremento",
    2: "gusano_larva",
    3: "gusano_dano",
    4: "maiz_sano",
    5: "maiz_rayado",
}
NOMBRES_CLASES = {
    "gusano_huevo": "Huevo de gusano cogollero",
    "gusano_excremento": "Excremento de gusano cogollero",
    "gusano_larva": "Larva de gusano cogollero",
    "gusano_dano": "Daño causado por larva",
    "maiz_sano": "Maíz sano",
    "maiz_rayado": "Maíz con enfermedad de rayado",
}
GRUPOS = {"Gusano cogollero": [0, 1, 2, 3], "Maíz": [4, 5]}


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
        DATABASE.parent,
    ):
        carpeta.mkdir(parents=True, exist_ok=True)
