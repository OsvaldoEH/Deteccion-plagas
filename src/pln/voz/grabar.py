"""Grabación temporal del micrófono.

Los WAV se guardan en una carpeta temporal y deben eliminarse después de
transcribirlos. No se trata de un historial de audio.
"""

from pathlib import Path
from threading import Event
import time
from uuid import uuid4

from config.settings import (
    BLOQUES_VOZ_CONSECUTIVOS,
    CALIBRACION_MICROFONO,
    FACTOR_RUIDO_MICROFONO,
    MUESTRA_AUDIO,
    TEMP_AUDIO,
    UMBRAL_MINIMO_VOZ,
    preparar_directorios,
)


def _cargar_audio():
    try:
        import sounddevice as sd
        import soundfile as sf
    except ImportError as exc:
        raise ImportError("Instala sounddevice y soundfile para grabar audio.") from exc
    return sd, sf


def _obtener_dispositivo(sd):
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
    return dispositivo


def _nueva_ruta():
    preparar_directorios()
    return Path(TEMP_AUDIO) / f"pregunta_{uuid4().hex}.wav"


def grabar_frase(
    detener: Event,
    maximo_segundos: int = 30,
    silencio_final: float = 1.5 
) -> Path | None:
    """Captura una frase y termina cuando detecta silencio después de hablar."""

    sd, sf = _cargar_audio()
    dispositivo = _obtener_dispositivo(sd)
    ruta = _nueva_ruta()
    bloques = []
    estado = {"inicio_habla": None, "ultimo_sonido": None}
    niveles_ruido = []
    bloques_sonido = 0
    umbral_sonido = 0.03
    import numpy as np

    def recibir(indata, _frames, _tiempo, _estado):
        nonlocal bloques_sonido, umbral_sonido
        bloque = indata.copy()
        bloques.append(bloque)
        nivel = float(np.sqrt(np.mean(np.square(bloque))))
        ahora = time.monotonic()
        if ahora - inicio < CALIBRACION_MICROFONO:
            niveles_ruido.append(nivel)
            return
        if umbral_sonido is None:
            ruido = float(np.median(niveles_ruido)) if niveles_ruido else 0.0
            umbral_sonido = max(UMBRAL_MINIMO_VOZ, ruido * FACTOR_RUIDO_MICROFONO)
        if nivel >= umbral_sonido:
            bloques_sonido += 1
            if bloques_sonido >= BLOQUES_VOZ_CONSECUTIVOS:
                if estado["inicio_habla"] is None:
                    estado["inicio_habla"] = ahora
                estado["ultimo_sonido"] = ahora
        else:
            bloques_sonido = 0

    inicio = time.monotonic()
    try:
        with sd.InputStream(
            samplerate=MUESTRA_AUDIO,
            channels=1,
            dtype="float32",
            device=dispositivo,
            callback=recibir,
        ):
            while not detener.wait(0.05):
                ahora = time.monotonic()
                ultimo_sonido = estado["ultimo_sonido"]
                if (
                    estado["inicio_habla"] is not None
                    and ultimo_sonido is not None
                    and ahora - ultimo_sonido >= silencio_final
                ):
                    break
                if ahora - inicio >= maximo_segundos:
                    break
    except Exception as exc:
        detalle = str(exc).strip()
        mensaje = "No se pudo grabar desde el micrófono."
        if detalle:
            mensaje += f" Detalle: {detalle}"
        raise RuntimeError(mensaje) from exc

    if estado["inicio_habla"] is None or not bloques:
        return None
    audio = np.concatenate(bloques, axis=0)
    sf.write(str(ruta), audio, MUESTRA_AUDIO)
    return ruta


def grabar(segundos=6):
    """Guarda el audio de la pregunta."""

    if segundos <= 0:
        raise ValueError("segundos debe ser mayor que cero")
    sd, sf = _cargar_audio()
    ruta = _nueva_ruta()

    # Consultar el dispositivo antes de iniciar la grabación evita que
    # PortAudio se quede intentando abrir un dispositivo inexistente.  Esto
    # ocurre con frecuencia cuando Windows cambia entre los micrófonos
    # integrados, Bluetooth y HDMI.
    dispositivo = _obtener_dispositivo(sd)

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


def grabar_hasta_detener(detener: Event, maximo_segundos: int = 300) -> Path | None:
    """Graba mientras ``detener`` no esté activado por la interfaz."""

    sd, sf = _cargar_audio()
    dispositivo = _obtener_dispositivo(sd)
    ruta = _nueva_ruta()
    bloques = []

    def recibir(indata, _frames, _tiempo, _estado):
        bloques.append(indata.copy())

    try:
        with sd.InputStream(
            samplerate=MUESTRA_AUDIO,
            channels=1,
            dtype="float32",
            device=dispositivo,
            callback=recibir,
        ):
            inicio = time.monotonic()
            while not detener.wait(0.1):
                if time.monotonic() - inicio >= maximo_segundos:
                    raise TimeoutError(
                        "La escucha alcanzó el límite de cinco minutos."
                    )
    except TimeoutError:
        raise
    except Exception as exc:
        detalle = str(exc).strip()
        mensaje = "No se pudo grabar desde el micrófono."
        if detalle:
            mensaje += f" Detalle: {detalle}"
        raise RuntimeError(mensaje) from exc

    if not bloques:
        return None

    import numpy as np

    audio = np.concatenate(bloques, axis=0)
    sf.write(str(ruta), audio, MUESTRA_AUDIO)
    return ruta
