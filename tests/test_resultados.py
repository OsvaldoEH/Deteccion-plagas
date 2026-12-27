from src.integracion.resultados_yolo import formatear_conteos, resumir


def test_resumen():
    assert resumir([{"clase": "pulgon"}, {"clase": "pulgon"}]) == {"pulgon": 2}
    assert formatear_conteos({"pulgon": 2}) == "Detecciones actuales: pulgon: 2."
