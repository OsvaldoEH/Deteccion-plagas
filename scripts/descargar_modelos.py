"""Descarga una sola vez los modelos para usar la aplicación sin internet.

Uso: python -m scripts.descargar_modelos
"""

from faster_whisper import download_model
from sentence_transformers import SentenceTransformer

from config.settings import DATA


def main() -> None:
    carpeta = DATA / "modelos"
    print("Descargando modelo de búsqueda...")
    SentenceTransformer("intfloat/multilingual-e5-small", device="cpu").save(str(carpeta / "e5-small"))
    print("Descargando modelo de voz...")
    #download_model("base", output_dir=str(carpeta / "whisper-base"))
    download_model("small", output_dir=str(carpeta / "whisper-small"))
    print(f"Listo. Modelos guardados en {carpeta}")


if __name__ == "__main__":
    main()
