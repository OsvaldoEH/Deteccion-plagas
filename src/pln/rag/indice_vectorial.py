"""Índice local en ChromaDB usando embeddings multilingües."""

import hashlib
from pathlib import Path
from typing import Any

from config.settings import DATA, INDICE_VECTORIAL, RAG_DISTANCIA_MAXIMA, RAG_MAX_FRAGMENTOS
from src.pln.preprocesamiento import normalizar

_COLECCION: Any = None
_EMBEDDER: Any = None
_TERMINOS_PRIORITARIOS = ("cogollero", "barrenador", "larva", "huevo", "tallo")


def _recursos():
    global _COLECCION, _EMBEDDER
    if _COLECCION is not None and _EMBEDDER is not None:
        return _COLECCION, _EMBEDDER
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise ImportError("Instala chromadb y sentence-transformers para usar el RAG.") from exc
    Path(INDICE_VECTORIAL).mkdir(parents=True, exist_ok=True)
    cliente = chromadb.PersistentClient(path=str(INDICE_VECTORIAL))
    _COLECCION = cliente.get_or_create_collection(name="plagas_maiz")
    local = DATA / "modelos" / "e5-small"
    modelo = str(local) if local.is_dir() else "intfloat/multilingual-e5-small"
    _EMBEDDER = SentenceTransformer(modelo, device="cpu")
    return _COLECCION, _EMBEDDER


def indexar(fragmentos):
    """Guarda embeddings y metadatos. Devuelve el número indexado."""

    fragmentos = list(fragmentos)
    if not fragmentos:
        return 0
    coleccion, embedder = _recursos()
    textos, metadatos, ids = [], [], []
    for indice, fragmento in enumerate(fragmentos):
        if isinstance(fragmento, dict):
            texto = fragmento["texto"]
            metadata = fragmento.get("metadatos", {})
        else:
            texto = fragmento.texto
            metadata = fragmento.metadatos
        textos.append(str(texto))
        metadatos.append({clave: str(valor) for clave, valor in metadata.items()})
        digest = hashlib.sha1(texto.encode("utf-8")).hexdigest()[:16]
        ids.append(f"fragmento_{indice}_{digest}")
    embeddings = embedder.encode([f"passage: {texto}" for texto in textos], normalize_embeddings=True).tolist()
    coleccion.upsert(ids=ids, documents=textos, metadatas=metadatos, embeddings=embeddings)
    return len(textos)


def limpiar_indice() -> None:
    """Elimina el contenido del índice, no los documentos fuente."""

    coleccion, _ = _recursos()
    ids = coleccion.get().get("ids", [])
    if ids:
        coleccion.delete(ids=ids)


def recuperar(
    pregunta: str,
    k: int = RAG_MAX_FRAGMENTOS,
    plaga: str | None = None,
    tema: str | None = None,
    especie: str | None = None,
):
    """Recupera documentos y metadatos ordenados por similitud."""

    if k <= 0:
        return []
    coleccion, embedder = _recursos()
    if coleccion.count() == 0:
        return []
    embedding = embedder.encode([f"query: {pregunta}"], normalize_embeddings=True).tolist()
    cantidad = min(max(k * 3, RAG_MAX_FRAGMENTOS), coleccion.count())
    resultado = coleccion.query(query_embeddings=embedding, n_results=cantidad)
    documentos = resultado.get("documents", [[]])[0]
    metadatos = resultado.get("metadatas", [[]])[0]
    distancias = resultado.get("distances", [[]])[0]
    candidatos = [
        {
            "texto": texto,
            "metadatos": metadata or {},
            "distancia": float(distancia) if distancia is not None else 1.0,
        }
        for texto, metadata, distancia in zip(documentos, metadatos, distancias)
        if distancia is None or float(distancia) <= RAG_DISTANCIA_MAXIMA
    ]
    if plaga:
        etiquetados = [item for item in candidatos if item["metadatos"].get("plaga")]
        coincidentes = [
            item for item in etiquetados
            if item["metadatos"].get("plaga") in {plaga, "general"}
        ]
        if etiquetados:
            candidatos = coincidentes
    if especie:
        especie_normalizada = normalizar(especie)
        candidatos = [
            item
            for item in candidatos
            if especie_normalizada in normalizar(str(item["metadatos"].get("especie", "")))
            or especie_normalizada in normalizar(item["texto"])
        ]
    if tema and candidatos:
        con_tema = [item for item in candidatos if item["metadatos"].get("tema")]
        coincidentes = [
            item for item in con_tema
            if item["metadatos"].get("tema") == tema
            or tema in str(item["metadatos"].get("tema", ""))
        ]
        if coincidentes:
            candidatos = coincidentes + [item for item in candidatos if item not in coincidentes]
    pregunta_normalizada = normalizar(pregunta)
    terminos = [termino for termino in pregunta_normalizada.split() if len(termino) > 3]
    candidatos.sort(
        key=lambda item: (
            -sum(
                termino in normalizar(item["texto"])
                for termino in _TERMINOS_PRIORITARIOS
                if termino in pregunta_normalizada
            ),
            -sum(termino in normalizar(item["texto"]) for termino in terminos),
            item["distancia"],
        )
    )
    return candidatos[:k]
