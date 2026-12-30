from src.pln.entidades import extraer_entidades
from src.pln.intenciones import clasificar
from src.pln.preprocesamiento import normalizar
from src.pln.rag.generar_respuesta import _quitar_urls
from src.aplicacion.caso_asistente import CasoAsistente


def test_normalizar():
    assert normalizar("  Pulgón   del maíz ") == "pulgon del maiz"


def test_entidad_cogollero():
    assert extraer_entidades("¿Qué es Spodoptera frugiperda?") == {"plaga": "gusano_cogollero"}


def test_entidad_cogollero_con_error_de_escritura():
    assert extraer_entidades("¿Qué es el gusano collojero?") == {"plaga": "gusano_cogollero"}


def test_entidad_barrenador_conserva_especie():
    assert extraer_entidades("¿Qué daños causa Diatraea grandiosella?") == {
        "plaga": "barrenador",
        "especie": "Diatraea grandiosella",
    }


def test_intencion_por_respaldo():
    assert clasificar("¿Cuántos pulgones detectaste?") == "consulta_resultados"
    assert clasificar("¿Cómo prevengo el pulgón?") == "prevencion"


def test_intenciones_de_manejo_especificas():
    assert clasificar("¿Cómo monitoreo el cultivo?") == "monitoreo"
    assert clasificar("¿Qué control biológico puedo usar?") == "control_biologico"
    assert clasificar("¿Qué insecticida y dosis uso?") == "control_quimico"


def test_pregunta_sin_contexto_no_inventa_una_respuesta():
    respuesta = CasoAsistente().responder_texto("No, no, no, no.")
    assert respuesta.intencion == "no_reconocida"
    assert "me falta información" in respuesta.texto


def test_saludo_no_se_rechaza_por_falta_de_contexto_agricola():
    respuesta = CasoAsistente().responder_texto("¡Hola!")
    assert respuesta.intencion == "saludo"
    assert respuesta.texto.startswith("Hola.")


def test_consulta_quimica_no_inventa_dosis():
    respuesta = CasoAsistente().responder_texto(
        "¿Qué insecticida y dosis uso para el gusano cogollero?"
    )
    assert "dosis" not in respuesta.texto.lower() or "no indico dosis" in respuesta.texto.lower()
    assert "etiqueta" in respuesta.texto.lower()


def test_consulta_de_imagen_sin_resultados_menciona_plagas():
    respuesta = CasoAsistente().responder_texto("¿Qué se observa en la imagen?")
    assert respuesta.intencion == "consulta_resultados"
    assert respuesta.texto == "No se detectaron plagas."


def test_consulta_de_detalle_sin_resultados_no_inventa_datos():
    respuesta = CasoAsistente().responder_texto("Muestra la detección")
    assert respuesta.intencion == "detalle_deteccion"
    assert "No hay una detección actual" in respuesta.texto


def test_respuestas_rag_no_muestran_urls():
    assert _quitar_urls("Consulta https://ejemplo.test/ficha.pdf para ampliar") == (
        "Consulta para ampliar"
    )
