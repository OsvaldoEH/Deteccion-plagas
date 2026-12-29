"""Grabación temporal del micrófono.

Los WAV se guardan en una carpeta temporal y deben eliminarse después de
transcribirlos. No se trata de un historial de audio.
"""

from pathlib import Path
import time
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

    # Consultar el dispositivo antes de iniciar la grabación evita que
    # PortAudio se quede intentando abrir un dispositivo inexistente.  Esto
    # ocurre con frecuencia cuando Windows cambia entre los micrófonos
    # integrados, Bluetooth y HDMI.
    dispositivo = sd.default.device
    if isinstance(dispositivo, (tuple, list)):
        dispositivo = dispositivo[0]
    if dispositivo in (-1, None):
        dispositivo = None
    try:
        informacion = sd.query_devices(device=dispositivo, kind="input")
        if informacion.get("max_input_channels", 0) < 1:
            raise RuntimeError("Windows no tiene un micrófono de entrada disponible.")
        sd.check_input_settings(
            device=dispositivo,
            channels=1,
            samplerate=MUESTRA_AUDIO,
            dtype="float32",
        )
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(
            "No se pudo abrir el micrófono. Revisa que esté conectado y "
            "permitido para las aplicaciones de escritorio en Windows."
        ) from exc

    try:
        # No usar sd.wait() sin límite: algunos controladores de audio no
        # notifican el fin de la captura y dejan bloqueado el flujo para
        # siempre. La captura sigue siendo no bloqueante para el hilo de Qt.
        audio = sd.rec(
            int(segundos * MUESTRA_AUDIO),
            samplerate=MUESTRA_AUDIO,
            channels=1,
            dtype="float32",
            device=dispositivo,
            blocking=False,
        )
        flujo = sd.get_stream()
        limite = time.monotonic() + float(segundos) + 3.0
        while flujo.active:
            if time.monotonic() >= limite:
                sd.stop()
                raise TimeoutError(
                    "El micrófono no terminó de responder. Comprueba el "
                    "dispositivo de entrada y vuelve a intentarlo."
                )
            time.sleep(0.05)
        sd.wait()
    except TimeoutError:
        raise
    except Exception as exc:
        try:
            sd.stop()
        except Exception:
            pass
        detalle = str(exc).strip()
        mensaje = "No se pudo grabar desde el micrófono."
        if detalle:
            mensaje += f" Detalle: {detalle}"
        raise RuntimeError(mensaje) from exc

    sf.write(str(ruta), audio, MUESTRA_AUDIO)
    return ruta
