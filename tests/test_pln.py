from src.pln.entidades import extraer_entidades
from src.pln.intenciones import clasificar
from src.pln.preprocesamiento import normalizar


def test_normalizar():
    assert normalizar("  Pulgón   del maíz ") == "pulgon del maiz"


def test_entidad_cogollero():
    assert extraer_entidades("¿Qué es Spodoptera frugiperda?") == {"plaga": "gusano_cogollero"}


def test_intencion_por_respaldo():
    assert clasificar("¿Cuántos pulgones detectaste?") == "consulta_resultados"
    assert clasificar("¿Cómo prevengo el pulgón?") == "prevencion"
