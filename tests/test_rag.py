from src.pln.rag.fragmentar import fragmentar


def test_fragmentacion_con_solapamiento():
    partes = fragmentar("uno dos tres cuatro cinco seis", tamano=4, solape=1)
    assert partes == ["uno dos tres cuatro", "cuatro cinco seis"]


def test_fragmentacion_rechaza_parametros_invalidos():
    try:
        fragmentar("texto", tamano=2, solape=2)
    except ValueError:
        pass
    else:
        raise AssertionError("Se esperaba ValueError")
