"""Carga documentos locales con metadatos de trazabilidad."""

from html.parser import HTMLParser
import json
from pathlib import Path


TEMAS_PERMITIDOS = {
    "identificacion",
    "danos",
    "prevencion",
    "monitoreo",
    "control_cultural",
    "control_biologico",
    "control_quimico",
    "ciclo_vida",
}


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
            raise ImportError("Error: pypdf para cargar documentos PDF.") from exc
        documento = pymupdf.open(str(ruta))
        try:
            return "\n".join(pagina.get_text() for pagina in documento)
        finally:
            documento.close()


def _metadata_archivo(ruta: Path) -> dict:
    """Carga metadata descargada o infiere la plaga desde el nombre local."""

    metadata_path = Path(str(ruta) + ".meta.json")
    metadata = {}
    if metadata_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            metadata = {}
    nombre = ruta.stem.lower()
    plaga = metadata.get("plaga")
    if not plaga:
        if any(termino in nombre for termino in ("cogollero", "spodoptera", "armyworm")):
            plaga = "gusano_cogollero"
        elif "barrenador" in nombre or "borer" in nombre:
            plaga = "barrenador"
        else:
            plaga = "general"
    metadata.setdefault("archivo", str(ruta))
    metadata.setdefault("titulo", ruta.stem)
    metadata.setdefault("fuente", "documentos_propios")
    metadata.setdefault("region", "MX")
    metadata.setdefault("tipo", "local")
    metadata.setdefault("tema", "general")
    if metadata.get("tema") not in TEMAS_PERMITIDOS:
        metadata["tema"] = "identificacion"
    metadata["plaga"] = plaga
    return metadata


def cargar(carpeta):
    """Devuelve textos con metadatos."""

    directorio = Path(carpeta)
    if not directorio.exists():
        return []
    documentos = []
    for ruta in sorted(directorio.rglob("*")):
        if (
            not ruta.is_file()
            or ruta.name.startswith(".")
            or ruta.name.lower() == "readme.md"
            or ruta.name.endswith(".meta.json")
        ):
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
            metadatos = _metadata_archivo(ruta)
            primera_linea = texto.lstrip().splitlines()[0] if texto.lstrip().splitlines() else ""
            if primera_linea.startswith("URL:"):
                metadatos["url"] = primera_linea.removeprefix("URL:").strip()
            documentos.append({
                "texto": texto.strip(),
                "metadatos": metadatos,
            })
    return documentos
