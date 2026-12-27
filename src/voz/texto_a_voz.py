"""Síntesis local con pyttsx3 y SAPI5 en Windows."""

from typing import Any

_MOTOR: Any = None


def _motor():
    global _MOTOR
    if _MOTOR is None:
        try:
            import pyttsx3
        except ImportError as exc:
            raise ImportError("Instala pyttsx3 para usar texto a voz.") from exc
        _MOTOR = pyttsx3.init()
    return _MOTOR


def hablar(texto):
    """Lee la respuesta."""

    if not texto or not str(texto).strip():
        return
    motor = _motor()
    motor.say(str(texto))
    motor.runAndWait()


def detener():
    """Detiene la lectura."""

    if _MOTOR is not None:
        _MOTOR.stop()
