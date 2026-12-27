"""Tipos mínimos para conectores de fuentes agrícolas."""

from typing import Protocol


class ConectorFuente(Protocol):
    nombre: str

    def buscar(self, consulta: str) -> list[dict]: ...
