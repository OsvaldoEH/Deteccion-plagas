from src.integracion.esquemas import Deteccion, ResultadoAnalisis, validar


def test_resultado_y_validacion():
    resultado = ResultadoAnalisis([
        Deteccion(0, "gusano_cogollero", 0.9, 1, 2, 20, 30),
        Deteccion(0, "gusano_cogollero", 0.8, 5, 6, 25, 35),
    ])
    assert validar(resultado)
    assert resultado.conteos == {"gusano_cogollero": 2}


def test_rechaza_caja_invertida():
    resultado = ResultadoAnalisis([
        Deteccion(0, "gusano_cogollero", 0.9, 20, 2, 1, 30),
    ])
    assert not validar(resultado)
