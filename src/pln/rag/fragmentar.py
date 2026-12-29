"""Fragmentación por palabras con solapamiento."""


def fragmentar(texto, tamano=800, solape=100):
    """Devuelve fragmentos."""

    if tamano <= 0 or solape < 0 or solape >= tamano:
        raise ValueError("tamano debe ser positivo y solape debe ser menor que tamano")
    palabras = str(texto).split()
    resultado = []
    inicio = 0
    while inicio < len(palabras):
        fin = min(inicio + tamano, len(palabras))
        resultado.append(" ".join(palabras[inicio:fin]))
        if fin == len(palabras):
            break
        inicio = fin - solape
    return resultado
