"""Descarga URLs oficiales configuradas explícitamente en config/fuentes.yaml.

No realiza búsquedas abiertas ni guarda conversaciones.
"""

from datetime import date
from pathlib import Path

from config.settings import CORPUS
from src.pln.fuentes.cliente_http import descargar_texto


def urls_configuradas() -> list[str]:
    try:
        import yaml
    except ImportError as exc:
        raise ImportError("Instala PyYAML para leer config/fuentes.yaml.") from exc
    ruta = Path(__file__).resolve().parent.parent / "config" / "fuentes.yaml"
    configuracion = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    return list(configuracion.get("urls", []))


def main(urls: list[str] | None = None) -> int:
    CORPUS.mkdir(parents=True, exist_ok=True)
    urls = urls if urls is not None else urls_configuradas()
    for indice, url in enumerate(urls):
        documento = descargar_texto(url)
        destino = CORPUS / f"fuente_{date.today().isoformat()}_{indice}.txt"
        destino.write_text(f"URL: {url}\n\n{documento['texto']}", encoding="utf-8")
        print(f"Guardado: {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
