"""Descarga URLs oficiales configuradas explícitamente en config/fuentes.yaml.

No realiza búsquedas abiertas ni guarda conversaciones.
"""

import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from config.settings import CORPUS
from src.pln.fuentes.cliente_http import descargar_documento


def urls_configuradas() -> list[dict]:
    try:
        import yaml
    except ImportError as exc:
        raise ImportError("Instala PyYAML para leer config/fuentes.yaml.") from exc
    ruta = Path(__file__).resolve().parent.parent / "config" / "fuentes.yaml"
    configuracion = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    fuentes = []
    for item in configuracion.get("urls", []):
        if isinstance(item, str):
            fuentes.append({"url": item})
        elif isinstance(item, dict) and item.get("url"):
            fuentes.append(dict(item))
    return fuentes


def _slug(valor: str) -> str:
    return "".join(caracter if caracter.isalnum() else "_" for caracter in valor.lower()).strip("_")


def _archivo_con_hash(carpeta: Path, digest: str) -> Path | None:
    """Encuentra un contenido ya guardado, aunque provenga de otra fuente."""

    for candidato in carpeta.glob(f"*_{digest}.*"):
        if candidato.is_file() and not candidato.name.endswith(".meta.json"):
            return candidato
    return None


def main(urls: list[dict | str] | None = None) -> int:
    CORPUS.mkdir(parents=True, exist_ok=True)
    urls = urls if urls is not None else urls_configuradas()
    carpeta = CORPUS / "oficiales"
    carpeta.mkdir(parents=True, exist_ok=True)
    fallos = 0
    descargados = 0
    for configuracion in urls:
        item = {"url": configuracion} if isinstance(configuracion, str) else configuracion
        url = item["url"]
        try:
            documento = descargar_documento(url)
        except Exception as exc:
            fallos += 1
            print(f"No se pudo descargar {url}: {exc}")
            continue
        contenido = documento["contenido"]
        datos = contenido if isinstance(contenido, bytes) else contenido.encode("utf-8")
        digest = hashlib.sha256(datos).hexdigest()[:16]
        destino = _archivo_con_hash(carpeta, digest)
        if destino is None:
            nombre = _slug(item.get("fuente", "fuente")) + "_" + digest
            destino = carpeta / f"{nombre}{documento['extension']}"
            if documento["extension"] == ".pdf":
                destino.write_bytes(contenido)
            else:
                destino.write_text(contenido, encoding="utf-8")
        else:
            print(f"Duplicado omitido: {url}")
        metadata = {**documento["metadatos"], **item, "archivo": str(destino)}
        metadata_path = Path(str(destino) + ".meta.json")
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Guardado: {destino}")
        descargados += 1
    if fallos:
        print(f"Descargas completadas: {descargados}; fallos: {fallos}")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
