import src.pln.rag.indice_vectorial as indice


class _VectorFalso(list):
    def tolist(self):
        return list(self)


class _EmbedderFalso:
    def encode(self, textos, normalize_embeddings=True):
        return _VectorFalso([_VectorFalso([0.0])])


class _ColeccionFalsa:
    def count(self):
        return 4

    def query(self, query_embeddings, n_results):
        return {
            "documents": [["fragmento cercano", "demasiado lejano", "otro cercano"]],
            "metadatas": [[
                {"plaga": "barrenador", "especie": "Diatraea grandiosella"},
                {"plaga": "barrenador", "especie": "Diatraea grandiosella"},
                {"plaga": "gusano_cogollero"},
            ]],
            "distances": [[0.20, 0.80, 0.21]],
        }


def test_recuperacion_rechaza_distancias_mayores_al_umbral(monkeypatch):
    monkeypatch.setattr(indice, "_recursos", lambda: (_ColeccionFalsa(), _EmbedderFalso()))

    resultado = indice.recuperar("consulta", plaga="barrenador")

    assert [fragmento["texto"] for fragmento in resultado] == ["fragmento cercano"]


def test_recuperacion_respeta_especie(monkeypatch):
    monkeypatch.setattr(indice, "_recursos", lambda: (_ColeccionFalsa(), _EmbedderFalso()))

    resultado = indice.recuperar(
        "Diatraea grandiosella", plaga="barrenador", especie="Diatraea grandiosella"
    )

    assert [fragmento["texto"] for fragmento in resultado] == ["fragmento cercano"]
