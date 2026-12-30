from src.integracion.esquemas import Deteccion, ResultadoAnalisis
from src.pln.respuestas import responder_con_ficha


def _resultado(clase):
    return ResultadoAnalisis([Deteccion(0, clase, 0.9, 0, 0, 1, 1)])


def test_esta_plaga_usa_la_deteccion():
    r = responder_con_ficha("¿Cómo controlo esta plaga?", "control_manejo", _resultado("fall-armyworm"))
    assert "cogollero" in r.texto and "barrenador" not in r.texto


def test_la_plaga_nombrada_tiene_prioridad():
    r = responder_con_ficha("¿Cómo prevengo el barrenador?", "prevencion", _resultado("fall-armyworm"))
    assert "barrenador" in r.texto and "cogollero" not in r.texto


def test_sin_plaga_pregunta_cual():
    r = responder_con_ficha("¿Cómo la controlo?", "control_manejo", None)
    assert r.texto.startswith("¿De qué plaga")


def test_pregunta_general_lista_las_plagas():
    r = responder_con_ficha(
        "¿Qué tipo de plagas se pueden encontrar en el maíz?", "prevencion", _resultado("fall-armyworm")
    )
    assert "Barrenador" in r.texto and "Gusano cogollero" in r.texto


def test_pregunta_por_la_imagen_no_usa_la_lista():
    assert responder_con_ficha("¿Qué plagas detectaste?", "consulta_resultados", None) is None
