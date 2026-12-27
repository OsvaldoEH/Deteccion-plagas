"""Grabación temporal del micrófono.

Los WAV se guardan en una carpeta temporal y deben eliminarse después de
transcribirlos. No se trata de un historial de audio.
"""

from pathlib import Path
from uuid import uuid4

from config.settings import MUESTRA_AUDIO, TEMP_AUDIO, preparar_directorios


def grabar(segundos=6):
    """Guarda el audio de la pregunta."""

    if segundos <= 0:
        raise ValueError("segundos debe ser mayor que cero")
    try:
        import sounddevice as sd
        import soundfile as sf
    except ImportError as exc:
        raise ImportError("Instala sounddevice y soundfile para grabar audio.") from exc

    preparar_directorios()
    ruta = Path(TEMP_AUDIO) / f"pregunta_{uuid4().hex}.wav"
    audio = sd.rec(int(segundos * MUESTRA_AUDIO), samplerate=MUESTRA_AUDIO, channels=1, dtype="float32")
    sd.wait()
    sf.write(str(ruta), audio, MUESTRA_AUDIO)
    return ruta
