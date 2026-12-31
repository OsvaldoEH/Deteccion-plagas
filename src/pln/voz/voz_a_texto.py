"""Transcripción local con faster-whisper en CPU."""

from pathlib import Path
from threading import Lock, Thread
from typing import Any

from config.settings import DATA

_MODELO: Any = None
_MODELO_LOCK = Lock()


def cargar_modelo() -> Any:
    """Carga Whisper una sola vez, aunque se solicite desde varios hilos."""

    global _MODELO
    if _MODELO is not None:
        return _MODELO
    with _MODELO_LOCK:
        if _MODELO is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise ImportError("Instala faster-whisper para transcribir audio.") from exc
            local = DATA / "modelos" / "whisper-small"
            modelo_voz = str(local) if local.is_dir() else "small"
            #local = DATA / "modelos" / "whisper-base"
            #modelo_voz = str(local) if local.is_dir() else "base"
            _MODELO = WhisperModel(modelo_voz, device="cpu", compute_type="int8")
    return _MODELO


def precargar_modelo() -> None:
    """Prepara el modelo sin bloquear la interfaz de usuario."""

    cargar_modelo()


def iniciar_precarga() -> Thread:
    """Inicia la carga de Whisper en segundo plano al abrir la aplicación."""

    def cargar_en_segundo_plano():
        try:
            precargar_modelo()
        except Exception:
            # Si la descarga falla, la consulta por micrófono mostrará el
            # error real cuando el usuario la solicite.
            pass

    hilo = Thread(target=cargar_en_segundo_plano, name="carga-modelo-voz", daemon=True)
    hilo.start()
    return hilo


def transcribir(ruta_audio: str | Path, modelo: Any | None = None) -> str:
    """Devuelve el texto en español."""

    if modelo is None:
        modelo = cargar_modelo()
    try:
        segmentos, _ = modelo.transcribe(
            str(ruta_audio),
            language="es",
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 150},
            condition_on_previous_text=False,
            no_speech_threshold=0.75,
        )
        return " ".join(segmento.text.strip() for segmento in segmentos).strip()
    finally:
        try:
            Path(ruta_audio).unlink(missing_ok=True)
        except OSError:
            pass
