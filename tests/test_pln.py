from src.pln.entidades import extraer_entidades
from src.pln.intenciones import clasificar
from src.pln.preprocesamiento import normalizar
from src.aplicacion.caso_asistente import CasoAsistente


def test_normalizar():
    assert normalizar("  Pulgón   del maíz ") == "pulgon del maiz"


def test_entidad_cogollero():
    assert extraer_entidades("¿Qué es Spodoptera frugiperda?") == {"plaga": "gusano_cogollero"}


def test_entidad_cogollero_con_error_de_escritura():
    assert extraer_entidades("¿Qué es el gusano collojero?") == {"plaga": "gusano_cogollero"}


def test_intencion_por_respaldo():
    assert clasificar("¿Cuántos pulgones detectaste?") == "consulta_resultados"
    assert clasificar("¿Cómo prevengo el pulgón?") == "prevencion"


def test_pregunta_sin_contexto_no_inventa_una_respuesta():
    respuesta = CasoAsistente().responder_texto("No, no, no, no.")
    assert respuesta.intencion == "no_reconocida"
    assert "me falta información" in respuesta.texto


def test_saludo_no_se_rechaza_por_falta_de_contexto_agricola():
    respuesta = CasoAsistente().responder_texto("¡Hola!")
    assert respuesta.intencion == "saludo"
    assert respuesta.texto.startswith("Hola.")
