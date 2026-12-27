from src.integracion.resultados_yolo import formatear_conteos, resumir


def test_resumen():
    assert resumir([{"clase": "gusano_excremento"}, {"clase": "gusano_excremento"}]) == {"gusano_excremento": 2}
    assert formatear_conteos({"gusano_excremento": 2}) == "Detecciones actuales: gusano_excremento: 2."
