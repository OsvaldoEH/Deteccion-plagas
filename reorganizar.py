"""Reorganiza el proyecto en RNA, visión por computadora y PLN.

Coloca este archivo en la raíz del proyecto y ejecuta: python reorganizar.py
"""
import re
import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SRC = RAIZ / "src"
RNA = ["modelo", "entrenar", "evaluar", "busqueda_hiperparametros", "resumen_modelo"]
MOVER = {f"src/vision/{n}.py": f"src/rna/{n}.py" for n in RNA}
MOVER.update({f"src/{c}": f"src/pln/{c}" for c in ("voz", "rag", "fuentes")})

MAPA = """# Arquitectura del proyecto

| Área | Carpeta | Qué hace |
|---|---|---|
| Red neuronal artificial (RNA) | `src/rna/` | Carga, entrena, evalúa y ajusta la red YOLO |
| Visión por computadora | `src/vision/` | Prepara imágenes, usa la cámara, detecta y dibuja cajas |
| Procesamiento de lenguaje natural (PLN) | `src/pln/` | Intenciones y entidades |
| PLN: voz | `src/pln/voz/` | Voz a texto y texto a voz |
| PLN: búsqueda y respuestas | `src/pln/rag/` | Recupera documentos y responde |
| PLN: fuentes | `src/pln/fuentes/` | Obtiene información agrícola |
| Integración | `src/integracion/`, `src/aplicacion/` | Une la detección con el asistente |
| Interfaz | `interfaz/` | Ventanas en PySide6 |

La RNA (YOLO) es el modelo que usa la visión por computadora: `rna/` contiene
su ciclo de vida y `vision/` el tratamiento de imágenes y su uso.

```mermaid
flowchart LR
  A[Foto o cámara] --> B[Visión] --> C[RNA YOLO] --> D[Integración]
  E[Voz] --> F[PLN] --> D --> G[Interfaz]
```
"""

if (SRC / "rna").exists():
    raise SystemExit("El proyecto ya está reorganizado.")
faltan = [o for o in MOVER if not (RAIZ / o).exists()]
if faltan:
    raise SystemExit(f"No se cambió nada. No se encontró: {faltan}")

(SRC / "rna").mkdir()
for origen, destino in MOVER.items():
    hecho = subprocess.run(["git", "mv", origen, destino], cwd=RAIZ, capture_output=True)
    if hecho.returncode != 0:
        shutil.move(RAIZ / origen, RAIZ / destino)
(SRC / "rna" / "__init__.py").write_text('"""Red neuronal artificial (YOLO)."""\n', encoding="utf-8")

# Actualizar importaciones y rutas escritas en el proyecto
reglas = [(rf"src([./])vision\1({'|'.join(RNA)})\b", r"src\1rna\1\2"),
          (r"src([./])(voz|rag|fuentes)\b", r"src\1pln\1\2")]
for archivo in RAIZ.rglob("*"):
    partes = archivo.relative_to(RAIZ).parts
    if (archivo.suffix not in {".py", ".md", ".ipynb"} or archivo == Path(__file__).resolve()
            or partes[0] in {".git", "dataset", "runs", "models", "data"}):
        continue
    datos = archivo.read_bytes()
    nuevo = datos.decode("utf-8")
    for patron, cambio in reglas:
        nuevo = re.sub(patron, cambio, nuevo)
    if nuevo.encode("utf-8") != datos:
        archivo.write_bytes(nuevo.encode("utf-8"))

(RAIZ / "ARQUITECTURA.md").write_text(MAPA, encoding="utf-8")
for viejo in ("voz", "rag", "fuentes"):  # restos de __pycache__
    shutil.rmtree(SRC / viejo, ignore_errors=True)
print("Listo. Ejecuta: python -m pytest tests")
