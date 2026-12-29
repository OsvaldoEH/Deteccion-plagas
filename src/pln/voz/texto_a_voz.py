"""Síntesis local con pyttsx3, en un proceso aparte para no bloquear la ventana."""

import subprocess
import sys

_PROCESO = None
_CODIGO = (
    "import sys, pyttsx3; m = pyttsx3.init(); "
    "m.say(sys.stdin.buffer.read().decode('utf-8')); m.runAndWait()"
)


def hablar(texto):
    """Lee la respuesta sin esperar a que termine."""

    global _PROCESO
    if not texto or not str(texto).strip():
        return
    detener()
    _PROCESO = subprocess.Popen([sys.executable, "-c", _CODIGO], stdin=subprocess.PIPE)
    _PROCESO.stdin.write(str(texto).encode("utf-8"))
    _PROCESO.stdin.close()


def detener():
    """Detiene la lectura."""

    if _PROCESO is not None and _PROCESO.poll() is None:
        _PROCESO.terminate()
