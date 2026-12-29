"""Carga documentos locales con metadatos de trazabilidad."""

from html.parser import HTMLParser
from pathlib import Path


class _TextoHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.partes: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.partes.append(data.strip())


def _leer_html(ruta: Path) -> str:
    parser = _TextoHTML()
    parser.feed(ruta.read_text(encoding="utf-8", errors="ignore"))
    return " ".join(parser.partes)


def _leer_pdf(ruta: Path) -> str:
    try:
        from pypdf import PdfReader
        lector = PdfReader(str(ruta))
        return "\n".join(pagina.extract_text() or "" for pagina in lector.pages)
    except ImportError:
        try:
            import pymupdf
        except ImportError as exc:
            raise ImportError("Instala pypdf para cargar documentos PDF.") from exc
        documento = pymupdf.open(str(ruta))
        try:
            return "\n".join(pagina.get_text() for pagina in documento)
        finally:
            documento.close()


def cargar(carpeta):
    """Devuelve textos con metadatos."""

    directorio = Path(carpeta)
    if not directorio.exists():
        return []
    documentos = []
    for ruta in sorted(directorio.rglob("*")):
        if not ruta.is_file() or ruta.name.startswith(".") or ruta.name.lower() == "readme.md":
            continue
        extension = ruta.suffix.lower()
        if extension in {".txt", ".md"}:
            texto = ruta.read_text(encoding="utf-8", errors="ignore")
        elif extension in {".html", ".htm"}:
            texto = _leer_html(ruta)
        elif extension == ".pdf":
            texto = _leer_pdf(ruta)
        else:
            continue
        if texto.strip():
            metadatos = {
                "archivo": str(ruta),
                "titulo": ruta.stem,
                "fuente": "documentos_propios",
            }
            primera_linea = texto.lstrip().splitlines()[0] if texto.lstrip().splitlines() else ""
            if primera_linea.startswith("URL:"):
                metadatos["url"] = primera_linea.removeprefix("URL:").strip()
            documentos.append({
                "texto": texto.strip(),
                "metadatos": metadatos,
            })
    return documentos
