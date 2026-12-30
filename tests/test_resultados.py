from src.integracion.resultados_yolo import formatear_conteos, resumir


def test_resumen():
    assert resumir([{"clase": "gusano_excremento"}, {"clase": "gusano_excremento"}]) == {"gusano_excremento": 2}
    assert formatear_conteos({"gusano_excremento": 2}) == "Detecciones actuales: gusano_excremento: 2."


def test_formatear_conteos_usa_nombres_en_espanol():
    assert formatear_conteos({"fall-armyworm": 1, "fall-armyworm-frass": 4}) == (
        "Detecciones actuales: Gusano cogollero: 1, Excremento de gusano cogollero: 4."
    )
