"""Indexa documentos locales en Chroma.

Uso: python scripts/indexar_fuentes.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from config.settings import CORPUS
from src.pln.rag.cargar_documentos import cargar
from src.pln.rag.fragmentar import fragmentar
from src.pln.rag.indice_vectorial import indexar, limpiar_indice


def main() -> int:
    documentos = cargar(CORPUS)
    fragmentos = []
    for documento in documentos:
        for numero, texto in enumerate(fragmentar(documento["texto"])):
            fragmentos.append({
                "texto": texto,
                "metadatos": {**documento["metadatos"], "fragmento": numero},
            })
    if not fragmentos:
        print("No hay documentos para indexar en data/documentos_propios/")
        return 0
    limpiar_indice()
    cantidad = indexar(fragmentos)
    print(f"Documentos: {len(documentos)}; fragmentos indexados: {cantidad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
