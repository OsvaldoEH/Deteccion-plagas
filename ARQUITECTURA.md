# Arquitectura del proyecto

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
