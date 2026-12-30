"""Transcripción local con faster-whisper en CPU."""

from pathlib import Path
from typing import Any

_MODELO: Any = None


def transcribir(ruta_audio: str | Path, modelo: Any | None = None) -> str:
    """Devuelve el texto en español."""

    global _MODELO
    if modelo is None:
        if _MODELO is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise ImportError("Instala faster-whisper para transcribir audio.") from exc
            _MODELO = WhisperModel("base", device="cpu", compute_type="int8")
        modelo = _MODELO
    try:
        segmentos, _ = modelo.transcribe(
            str(ruta_audio),
            language="es",
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 300},
            condition_on_previous_text=False,
        )
        return " ".join(segmento.text.strip() for segmento in segmentos).strip()
    finally:
        try:
            Path(ruta_audio).unlink(missing_ok=True)
        except OSError:
            pass
